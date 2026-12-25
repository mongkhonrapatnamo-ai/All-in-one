"""
codelock.py — 🔒 ล็อกโค้ดแอดออน / 🔓 แกะล็อก (เฉพาะเครื่องที่มีกุญแจ)
================================================================
ล็อกทุกครั้งที่ build (บังคับ — ไฟล์ .mcaddon ที่ export ล็อกอยู่แล้วเสมอ) ไฟล์โมเดลของคุณไม่ถูกแก้:
  - สุ่มใหม่ทุก build: lock id ใหม่ + ทุกชื่อใหม่ (ไม่ใช้รหัสเดิมซ้ำ)
  - ชื่อทุกอย่างที่โปรแกรมตั้ง สุ่มใหม่เป็นรหัส เช่น  animation.rubina.gg.aw_cape -> animation.a3f9c01b2de
      geometry / animation / render controller / ตัวแปร v.aw_* / ชื่อ bone ของโมเดล / ชื่อท่าใน attachable
      ที่อยู่รูป (textures/<ns>/...) / ชื่อไฟล์ใน animations, attachables, models, render_controllers
  - JSON บีบเหลือบรรทัดเดียว ไม่มีคอมเมนต์/ช่องว่าง
  - ID ไอเทม (เช่น rubina:gg) ไม่เปลี่ยน -> โลกเดิม/คำสั่ง /give ยังใช้ได้
  - กุญแจ (ตารางรหัส -> ชื่อจริง) เก็บที่ data/lock_keys/<lock id>.json ในเครื่องคุณเท่านั้น ไม่อยู่ในแพ็ก
แกะ (🔓 แกะล็อก): ทำได้แค่ในเว็บ AddonWeb (บัญชีที่สร้างแพ็กนั้น) เพราะกุญแจอยู่บนเซิร์ฟเวอร์เท่านั้น
  เลือกไฟล์ .mcaddon ที่ล็อกไว้ -> ได้โฟลเดอร์ใหม่ output/unlocked_<ชื่อ>_<เวลา>/ ชื่อจริงทุกอย่าง + JSON อ่านง่าย
ข้อจำกัด (บอกตรง ๆ): Minecraft ต้องอ่านไฟล์ได้ จึงเข้ารหัสแบบ Marketplace ไม่ได้ — คนอื่นยังก๊อปทั้งแพ็กไปใช้ได้
  แต่จะอ่าน/แยกชิ้น/แก้/เอาโค้ดไปใช้ต่อยากมาก เพราะชื่อทุกอย่างไม่มีความหมาย และไม่มีกุญแจจะแปลงกลับไม่ได้
"""
import io
import json
import re
import secrets
import shutil
import time
import zipfile
from pathlib import Path

TOKEN_RE = re.compile(r"\ba[0-9a-f]{10}\b")
STD_BONES = {"root", "waist", "body", "head", "hat", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem",
             "leftItem", "cape", "jacket", "leftSleeve", "rightSleeve", "leftPants", "rightPants", "helmet",
             "chestplate", "leggings", "boots", "belt", "bodyArmor", "rightArmArmor", "leftArmArmor",
             "rightLegging", "leftLegging", "rightBoot", "leftBoot"}
TEXT_EXT = (".json", ".js", ".lang", ".mcfunction")


class Tokens:
    def __init__(self):
        self.fwd, self.back = {}, {}

    def get(self, original):
        t = self.fwd.get(original)
        if t is None:
            while True:
                t = "a" + secrets.token_hex(5)
                if t not in self.back:
                    break
            self.fwd[original], self.back[t] = t, original
        return t


def _json_files(base):
    return [p for p in base.rglob("*.json") if p.is_file()]


def _walk(obj, fn_key, fn_val):
    if isinstance(obj, dict):
        return {fn_key(k): _walk(v, fn_key, fn_val) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_walk(v, fn_key, fn_val) for v in obj]
    if isinstance(obj, str):
        return fn_val(obj)
    return obj


