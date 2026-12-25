# -*- coding: utf-8 -*-
"""
addon_lock.py — สุ่ม UUID + ล็อกโค้ด ตอนแพ็ก .mcaddon  (8 ต.ค. 2026)
=====================================================================================================
ผู้ใช้: "เวลาแพ็คแอดออนก็มีระบบสุ่ม UUID อัตโนมัติ แล้วก็ล็อคโค้ดอัตโนมัติให้หน่อย เหมือน Test Addon Project
         อย่าไปแก้อะไรทั้งนั้นใน test addon นะ ให้ดูเป็นตัวอย่างในการล็อคแอดออน"
  ตัวอย่าง (อ่านอย่างเดียว): E:/Test Addon Project/auto_addon_injector.py
     randomize_pack_uuids / obfuscate_pack_files / _obfuscate_json / _OBF_OPTIONS — ทำตามแบบเดียวกัน

ทำกับ "สำเนาในหน่วยความจำ" ของไฟล์ที่จะเข้า zip เท่านั้น — ไฟล์ในโฟลเดอร์แพ็ก (ต้นฉบับ) ไม่ถูกแตะ
  lock_files({ "ชื่อใน zip": bytes }) -> { "ชื่อใน zip": bytes }
  1) สุ่ม UUID: header + modules ทุก manifest ใหม่หมด แล้วแก้ dependencies ที่ชี้หากันให้ตรง (BP <-> RP)
  2) ล็อก JS: javascript-obfuscator (ตัวเดียวกับตัวอย่าง ค่าเดียวกัน) ผ่าน Deno จากแคช (--cached-only ไม่ต่อเน็ต)
       ตรวจผลด้วย node --check ทุกไฟล์ — ไฟล์ไหนล็อกไม่ผ่าน = ใช้ตัวเดิม (เกมไม่พัง) + เตือน
  3) ล็อก JSON: ตัดคอมเมนต์ + ย่อ + ตัวอักษรในสตริงเป็น \\uXXXX (เกมอ่านได้ตามมาตรฐาน JSON คนอ่านไม่ออก)
       โฟลเดอร์ที่เกมใช้ตัวอ่านของตัวเอง (particles / render_controllers / materials / shaders) + ui / texts = ย่ออย่างเดียว
       manifest.json / contents.json ไม่เข้ารหัส (manifest ย่อหลังสุ่ม UUID)
  ⚠ สุ่ม UUID ทุกครั้งที่แพ็ก = เกมเห็นเป็นแอดออนใหม่ทุกครั้ง (ไม่ใช่อัปเดตตัวเดิม) -> โลกที่ใช้ตัวเก่าต้องเปิดตัวใหม่เอง
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid as _uuid
from pathlib import Path, PurePosixPath

OBF_OPTIONS = {   # = _OBF_OPTIONS ของ Test Addon Project
    "compact": True,
    "stringArray": True,
    "stringArrayEncoding": ["rc4"],
    "stringArrayThreshold": 1,
    "renameGlobals": False,
    "identifierNamesGenerator": "hexadecimal",
    "selfDefending": False,
}
OBF_PACKAGE = "npm:javascript-obfuscator@5.7.0"   # มีในแคชของ Deno แล้ว (Test Addon Project ใช้)
SKIP_NAMES = {"manifest.json", "contents.json"}
MINIFY_ONLY_DIRS = {"particles", "render_controllers", "materials", "shaders", "ui", "texts"}

DENO_SCRIPT = r'''
const mod = await import(Deno.args[1]);
const ob = mod.default || mod;
const opts = JSON.parse(Deno.args[2]);
const jobs = JSON.parse(await Deno.readTextFile(Deno.args[0]));
let bad = 0;
for (const j of jobs) {
    try {
        const src = await Deno.readTextFile(j.src);
        await Deno.writeTextFile(j.dst, ob.obfuscate(src, opts).getObfuscatedCode());
    } catch (e) {
        bad++;
        console.error("OBF_FAIL " + j.src + " :: " + (e && e.message || e));
    }
}
console.log("OBF_DONE " + (jobs.length - bad) + "/" + jobs.length);
'''


# ═════════════════════════════ JSON ═════════════════════════════

def strip_json_comments(s):
    """ตัด // และ /* */ นอกสตริง (ไฟล์ของเราหลายไฟล์มีคอมเมนต์)"""
    out, i, n, in_str, esc = [], 0, len(s), False, False
    while i < n:
        c = s[i]
        if in_str:
            out.append(c)
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and s[i + 1] == "/":
            while i < n and s[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and s[i + 1] == "*":
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def parse_json(data):
    text = data.decode("utf-8-sig") if isinstance(data, bytes) else data
    try:
        return json.loads(text)
    except ValueError:
        return json.loads(strip_json_comments(text))


def escape_json(obj):
    """ย่อ + ทุกตัวอักษรในสตริง (ทั้ง key และ value) เป็น \\uXXXX — แบบ _obfuscate_json ของตัวอย่าง"""
    compact = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    out, i, n = [], 0, len(compact)
    while i < n:
        c = compact[i]
        if c != '"':
            out.append(c)
            i += 1
            continue
        out.append('"')
        i += 1
        while i < n:
            sc = compact[i]
            if sc == "\\" and i + 1 < n:
                out.append(compact[i:i + 2])
                i += 2
                continue
            if sc == '"':
                out.append('"')
                i += 1
                break
            cp = ord(sc)
            if cp > 0xFFFF:   # อักขระนอก BMP -> surrogate pair
                cp -= 0x10000
                out.append(f"\\u{0xD800 + (cp >> 10):04x}\\u{0xDC00 + (cp & 0x3FF):04x}")
            else:
                out.append(f"\\u{cp:04x}")
            i += 1
    return "".join(out)


# ═════════════════════════════ UUID ═════════════════════════════

def _randomize(files, log):
    manifests = [k for k in files if PurePosixPath(k).name == "manifest.json"]
    docs, mapping = {}, {}
    for k in manifests:
        d = parse_json(files[k])
        docs[k] = d
        h = d.get("header") or {}
        if h.get("uuid"):
            new = str(_uuid.uuid4())
            mapping[h["uuid"]] = new
            h["uuid"] = new
        for m in d.get("modules") or []:
            if isinstance(m, dict) and m.get("uuid"):
                new = str(_uuid.uuid4())
                mapping[m["uuid"]] = new
                m["uuid"] = new
    for k, d in docs.items():
        for dep in d.get("dependencies") or []:
            if isinstance(dep, dict) and dep.get("uuid") in mapping:
                dep["uuid"] = mapping[dep["uuid"]]
        files[k] = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    log(f"  🎲 สุ่ม UUID ใหม่ {len(mapping)} ตัวใน {len(docs)} manifest (dependencies ชี้ตัวใหม่แล้ว)")
    return mapping


# ═════════════════════════════ JS ═════════════════════════════

def _deno():
    exe = shutil.which("deno")
    if exe:
        return exe
    p = Path(os.environ.get("USERPROFILE", "")) / ".deno/bin/deno.exe"
    return str(p) if p.is_file() else None


def _node_check(path):
    node = shutil.which("node")
    if not node:
        return True     # ตรวจไม่ได้ = เชื่อผลของ obfuscator
    r = subprocess.run([node, "--check", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode == 0


def _obfuscate_js(files, keys, log):
    deno = _deno()
    if not deno:
        log("  ⚠ ไม่พบ Deno — โค้ด JS ไม่ได้ล็อก (ติดตั้ง Deno แล้วแพ็กใหม่)")
        return 0
    with tempfile.TemporaryDirectory(prefix="mb_lock_") as td:
        td = Path(td)
        jobs = []
        for i, k in enumerate(keys):
            src, dst = td / f"{i}.js", td / f"{i}.obf.js"
            src.write_bytes(files[k])
            jobs.append({"src": str(src), "dst": str(dst), "key": k})
        (td / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
        (td / "obf.mjs").write_text(DENO_SCRIPT, encoding="utf-8")
        r = subprocess.run([deno, "run", "--cached-only", "--allow-read", "--allow-write", "--allow-env", "--no-check",
                            str(td / "obf.mjs"), str(td / "jobs.json"), OBF_PACKAGE, json.dumps(OBF_OPTIONS)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
        if r.returncode != 0 and "OBF_DONE" not in r.stdout:
            log(f"  ⚠ ล็อก JS ไม่สำเร็จ (Deno) — ใช้โค้ดเดิม: {(r.stderr or r.stdout).strip()[:300]}")
            return 0
        ok = 0
        for j in jobs:
            dst = Path(j["dst"])
            if not dst.is_file():
                log(f"  ⚠ ล็อกไม่ได้ ใช้ตัวเดิม: {j['key']}")
                continue
            if not _node_check(dst):
                log(f"  ⚠ ล็อกแล้วตรวจไม่ผ่าน ใช้ตัวเดิม: {j['key']}")
                continue
            files[j["key"]] = dst.read_bytes()
            ok += 1
        for line in r.stderr.splitlines():
            if line.startswith("OBF_FAIL"):
                log("  ⚠ " + line)
        return ok


def _is_text(data):
    """ไฟล์ข้อความ UTF-8 ทั้งไฟล์ (ห้ามตัด 4096 ไบต์ — จะผ่ากลางตัวอักษรไทยแล้วเข้าใจผิดว่าเป็นไบนารี)"""
    if b"\x00" in data:
        return False
    try:
        data.decode("utf-8-sig")
        return True
    except UnicodeDecodeError:
        return False


# ═════════════════════════════ รวม ═════════════════════════════

def lock_files(files, uuids=True, code=True, log=print):
    """files = {ชื่อใน zip (posix): bytes} -> แก้ในตัว + คืนตัวเดิม"""
    files = dict(files)
    if uuids:
        _randomize(files, log)
    if not code:
        return files
    js = [k for k in files if k.lower().endswith(".js") and _is_text(files[k])]
    n_js = _obfuscate_js(files, js, log) if js else 0
    n_json = n_min = 0
    bad = []
    for k in list(files):
        p = PurePosixPath(k)
        if p.suffix.lower() != ".json" or p.name in SKIP_NAMES:
            continue
        try:
            obj = parse_json(files[k])
        except ValueError:
            bad.append(k)
            continue
        if any(part.lower() in MINIFY_ONLY_DIRS for part in p.parts[:-1]):
            files[k] = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            n_min += 1
        else:
            files[k] = escape_json(obj).encode("utf-8")
            n_json += 1
    log(f"  🔒 ล็อกโค้ด: JS {n_js}/{len(js)} ไฟล์ / JSON เข้ารหัส {n_json} + ย่ออย่างเดียว {n_min} ไฟล์"
        + (f" / อ่าน JSON ไม่ได้ (ใส่ตามเดิม) {len(bad)}: {bad[:3]}" if bad else ""))
    return files


def write_mcaddon(files, out_path):
    """เขียน zip จาก dict (ชื่อใน zip -> bytes) เรียงชื่อ"""
    import zipfile
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for k in sorted(files):
            z.writestr(k, files[k])
    os.replace(tmp, out_path)
    return out_path


def lock_enabled(default=True):
    """ปิดได้ด้วยตัวแปรแวดล้อม MB_NO_LOCK=1 (หรือ --no-lock ของสคริปต์แพ็กแต่ละตัว)"""
    return default and os.environ.get("MB_NO_LOCK", "") not in ("1", "true", "yes")
