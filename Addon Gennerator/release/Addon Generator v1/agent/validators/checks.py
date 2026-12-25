# -*- coding: utf-8 -*-
"""ตัวตรวจแพ็ก (ไม่ใช้ AI) — กฎจริงของ Bedrock ที่เจอมากับมือ

run(bp, rp) -> list[Issue]
  error = เข้าเกมแล้วพัง/หาย แน่ ๆ     warn = น่าจะผิด ควรดู     info = แจ้งเฉย ๆ
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import uuid as uuidlib
from dataclasses import dataclass, asdict
from pathlib import Path

from core import jsonc, knowledge
from core.config import AGENT
from validators import schema

MOCK = AGENT / "validators" / "mock"
ACTIONS = json.loads((AGENT / "runtime" / "actions.json").read_text(encoding="utf-8"))


@dataclass
class Issue:
    level: str          # error / warn / info
    file: str
    msg: str
    fix: str = ""
    autofix: str = ""   # แก้ให้ได้ในคลิกเดียว (หน้าเว็บ v2 ปุ่ม 🔧 ในแผงปัญหา)

    def as_dict(self):
        return asdict(self)

    def __str__(self):
        return f"[{self.level}] {self.file}: {self.msg}" + (f"  → {self.fix}" if self.fix else "")


def _ver(s) -> tuple:
    try:
        return tuple(int(x) for x in str(s).split(".")[:3])
    except Exception:
        return (0,)


# ------------------------------------------------------------------ #
# กฎ format_version ที่เปลี่ยน schema จริง (เรียนจากงาน Auto Clothes)
# ------------------------------------------------------------------ #
ENTITY_RULES = [
    # (คอมโพเนนต์, ใช้ไม่ได้ตั้งแต่ format, ตัวแทน)
    ("minecraft:pushable", (1, 26, 0), "minecraft:pushable_by_block (+ pushable_by_entity ถ้าต้องการ)"),
]

ITEM_KNOWN = {
    "minecraft:icon", "minecraft:display_name", "minecraft:max_stack_size", "minecraft:hand_equipped",
    "minecraft:use_modifiers", "minecraft:food", "minecraft:cooldown", "minecraft:wearable", "minecraft:allow_off_hand",
    "minecraft:glint", "minecraft:can_destroy_in_creative", "minecraft:enchantable", "minecraft:tags",
    "minecraft:durability", "minecraft:damage", "minecraft:should_despawn", "minecraft:hover_text_color",
    "minecraft:stacked_by_data", "minecraft:repairable", "minecraft:use_animation", "minecraft:rarity",
    "minecraft:fuel", "minecraft:projectile", "minecraft:shooter", "minecraft:throwable", "minecraft:entity_placer",
    "minecraft:block_placer", "minecraft:record", "minecraft:dyeable", "minecraft:digger", "minecraft:interact_button",
    "minecraft:liquid_clipped", "minecraft:storage_item", "minecraft:compostable", "minecraft:bundle_interaction",
    "minecraft:damage_absorption", "minecraft:durability_sensor", "minecraft:custom_components", "minecraft:swing_duration",
    "minecraft:storage_weight_limit", "minecraft:storage_weight_modifier", "minecraft:fire_resistant",
}


def _check_manifests(bp: Path, rp: Path, out: list[Issue]):
    mans = {}
    for tag, p in (("BP", bp), ("RP", rp)):
        f = p / "manifest.json"
        if not f.is_file():
            out.append(Issue("error", f"{tag}/manifest.json", "ไม่มี manifest.json"))
            continue
        try:
            m = jsonc.load(f)
        except Exception as e:
            out.append(Issue("error", f"{tag}/manifest.json", f"อ่าน JSON ไม่ได้: {e}"))
            continue
        mans[tag] = m
        h = m.get("header", {})
        for key, where in [(h.get("uuid"), "header.uuid")] + [(mo.get("uuid"), f"modules[{i}].uuid") for i, mo in enumerate(m.get("modules", []))]:
            try:
                uuidlib.UUID(str(key))
            except Exception:
                out.append(Issue("error", f"{tag}/manifest.json", f"{where} ไม่ใช่ UUID ที่ถูกต้อง: {key}"))
        if m.get("format_version") != 2:
            out.append(Issue("warn", f"{tag}/manifest.json", "format_version ควรเป็น 2"))
        for mo in m.get("modules", []):
            if mo.get("type") == "script":
                entry = p / mo.get("entry", "")
                if not entry.is_file():
                    out.append(Issue("error", f"{tag}/manifest.json", f"script entry ไม่มีไฟล์จริง: {mo.get('entry')}"))
    if "BP" in mans and "RP" in mans:
        rp_uuid = mans["RP"]["header"].get("uuid")
        deps = [d.get("uuid") for d in mans["BP"].get("dependencies", [])]
        if rp_uuid not in deps:
            out.append(Issue("warn", "BP/manifest.json", "BP ไม่ได้ผูก dependency กับ RP", "ใส่ uuid ของ RP ใน dependencies ของ BP"))
        all_uuids = [mans[t]["header"].get("uuid") for t in mans] + [mo.get("uuid") for t in mans for mo in mans[t].get("modules", [])]
        if len(set(all_uuids)) != len(all_uuids):
            out.append(Issue("error", "manifest.json", "มี UUID ซ้ำกันระหว่าง header/modules"))
        has_script = any(mo.get("type") == "script" for mo in mans["BP"].get("modules", []))
        server_dep = [d for d in mans["BP"].get("dependencies", []) if d.get("module_name") == "@minecraft/server"]
        if has_script and not server_dep:
            out.append(Issue("error", "BP/manifest.json", "มีสคริปต์แต่ไม่ได้ประกาศ @minecraft/server"))
    return mans


def _all_json(root: Path, out: list[Issue], tag: str):
    data = {}
    for f in root.rglob("*.json"):
        rel = f"{tag}/{f.relative_to(root).as_posix()}"
        try:
            data[rel] = jsonc.load(f)
        except Exception as e:
            out.append(Issue("error", rel, f"JSON พัง: {e}"))
    return data


def _textures_exist(rp: Path, tex: str) -> bool:
    if any((rp / (tex + ext)).is_file() for ext in (".png", ".tga", ".jpg", "")):
        return True
    return knowledge.vanilla_texture(tex)       # รูปของเกมเอง (textures/items/wood_sword ฯลฯ)


def run(bp: Path, rp: Path, run_scripts: bool = True) -> list[Issue]:
    bp, rp = Path(bp), Path(rp)
    out: list[Issue] = []
    mans = _check_manifests(bp, rp, out)
    bpj = _all_json(bp, out, "BP")
    rpj = _all_json(rp, out, "RP")

    # ---------- ของที่ประกาศไว้ใน RP ----------
    item_tex = {}
    for rel, d in rpj.items():
        if rel.endswith("textures/item_texture.json") and isinstance(d, dict):
            item_tex = d.get("texture_data", {}) or {}
            for k, v in item_tex.items():
                t = v.get("textures") if isinstance(v, dict) else None
                paths = t if isinstance(t, list) else [t]
                for p in paths:
                    p = p.get("path") if isinstance(p, dict) else p
                    if isinstance(p, str) and not _textures_exist(rp, p):
                        out.append(Issue("error", rel, f"ไอคอน '{k}' ชี้ไปที่ {p} แต่ไม่มีรูปนี้"))
    geos = {}
    for rel, d in rpj.items():
        if isinstance(d, dict) and isinstance(d.get("minecraft:geometry"), list):
            for g in d["minecraft:geometry"]:
                gid = (g.get("description") or {}).get("identifier")
                if gid in geos:
                    out.append(Issue("error", rel, f"geometry '{gid}' ซ้ำกับใน {geos[gid]['file']}", "เปลี่ยนชื่อ identifier ให้ไม่ซ้ำ"))
                geos[gid] = {"file": rel, "desc": g.get("description") or {},
                             "bones": {b.get("name") for b in g.get("bones", []) or []},
                             # ไม่มีลูกบาศก์เลย = โมเดลล่องหน (เช่น ซ่อนของในมือ) → รูป/ท่าที่หายไม่มีผลที่เห็น
                             "cubes": sum(len(b.get("cubes") or []) + len(b.get("poly_mesh") or {}) for b in g.get("bones", []) or [] if isinstance(b, dict))}
    anims = {}
    for rel, d in rpj.items():
        if isinstance(d, dict) and isinstance(d.get("animations"), dict) and "/animations/" in rel:
            for n, a in d["animations"].items():
                if n in anims:
                    out.append(Issue("error", rel, f"อนิเมชัน '{n}' ซ้ำกับใน {anims[n]['file']}"))
                anims[n] = {"file": rel, "bones": set((a.get("bones") or {}).keys()) if isinstance(a, dict) else set()}
    rcs = set()
    for rel, d in rpj.items():
        if isinstance(d, dict) and isinstance(d.get("render_controllers"), dict):
            rcs |= set(d["render_controllers"].keys())
    particles = {}
    for rel, d in rpj.items():
        if isinstance(d, dict) and "particle_effect" in d:
            desc = d["particle_effect"].get("description") or {}
            pid = desc.get("identifier")
            if pid in particles:
                out.append(Issue("error", rel, f"particle '{pid}' ซ้ำ"))
            particles[pid] = rel
            tex = (desc.get("basic_render_parameters") or {}).get("texture")
            if tex and not tex.startswith("textures/particle/particles") and not _textures_exist(rp, tex):
                out.append(Issue("error", rel, f"พาร์ติเคิล {pid} ใช้รูป {tex} แต่ไม่มีไฟล์", "ย้ายรูปไปไว้ตาม path นั้น"))
    sounds = {}
    sd = rpj.get("RP/sounds/sound_definitions.json")
    if isinstance(sd, dict):
        sounds = sd.get("sound_definitions", sd)
        for k, v in sounds.items():
            for s in (v.get("sounds", []) if isinstance(v, dict) else []):
                name = s.get("name") if isinstance(s, dict) else s
                if isinstance(name, str) and not any((rp / (name + e)).is_file() for e in (".ogg", ".wav", ".fsb", "")):
                    out.append(Issue("error", "RP/sounds/sound_definitions.json", f"เสียง '{k}' ชี้ไปที่ {name} แต่ไม่มีไฟล์"))

    # ---------- ไอเทม ----------
    item_ids = {}
    for rel, d in bpj.items():
        if not (isinstance(d, dict) and "minecraft:item" in d):
            continue
        it = d["minecraft:item"]
        desc = it.get("description") or {}
        iid = desc.get("identifier", "")
        fmt = _ver(d.get("format_version"))
        if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_./]+", iid or ""):
            out.append(Issue("error", rel, f"identifier '{iid}' ต้องเป็น ns:ชื่อ ตัวเล็ก/ตัวเลข/_ เท่านั้น"))
        if iid in item_ids:
            out.append(Issue("error", rel, f"ไอเทม {iid} ซ้ำกับ {item_ids[iid]}"))
        item_ids[iid] = rel
        grp = (desc.get("menu_category") or {}).get("group")
        if grp and fmt >= (1, 21, 20) and not grp.startswith("minecraft:"):
            out.append(Issue("error", rel, f"menu_category.group '{grp}' ต้องมี minecraft: นำหน้า (format ≥ 1.21.20) ไม่งั้นไอเทมหายจากช่องครีเอทีฟ",
                             f"เปลี่ยนเป็น minecraft:{grp}"))
        comps = it.get("components") or {}
        official = schema.check_item(d)
        if official or schema.SCHEMAS.is_dir():
            for lvl, msg in official:
                out.append(Issue(lvl, rel, msg))
        else:
            for c in comps:
                if c.startswith("minecraft:") and c not in ITEM_KNOWN:
                    out.append(Issue("warn", rel, f"ไม่รู้จักคอมโพเนนต์ {c} (อาจพิมพ์ผิด/ไม่มีจริง)"))
        icon = comps.get("minecraft:icon")
        key = icon if isinstance(icon, str) else ((icon or {}).get("textures") or {}).get("default") if isinstance(icon, dict) else None
        if isinstance(icon, dict) and icon.get("texture"):
            key = icon["texture"]
        if key and key not in item_tex:
            out.append(Issue("error", rel, f"ไอคอน '{key}' ไม่มีใน RP/textures/item_texture.json → ไอเทมเป็นรูปม่วงดำ"))
        dmg = comps.get("minecraft:damage")
        if isinstance(dmg, (int, float)) and fmt >= (1, 21, 0):
            out.append(Issue("warn", rel, "minecraft:damage แบบตัวเลขเปล่า — format ใหม่ใช้ {\"value\": N}"))

    # ---------- attachable ----------
    for rel, d in rpj.items():
        if not (isinstance(d, dict) and "minecraft:attachable" in d):
            continue
        desc = d["minecraft:attachable"].get("description") or {}
        aid = desc.get("identifier")
        if aid not in item_ids and not str(aid).startswith("minecraft:"):
            out.append(Issue("warn", rel, f"attachable {aid} ไม่มีไอเทมชื่อนี้ใน BP"))
        g0 = geos.get((desc.get("geometry") or {}).get("default"))
        hidden = bool(g0) and g0["cubes"] == 0                  # โมเดลว่าง = มองไม่เห็นอยู่แล้ว
        for k, t in (desc.get("textures") or {}).items():
            if isinstance(t, str) and not t.startswith("textures/misc/") and not _textures_exist(rp, t):
                if hidden:
                    out.append(Issue("info", rel, f"texture '{k}' = {t} ไม่มีไฟล์จริง — แต่โมเดลว่าง (ล่องหน) เลยไม่มีผลในเกม"))
                else:
                    out.append(Issue("error", rel, f"texture '{k}' = {t} ไม่มีไฟล์จริง → ในเกมเห็นเป็นลายม่วงดำ"))
        for k, g in (desc.get("geometry") or {}).items():
            if g not in geos and not str(g).startswith("geometry.humanoid"):
                out.append(Issue("error", rel, f"geometry '{g}' ไม่มีในโฟลเดอร์ models"))
        rcl = desc.get("render_controllers") or []
        names = [r if isinstance(r, str) else next(iter(r)) for r in rcl]
        if "controller.render.item_default" in names:
            # ContentLog จริง: [Molang][error] friendly name 'texture.enchanted' not found — แต่ของยังโชว์ปกติ (แพ็กที่ผู้ใช้เล่นได้ก็ขึ้น) → เตือน ไม่ใช่ error
            if "enchanted" not in (desc.get("materials") or {}) or "enchanted" not in (desc.get("textures") or {}):
                out.append(Issue("warn", rel, "ใช้ controller.render.item_default แต่ไม่มี enchanted — ในเกมใช้ได้ แต่ ContentLog ขึ้น [Molang][error] ทุกครั้ง "
                                              "และร่ายมนต์แล้วไม่เรืองแสง",
                                 "เพิ่ม materials.enchanted = entity_alphatest_glint และ textures.enchanted = textures/misc/enchanted_item_glint",
                                 autofix="attachable_enchanted"))
        for n in names:
            if not n.startswith("controller.render.item_default") and not n.startswith("controller.render.armor") \
                    and n not in rcs and not n.startswith("controller.render.player"):
                out.append(Issue("error", rel, f"render controller '{n}' ไม่มีในแพ็ก"))
        amap = desc.get("animations") or {}
        for k, a in amap.items():
            if not a.startswith("controller.") and a not in anims:
                # ContentLog จริงไม่ฟ้องเรื่องนี้ — เกมข้ามท่านั้นไปเฉย ๆ
                out.append(Issue("info" if hidden else "warn", rel, f"อนิเมชัน {k} = {a} ไม่มีในโฟลเดอร์ animations → "
                                 + ("แต่โมเดลว่าง (ล่องหน) เลยไม่มีผลในเกม" if hidden else "เกมข้ามไปเฉย ๆ ท่านี้ไม่ทำงาน")))
        for entry in (desc.get("scripts") or {}).get("animate", []) or []:
            key = entry if isinstance(entry, str) else next(iter(entry))
            if key not in amap:
                out.append(Issue("error", rel, f"scripts.animate เรียก '{key}' แต่ไม่ได้ประกาศใน animations"))
        # อนิเมชันถือ ต้องขยับ bone ที่มีจริงในโมเดล
        gid = (desc.get("geometry") or {}).get("default")
        if gid in geos:
            for k, a in amap.items():
                if a in anims and anims[a]["bones"] and not (anims[a]["bones"] & geos[gid]["bones"]):
                    out.append(Issue("warn", rel, f"อนิเมชัน {a} ขยับ bone {sorted(anims[a]['bones'])[:4]} ซึ่งไม่มีในโมเดล {gid}"))

    # ---------- texture กับขนาดโมเดล ----------
    try:
        from PIL import Image
        for rel, d in rpj.items():
            if not (isinstance(d, dict) and "minecraft:attachable" in d):
                continue
            desc = d["minecraft:attachable"].get("description") or {}
            g = geos.get((desc.get("geometry") or {}).get("default"))
            t = (desc.get("textures") or {}).get("default")
            if g and t:
                f = next((rp / (t + e) for e in (".png",) if (rp / (t + e)).is_file()), None)
                if f:
                    with Image.open(f) as im:
                        w, h = im.size
                    gw, gh = g["desc"].get("texture_width", 64), g["desc"].get("texture_height", 64)
                    if gw and gh and abs(w / gw - h / gh) > 0.01:
                        out.append(Issue("warn", rel, f"สัดส่วนรูป {w}x{h} ไม่ตรงกับโมเดล {gw}x{gh} — ลายจะเพี้ยน"))
    except Exception:
        pass

    # ---------- entity ----------
    for rel, d in bpj.items():
        if not (isinstance(d, dict) and "minecraft:entity" in d):
            continue
        fmt = _ver(d.get("format_version"))
        ent = d["minecraft:entity"]
        comp_sets = [ent.get("components") or {}] + list((ent.get("component_groups") or {}).values())
        official = schema.check_entity(d)
        for lvl, msg in official:
            fix = next((f"เปลี่ยนเป็น {r}" for c, _, r in ENTITY_RULES if c in msg), "")
            out.append(Issue(lvl, rel, msg, fix))
        if not official:
            for comps in comp_sets:
                for comp, since, repl in ENTITY_RULES:
                    if comp in comps and fmt >= since:
                        out.append(Issue("error", rel, f"{comp} ใช้ไม่ได้ที่ format {d.get('format_version')} — ทั้งไฟล์ entity จะโหลดไม่ขึ้น",
                                         f"เปลี่ยนเป็น {repl}"))
        groups = set((ent.get("component_groups") or {}).keys())
        for ev_name, ev in (ent.get("events") or {}).items():
            for g in _event_groups(ev):
                if g not in groups:
                    out.append(Issue("error", rel, f"event {ev_name} อ้างถึง component_group '{g}' ที่ไม่มี"))

    # ---------- lang ----------
    for f in rp.rglob("*.lang"):
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.strip() and not line.startswith("#") and "=" not in line:
                out.append(Issue("warn", f"RP/{f.relative_to(rp).as_posix()}", f"บรรทัด {i} ไม่มี '='"))

    # ---------- สคริปต์ ----------
    if run_scripts and any(mo.get("type") == "script" for mo in (mans.get("BP") or {}).get("modules", [])):
        out.extend(script_checks(bp, rp, mans.get("BP")))
    return collapse(out)


def collapse(issues: list[Issue]) -> list[Issue]:
    """ข้อความเดียวกันซ้ำหลายไฟล์ → รวมเป็นบรรทัดเดียว (+N ไฟล์)"""
    groups: dict[tuple, list[Issue]] = {}
    for i in issues:
        key = (i.level, re.sub(r"'[^']*'|\"[^\"]*\"|\b[\w./:-]+\.(json|png)\b|textures/\S+|mb:\S+", "…", i.msg))
        groups.setdefault(key, []).append(i)
    out = []
    for (_lvl, _msg), items in groups.items():
        first = items[0]
        if len(items) > 3:
            out.append(Issue(first.level, first.file, f"{first.msg}  (+ อีก {len(items) - 1} ไฟล์แบบเดียวกัน)", first.fix))
        else:
            out.extend(items)
    return out


def _event_groups(ev) -> set:
    found = set()
    if isinstance(ev, dict):
        for k in ("add", "remove"):
            v = ev.get(k)
            if isinstance(v, dict):
                found |= set(v.get("component_groups") or [])
        for k in ("sequence", "randomize"):
            for sub in ev.get(k) or []:
                found |= _event_groups(sub)
    return found


def script_checks(bp: Path, rp: Path, manifest: dict | None) -> list[Issue]:
    global LAST_PLAYTEST
    LAST_PLAYTEST = None          # กันผลของแพ็กก่อนหน้าค้าง (เจอในรอบทดสอบ: ตัวจำลองพังแล้วผลเก่าโผล่)
    out = []
    node = shutil.which("node")
    if not node:
        return [Issue("warn", "BP/scripts", "ไม่มี node ในเครื่อง — ข้ามการทดลองรันสคริปต์")]
    server_ver = next((d.get("version") for d in (manifest or {}).get("dependencies", [])
                       if d.get("module_name") == "@minecraft/server"), "")
    v2 = str(server_ver).startswith("2.")
    if not v2:
        out.append(Issue("info", "BP/scripts", f"สคริปต์ใช้ @minecraft/server {server_ver} — ตัวจำลองรองรับเฉพาะ 2.x เลยตรวจแค่ไวยากรณ์"))
    for f in (bp / "scripts").rglob("*.js"):
        rel = f"BP/{f.relative_to(bp).as_posix()}"
        r = subprocess.run([node, "--check", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            out.append(Issue("error", rel, "ไวยากรณ์ JS ผิด: " + (r.stderr.strip().splitlines() or ["?"])[-1]))
        t = f.read_text(encoding="utf-8", errors="replace")
        # บรรทัดที่เช็คก่อนว่าเป็นฟังก์ชันไหม (typeof x.isValid === "function" ? x.isValid() : x.isValid) = รองรับทั้งสองเวอร์ชันแล้ว ไม่ผิด
        bad = [n for n, line in enumerate(t.splitlines(), 1) if re.search(r"\.isValid\(\)", line) and "typeof" not in line]
        if v2 and bad:
            out.append(Issue("error", rel, f"ใช้ isValid() แบบฟังก์ชัน (บรรทัด {', '.join(map(str, bad[:5]))}) — ใน @minecraft/server 2.x เป็น property",
                             "เปลี่ยนเป็น .isValid"))
    if any(i.level == "error" for i in out) or not v2:
        return out
    r = subprocess.run([node, "--import", "./loader.mjs", "run.mjs", str(bp), str(rp)], cwd=str(MOCK),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((l for l in r.stdout.splitlines() if l.startswith("@@RESULT@@")), None)
    if not line:
        out.append(Issue("error", "BP/scripts", "ตัวจำลองเกมรันไม่จบ: " + (r.stderr or r.stdout)[-600:]))
        return out
    res = json.loads(line[len("@@RESULT@@"):])
    for e in res.get("errors", []):
        out.append(Issue("error", "BP/scripts (ทดลองเล่น)", _short(e)))
    for w in res.get("warnings", []):
        out.append(Issue("warn", "BP/scripts (ทดลองเล่น)", _short(w)))
    out.append(Issue("info", "BP/scripts (ทดลองเล่น)", "ผลทดลองกด: " + _summary(res), ""))
    LAST_PLAYTEST = res
    return out


LAST_PLAYTEST: dict | None = None   # ผลทดลองเล่นล่าสุด (ตัวทดสอบอัตโนมัติใช้เช็คว่าสกิลทำงานจริง)


def _short(s: str) -> str:
    lines = [l for l in str(s).splitlines() if l.strip()]
    keep = [lines[0]] + [l.strip() for l in lines[1:] if "file:///" in l and "mock" not in l][:2] if lines else [s]
    return " | ".join(keep)[:400]


def _summary(res: dict) -> str:
    parts = []
    for sid, d in (res.get("skills") or {}).items():
        bits = [f"{k}={v}" for k, v in d.items() if k != "errors"]
        parts.append(f"สกิล {sid}: " + (", ".join(bits) or "ไม่เกิดอะไรเลย"))
    for iid, d in (res.get("items") or {}).items():
        t = d.get("total", {})
        bits = [f"{k}={v}" for k, v in t.items() if k != "errors"]
        parts.append(f"ไอเทม {iid}: " + (", ".join(bits) or "ไม่เกิดอะไร"))
    return " ; ".join(parts)[:1500]