def _key_index(keys_dir):
    p = keys_dir / "index.json"
    try:
        return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


KEEP_KEYS = 400          # เก็บกุญแจล่าสุดกี่ดอกต่อ namespace (ทุก build ได้กุญแจใหม่ — .mcaddon รุ่นเก่ากว่านี้แกะไม่ได้แล้ว)


def _prune_keys(keys_dir, ns, idx):
    hist = idx.get("history", {}).get(ns, [])
    while len(hist) > KEEP_KEYS:
        old = hist.pop(0)
        try:
            (keys_dir / f"{old}.json").unlink()
        except OSError:
            pass


def lock(bp, rp, ns, keys_dir):
    """ล็อกแพ็กในโฟลเดอร์ bp / rp (ที่กำลัง build) -> (lock_id, จำนวนชื่อที่สุ่ม)
    สุ่มใหม่หมดทุก build (lock id + ทุกชื่อ) — 2 ไฟล์ที่ export คนละครั้งเอามาเทียบกันก็ไม่เจอชื่อซ้ำ
    กุญแจของแต่ละ build เก็บแยกไฟล์ -> .mcaddon รุ่นเก่า (ไม่เกิน KEEP_KEYS รุ่นล่าสุด) ยังแกะได้"""
    T = Tokens()
    idx = _key_index(keys_dir)
    lock_id = secrets.token_hex(8)
    old_paths = {}
    paths = {}                                           # ที่อยู่ใหม่ -> ที่อยู่เดิม (ไว้แกะกลับ)
    nsq = re.escape(ns)
    pat_id = re.compile(rf"\b(geometry|animation|controller\.render|controller\.animation)\.({nsq}\.[A-Za-z0-9_.]+)")
    pat_var = re.compile(r"(?<![A-Za-z0-9_.])(v|variable)\.(aw_[A-Za-z0-9_]+)")
    pat_tex = re.compile(rf"\btextures/{nsq}/[A-Za-z0-9_\-./]+")

    # [1] ชื่อ bone ของโมเดลที่โปรแกรมตั้ง (ขึ้นต้นด้วย <ไอเทม>_ ) — bone มาตรฐานของตัวละคร (head, body...) ต้องคงไว้
    bones = set()
    for f in _json_files(rp / "models"):
        try:
            doc = json.loads(f.read_text("utf-8-sig"))
        except ValueError:
            continue
        for g in doc.get("minecraft:geometry", []) if isinstance(doc, dict) else []:
            ident = g.get("description", {}).get("identifier", "")
            m = re.match(rf"geometry\.{nsq}\.([A-Za-z0-9_]+)", ident)
            if not m:
                continue
            pre = m.group(1) + "_"
            for b in g.get("bones", []):
                n = b.get("name", "")
                if n.startswith((pre, ns + "_")) and n not in STD_BONES:
                    bones.add(n)
    for n in bones:
        T.get("bone:" + n)
    bone_tok = {n: T.fwd["bone:" + n] for n in bones}

    # [2] รูป: textures/<ns>/... -> textures/<สุ่ม>/<สุ่ม>
    tex_root = rp / "textures" / ns
    folder_tok = T.get("texdir:" + ns)
    tex_map = {}                                          # "textures/ns/a/b" -> "textures/T/tok"

    def tex(key):
        if key not in tex_map:
            tex_map[key] = f"textures/{folder_tok}/{T.get('tex:' + key)}"
        return tex_map[key]

    if tex_root.is_dir():
        for f in sorted(p for p in tex_root.rglob("*") if p.is_file()):
            rel = f.relative_to(rp).as_posix()
            name = f.name
            suffix = ".texture_set.json" if name.endswith(".texture_set.json") else f.suffix
            key = rel[: -len(suffix)]
            new_rel = tex(key) + suffix
            paths[new_rel] = rel
    # [3] แก้เนื้อหาทุกไฟล์ (RP + BP) แล้วย้ายชื่อไฟล์
    def sub_text(s):
        s = pat_id.sub(lambda m: f"{m.group(1)}.{T.get(m.group(1) + ':' + m.group(2))}", s)
        s = pat_var.sub(lambda m: f"{m.group(1)}.{T.get('var:' + m.group(2))}", s)
        s = pat_tex.sub(lambda m: tex(m.group(0)), s)
        return s

    def val(s):
        s = sub_text(s)
        return bone_tok.get(s, s)

    def key(k):
        k = sub_text(k)
        return bone_tok.get(k, k)

    moves = []
    for base, side in ((rp, "RP"), (bp, "BP")):
        for f in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = f.relative_to(base).as_posix()
            if f.suffix == ".json" and rel != "manifest.json":
                try:
                    doc = json.loads(f.read_text("utf-8-sig"))
                except ValueError:
                    continue
                doc = _walk(doc, key, val)
                if side == "RP" and rel.startswith("attachables/"):
                    doc = _short_names(doc, T)
                if side == "RP" and rel.endswith(".texture_set.json"):
                    ts = doc.get("minecraft:texture_set", {})
                    folder = rel.rsplit("/", 1)[0]
                    for k2 in ("color", "metalness_emissive_roughness", "normal", "heightmap"):
                        if isinstance(ts.get(k2), str):
                            ts[k2] = tex(f"{folder}/{ts[k2]}").rsplit("/", 1)[1]
                f.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), "utf-8")
            elif f.suffix == ".js":
                f.write_text(sub_text(f.read_text("utf-8")), "utf-8")
            # ชื่อไฟล์
            new_rel = None
            if side == "RP":
                if rel in paths.values():
                    new_rel = next(k for k, v in paths.items() if v == rel)
                elif re.match(r"(animations|attachables)/[^/]+\.json$", rel) or rel == f"render_controllers/{ns}.render_controllers.json":
                    new_rel = f"{rel.split('/')[0]}/{T.get('file:' + rel)}.json"
                elif rel.startswith(f"models/entity/{ns}/") and rel.endswith(".json"):
                    new_rel = f"models/entity/{T.get('modeldir:' + ns)}/{T.get('file:' + rel)}.json"
            if new_rel and new_rel != rel:
                moves.append((base, rel, new_rel, side))
    for base, rel, new_rel, side in moves:
        dst = base / new_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(base / rel), str(dst))
        paths[f"{side}/{new_rel}"] = f"{side}/{rel}"
    for k in [k for k in paths if not k.startswith(("RP/", "BP/"))]:   # ที่อยู่รูป: เติมฝั่งแพ็ก
        paths["RP/" + k] = "RP/" + paths.pop(k)
    for d in (rp / "textures" / ns, rp / "models" / "entity" / ns):  # โฟลเดอร์ชื่อเดิมที่ว่างแล้ว
        if d.is_dir() and not any(p.is_file() for p in d.rglob("*")):
            shutil.rmtree(d, ignore_errors=True)
    for base in (bp, rp):
        (base / "lock.id").write_text(f"AWLOCK {lock_id}\n", "utf-8")
    keys_dir.mkdir(parents=True, exist_ok=True)
    (keys_dir / f"{lock_id}.json").write_text(json.dumps({
        "lock_id": lock_id, "namespace": ns, "updated": time.time(),
        "map": T.back, "paths": {**old_paths, **paths}}, ensure_ascii=False), "utf-8")
    idx[ns] = lock_id
    idx.setdefault("history", {}).setdefault(ns, []).append(lock_id)
    _prune_keys(keys_dir, ns, idx)
    (keys_dir / "index.json").write_text(json.dumps(idx), "utf-8")
    return lock_id, len(T.back)


def _short_names(doc, T):
    """ชื่อท่าใน attachable (aw_cape, eye ...) -> สุ่ม + แก้ใน scripts.animate ให้ตรงกัน"""
    desc = doc.get("minecraft:attachable", {}).get("description", {})
    anims = desc.get("animations")
    if not isinstance(anims, dict):
        return doc
    ren = {k: T.get("short:" + k) for k in anims}
    desc["animations"] = {ren[k]: v for k, v in anims.items()}
    sc = desc.get("scripts", {})
    if isinstance(sc.get("animate"), list):
        out = []
        for a in sc["animate"]:
            if isinstance(a, str):
                out.append(ren.get(a, a))
            elif isinstance(a, dict):
                out.append({ren.get(k, k): v for k, v in a.items()})
            else:
                out.append(a)
        sc["animate"] = out
    return doc


# ─────────────────────────────────────────────────────────────
# 🔓 แกะล็อก
# ─────────────────────────────────────────────────────────────
def _read_pack(src):
    """.mcaddon / .zip (bytes หรือ Path) -> {"<โฟลเดอร์แพ็ก>/<ที่อยู่>": bytes}"""
    data = src.read_bytes() if isinstance(src, Path) else src
    out = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir() or info.file_size > 50 * 1024 * 1024:
                continue
            name = info.filename.replace("\\", "/")
            if name.startswith("/") or ".." in name.split("/"):
                continue
            out[name] = z.read(info)
    return out


def unlock(src, keys_dir, dest_root, name="addon"):
    """-> (โฟลเดอร์ใหม่, ไฟล์ zip ของโฟลเดอร์นั้น)"""
    files = _read_pack(src)
    lock_id = None
    for k, v in files.items():
        if k.endswith("lock.id"):
            m = re.match(rb"AWLOCK ([0-9a-f]{16})", v)
            if m:
                lock_id = m.group(1).decode()
                break
    if not lock_id:
        raise ValueError("ไฟล์นี้ไม่ได้ล็อกด้วย AddonWeb (ไม่มี lock.id)")
    kf = keys_dir / f"{lock_id}.json"
    if not kf.exists():
        raise ValueError("ไม่มีกุญแจของแพ็กนี้ในเครื่อง/บัญชีนี้ — แกะได้เฉพาะเครื่อง/บัญชีที่สร้างแพ็กนี้")
    key = json.loads(kf.read_text("utf-8"))
    back = key["map"]

    def original(tok):
        o = back.get(tok)
        if o is None:
            return tok
        kind, _, rest = o.partition(":")
        if kind in ("geometry", "animation", "controller.render", "controller.animation", "var"):
            return rest
        if kind in ("bone", "short"):
            return rest
        if kind == "tex":
            return rest
        return tok

    def fix_text(s):
        s = re.sub(r"textures/a[0-9a-f]{10}/(a[0-9a-f]{10})", lambda m: original(m.group(1)), s)
        return TOKEN_RE.sub(lambda m: original(m.group(0)), s)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe = re.sub(r"[^A-Za-z0-9ก-๙ _-]", "_", name)[:40] or "addon"
    dest = dest_root / f"unlocked_{safe}_{stamp}"
    n = 1
    while dest.exists() or dest.with_suffix(".zip").exists():      # แกะ 2 ไฟล์ในวินาทีเดียวกัน -> ต่อเลขท้าย
        n += 1
        dest = dest_root / f"unlocked_{safe}_{stamp}_{n}"
    dest.mkdir(parents=True, exist_ok=False)
    for rel, data in files.items():
        if rel.endswith("lock.id"):
            continue
        top, _, inner = rel.partition("/")
        side = "RP" if top.upper().endswith("RP") else "BP"
        orig = key["paths"].get(f"{side}/{inner}")
        new_inner = orig.split("/", 1)[1] if orig else inner
        target = dest / top / new_inner
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith(TEXT_EXT):
            text = fix_text(data.decode("utf-8", errors="replace"))
            if rel.endswith(".json"):
                try:
                    text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
                except ValueError:
                    pass
            target.write_text(text, "utf-8")
        else:
            target.write_bytes(data)
    zpath = dest.with_suffix(".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(dest.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(dest).as_posix())
    return dest, zpath
