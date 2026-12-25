r"""
bulkimport.py — (V3 28 ต.ค.) 📦 นำเข้าทีละเยอะ: zip / .mcaddon / ทั้งโฟลเดอร์ / หลายไฟล์ / .bbmodel
================================================================
  แยกให้เองว่าแต่ละอย่างเป็นอะไร:
   1) แอดออน (มี manifest.json)           -> 📚 คลัง  library\addons\<ชื่อ>\  (แยกกันคนละโฟลเดอร์ ไม่ปนกับไอเทม)
   2) โฟลเดอร์ผู้เล่นที่มี .docx (แบบ V2)   -> 👗 ตู้เสื้อผ้า ล็อกให้ชื่อ Xbox ในไฟล์ .docx (ไม่มี = ชื่อโฟลเดอร์)
        โมเดล (.bbmodel / .json + รูปคู่) -> หมวด "หัว / ทรงผม"
        รูป png ที่ไม่มีโมเดล            -> หมวด "สกิน" (วาดแค่หัว = ใส่ทับหัวจริงให้เอง — wardrobe.analyze)
   3) โมเดลอื่น ๆ                          -> ไอเทมละโฟลเดอร์  models\<ชนิด>\<ชื่อ>\
        ชนิดดูจากชื่อโฟลเดอร์ในที่อยู่ (hat / chest / weapon/sword / wardrobe/head ...) ไม่มี = ชนิดที่เลือกในเว็บ
  .bbmodel ทุกไฟล์ถูกแยกเป็น โมเดล/รูป/อนิเมชั่น ไว้ในคลังเองตอน build (library.sync_bbmodels)
  นำเข้าซ้ำ (โฟลเดอร์เดิม ชื่อเดิม) = ทับไฟล์เดิม (สำรองโฟลเดอร์โมเดลไว้ก่อนทุกครั้ง)
"""
import io
import re
import zipfile
from pathlib import Path, PurePosixPath

import library
import wardrobe
from common import load_config, log, models_dir, png_size, write_bytes
from items import TOP_FOLDERS, WEAPON_FOLDERS

MODEL_EXT = (".json", ".bbmodel")
IMG_EXT = (".png",)


# ─────────────────────────────────────────────────────────────
# [1] .docx ของผู้เล่น (ยกจาก Auto Clothes V2 model_tools.read_profile_docx)
# ─────────────────────────────────────────────────────────────
def docx_lines(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for para in re.findall(r"<w:p(?:\s[^>]*)?>.*?</w:p>", xml, flags=re.S):
        t = "".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", para, flags=re.S))
        for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
            t = t.replace(a, b)
        if t.strip():
            out.append(t.strip())
    return out


def text_lines(data):
    """ไฟล์ .txt (บางคนส่งเป็น New Text Document.txt) -> บรรทัด"""
    for enc in ("utf-8-sig", "utf-16", "cp874"):
        try:
            txt = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        txt = data.decode("utf-8", "replace")
    return [ln.strip() for ln in txt.splitlines() if ln.strip()]


def is_profile(rel, data):
    """ไฟล์ข้อมูลผู้เล่น: .docx หรือ .txt ที่มีบรรทัด Xbox"""
    low = rel.lower()
    if low.endswith(".docx"):
        return True
    return low.endswith(".txt") and any("xbox" in ln.lower() for ln in text_lines(data))


def read_profile(data, rel="x.docx"):
    """-> {"xbox": ชื่อ Xbox หรือ None, "role": ชื่อตัวโรล หรือ None}"""
    try:
        lines = text_lines(data) if rel.lower().endswith(".txt") else docx_lines(data)
    except (zipfile.BadZipFile, KeyError, OSError):
        return {"xbox": None, "role": None}
    info = {"xbox": None, "role": None}
    for line in lines:
        low = line.lower()
        if info["xbox"] is None and "xbox" in low:
            m = re.search(r"xbox\s*[:：]?\s*(.+)$", line, flags=re.I)
            if m and m.group(1).strip():
                info["xbox"] = m.group(1).strip()
        elif info["role"] is None and "ชื่อตัวโรล" in line:
            v = re.split(r"[:：]", line, 1)[1].strip() if re.search(r"[:：]", line) else ""
            v = re.split(r"\s+ชื่อ", v)[0].strip()
            if v:
                info["role"] = v
    if info["xbox"] is None:
        plain = [ln for ln in lines if ":" not in ln and "：" not in ln and len(ln) <= 32]
        if plain:
            info["xbox"] = plain[-1].strip()
    if info["xbox"]:
        info["xbox"] = info["xbox"].strip().strip(".,;").strip()
    return info


def strip_numbering(name):
    """'12) fushinoel' -> 'fushinoel' (เลขนำหน้าเป็นแค่ลำดับ)"""
    return re.sub(r"^\s*\d+\s*[\)\].:\-–]\s*", "", str(name)).strip() or str(name).strip()


# ─────────────────────────────────────────────────────────────
# [2] แยกประเภท
# ─────────────────────────────────────────────────────────────
def _parent(rel):
    return rel.rsplit("/", 1)[0] if "/" in rel else ""


def _is_geo(data):
    head = data[:4096].decode("utf-8", "ignore")
    return '"minecraft:geometry"' in head or bool(re.search(r'"geometry\.[^"]*"\s*:', head))


def _is_anim(data):
    return '"animations"' in data[:4096].decode("utf-8", "ignore")


def _stem(name):
    n = PurePosixPath(name).name
    for suf in (".geo.json", ".animation.json", ".animations.json", ".json", ".bbmodel", ".png"):
        if n.lower().endswith(suf):
            return n[: -len(suf)]
    return PurePosixPath(n).stem


def _target_of(rel, default):
    """ชนิดจากชื่อโฟลเดอร์ในที่อยู่ เช่น .../hat/x.json -> "hat" / .../weapon/sword/... -> "weapon/sword" """
    parts = [p.lower() for p in rel.split("/")[:-1]]
    for i, p in enumerate(parts):
        if p in ("wardrobe", "ตู้เสื้อผ้า") and i + 1 < len(parts) and parts[i + 1] in wardrobe.CAT_ALIASES:
            return f"wardrobe/{wardrobe.CAT_ALIASES[parts[i + 1]]}"
        if TOP_FOLDERS.get(p) == "sword":
            sub = parts[i + 1] if i + 1 < len(parts) and parts[i + 1] in WEAPON_FOLDERS else None
            return f"weapon/{sub}" if sub else "weapon"
        if p in TOP_FOLDERS:
            return p
    return default


def _groups(files):
    """ไฟล์ในโฟลเดอร์เดียวกัน -> [{"model", "texture", "anims"}] + รูปที่ไม่มีโมเดล"""
    models = [(r, d) for r, d in files if r.lower().endswith(".bbmodel") or (r.lower().endswith(".json") and _is_geo(d))]
    anims = [(r, d) for r, d in files if r.lower().endswith(".json") and not _is_geo(d) and _is_anim(d)]
    pngs = [(r, d) for r, d in files if r.lower().endswith(IMG_EXT) and png_size(d)
            and not r.lower().endswith((".icon.png", "_mer.png"))]
    # .bbmodel มีรูปในตัว -> .json ชื่ออื่นที่ไม่มีรูปคู่ = ไฟล์ export ซ้ำของตัวเดียวกัน (กฎเดียวกับ V2)
    if any(r.lower().endswith(".bbmodel") for r, _ in models):
        stems = {_stem(pr).lower() for pr, _ in pngs}
        models = [(r, d) for r, d in models if r.lower().endswith(".bbmodel") or _stem(r).lower() in stems]
    out, used = [], set()
    for r, d in models:
        st = _stem(r).lower()
        tex = next(((pr, pd) for pr, pd in pngs if _stem(pr).lower() == st and pr not in used), None)
        out.append({"model": (r, d), "texture": tex, "anims": [a for a in anims if _stem(a[0]).lower() == st]})
        if tex:
            used.add(tex[0])
    # จับคู่ที่เหลือ: โมเดล .json ที่ไม่มีรูปชื่อเดียวกัน + รูปที่เหลือ (เรียงตามชื่อ) / .bbmodel มีรูปในตัวแล้ว
    left = [p for p in pngs if p[0] not in used]
    need = [g for g in out if g["texture"] is None and g["model"][0].lower().endswith(".json")]
    if need and len(need) == len(left):
        for g, p in zip(sorted(need, key=lambda g: g["model"][0].lower()), sorted(left, key=lambda p: p[0].lower())):
            g["texture"] = p
            used.add(p[0])
    elif len(need) == 1 and len(left) > 1:
        # โมเดลเดียว หลายรูป -> ชุดละรูป (เช่น "มีสองหัว" = ทรงเดียวกันสองสี)
        g = need[0]
        out.remove(g)
        for i, p in enumerate(sorted(left, key=lambda p: p[0].lower()), 1):
            out.append({**g, "texture": p, "as": f"{_stem(g['model'][0])}_{i}"})
            used.add(p[0])
    if len(out) == 1 and not out[0]["anims"]:
        out[0]["anims"] = anims
    loose = [p for p in pngs if p[0] not in used]
    return out, loose


def plan(files, default_target="hat"):
    """[(ที่อยู่, bytes)] -> แผนนำเข้า {"addons", "players", "items", "skipped"} (ยังไม่เขียนอะไร)"""
    files = library.expand(files)
    # 1) แอดออน: โฟลเดอร์ที่มี manifest.json (BP + RP ในโฟลเดอร์เดียวกัน = แอดออนเดียว)
    packs = sorted({_parent(r) for r, _ in files if r.lower().endswith("manifest.json")}, key=len)
    packs = [p for p in packs if not any(p != q and p.startswith(q + "/") for q in packs)]   # pack ซ้อน pack = นับตัวนอก
    kinds = {}
    for r, d in files:
        if r.lower().endswith("manifest.json") and _parent(r) in packs:
            txt = d.decode("utf-8", "ignore")
            kinds[_parent(r)] = "rp" if '"resources"' in txt else "bp"
    by_root = {}
    for p in packs:
        parent = _parent(p)
        siblings = [q for q in packs if _parent(q) == parent]
        # BP + RP คู่กันในโฟลเดอร์เดียว = แอดออนเดียว (ชื่อโฟลเดอร์แม่) / นอกนั้น = แพ็กละแอดออน
        pair = parent and len(siblings) == 2 and {kinds.get(q) for q in siblings} == {"rp", "bp"}
        by_root.setdefault(parent if pair else p, []).append(p)
    addons, taken = [], set()
    for root, ps in by_root.items():
        fs = []
        for r, d in files:
            if any(r == p or r.startswith(p + "/") for p in ps):
                fs.append((r[len(root) + 1:] if root else r, d))
                taken.add(r)
        addons.append({"name": PurePosixPath(root).name if root else PurePosixPath(ps[0]).name, "files": fs})
    rest = [(r, d) for r, d in files if r not in taken]
    # 2) โฟลเดอร์ผู้เล่น (.docx / .txt ที่มีชื่อ Xbox)
    profs = {r for r, d in rest if is_profile(r, d)}
    doc_dirs = sorted({_parent(r) for r in profs}, key=len, reverse=True)
    players, taken = [], set()
    for dd in doc_dirs:
        fs = [(r, d) for r, d in rest if r not in taken and (dd == "" or r.startswith(dd + "/"))]
        taken |= {r for r, _ in fs}
        doc_r, doc = next((r, d) for r, d in fs if r in profs and _parent(r) == dd)
        prof = read_profile(doc, doc_r)
        folder = PurePosixPath(dd).name if dd else "player"
        owner = prof["xbox"] or strip_numbering(folder)
        groups, loose = [], []
        by_dir = {}
        for r, d in fs:
            by_dir.setdefault(_parent(r), []).append((r, d))
        for dfs in by_dir.values():
            g, lz = _groups(dfs)
            groups += g
            loose += lz
        players.append({"folder": folder, "owner": owner, "from_docx": bool(prof["xbox"]),
                        "role": prof["role"], "models": groups, "skins": loose})
    rest = [(r, d) for r, d in rest if r not in taken]
    # 3) โมเดลทั่วไป -> ไอเทมละโฟลเดอร์
    items, skipped = [], []
    by_dir = {}
    for r, d in rest:
        by_dir.setdefault(_parent(r), []).append((r, d))
    for dd, dfs in by_dir.items():
        figura = any(PurePosixPath(r).name.lower() == "avatar.json" for r, _ in dfs)
        if figura:                                       # โฟลเดอร์ Figura = ชิ้นเดียวทั้งโฟลเดอร์ (ตู้เสื้อผ้า)
            items.append({"target": _target_of(dfs[0][0], default_target), "name": PurePosixPath(dd).name or "figura",
                          "files": [(PurePosixPath(r).name, d) for r, d in dfs], "figura": True})
            continue
        groups, loose = _groups(dfs)
        for g in groups:
            r = g["model"][0]
            items.append({"target": _target_of(r, default_target), "name": g.get("as") or _stem(r), "files": _group_files(g)})
        tgt = _target_of(dd + "/x", default_target) if dd else default_target
        for r, d in loose:
            if tgt == "wardrobe/skin":
                items.append({"target": tgt, "name": _stem(r), "files": [(PurePosixPath(r).name, d)]})
            else:
                skipped.append(r)
        skipped += [r for r, _ in dfs if not r.lower().endswith((".json", ".bbmodel", ".png", ".docx", ".lua", ".txt"))]
    return {"addons": addons, "players": players, "items": items, "skipped": skipped}


# ─────────────────────────────────────────────────────────────
# [3] เขียนลงโฟลเดอร์โมเดล / คลัง
# ─────────────────────────────────────────────────────────────
def _group_files(g):
    """โมเดล 1 ชุด -> [(ชื่อไฟล์, bytes)] ชื่อเดียวกันทั้งโมเดล/รูป/อนิเมชั่น (โปรแกรมจับคู่ด้วยชื่อ)"""
    r, d = g["model"]
    out = g.get("as") or _stem(r)
    files = [(out + (".bbmodel" if r.lower().endswith(".bbmodel") else ".json"), d)]
    if g["texture"]:
        files.append((out + ".png", g["texture"][1]))
    if len(g["anims"]) == 1:
        files.append((out + ".animation.json", g["anims"][0][1]))
    else:
        files += [(PurePosixPath(ar).name, ad) for ar, ad in g["anims"]]
    return files
def _target_dir(md, target):
    parts = [p for p in str(target).replace("\\", "/").split("/") if p]
    if not parts or any(p in ("..", ".") for p in parts):
        raise ValueError("ชนิดปลายทางไม่ถูกต้อง")
    if parts[0].lower() == "wardrobe":
        if len(parts) < 2 or parts[1].lower() not in wardrobe.CAT_ALIASES:
            raise ValueError("หมวดตู้เสื้อผ้าไม่ถูกต้อง")
    elif TOP_FOLDERS.get(parts[0].lower()) is None:
        raise ValueError(f"ชนิดปลายทางไม่ถูกต้อง ({target})")
    return Path(md).joinpath(*parts)


def apply(p, conf=None):
    """เขียนตามแผน -> รายงาน (ยังไม่ build — ผู้เรียก build เอง)"""
    conf = conf or load_config()
    md = models_dir(conf)
    rep = {"addons": [], "players": [], "items": [], "skipped": p["skipped"][:30], "skipped_count": len(p["skipped"]),
           "notes": [], "owner_dirs": []}
    for a in p["addons"]:
        name, idx = library.import_addon(a["name"], a["files"])
        rep["addons"].append({"name": name, "models": len(idx["entries"]), "files": len(a["files"])})
    for pl in p["players"]:
        sub = library.disk_name(strip_numbering(pl["folder"]), "player")
        made = []
        for g in pl["models"]:
            dest = md / "wardrobe" / "head" / sub
            fs = _group_files(g)
            for name, data in fs:
                write_bytes(dest / name, data)
            made.append(f"หัว: {fs[0][0]}")
            rep["owner_dirs"].append((dest, pl["owner"], pl["role"]))
        for r, d in pl["skins"]:
            dest = md / "wardrobe" / "skin" / sub
            write_bytes(dest / PurePosixPath(r).name, d)
            made.append(f"สกิน: {PurePosixPath(r).name}")
            rep["owner_dirs"].append((dest, pl["owner"], pl["role"]))
        if not made:
            rep["notes"].append(f"{pl['folder']}: ไม่มีโมเดล/รูปที่ใช้ได้ — ข้าม")
        if not pl["from_docx"]:
            rep["notes"].append(f"{pl['folder']}: ไม่เจอชื่อ Xbox ใน .docx — ใช้ชื่อโฟลเดอร์ «{pl['owner']}» แทน")
        rep["players"].append({"folder": pl["folder"], "owner": pl["owner"], "role": pl["role"], "made": made})
    for it in p["items"]:
        base = _target_dir(md, it["target"])
        dest = base / library.disk_name(it["name"], "item")
        for name, data in it["files"]:
            write_bytes(dest / name, data)
        rep["items"].append({"target": it["target"], "name": it["name"], "folder": str(dest.relative_to(md)).replace("\\", "/")})
    log.info("นำเข้าทีละเยอะ: แอดออน %d, ผู้เล่น %d, ไอเทม/ชุด %d, ข้าม %d ไฟล์",
             len(rep["addons"]), len(rep["players"]), len(rep["items"]), len(p["skipped"]))
    return rep


def lock_owners(rep, conf=None):
    """หลัง build: ชุดในตู้ที่มาจากโฟลเดอร์ผู้เล่น -> ล็อกชื่อ Xbox + ตั้งชื่อในเกม (ไฟล์ .wardrobe.json)"""
    conf = conf or load_config()
    dirs = {Path(d).resolve(): (o, role) for d, o, role in rep.get("owner_dirs", [])}
    if not dirs:
        return 0
    items, _ = wardrobe.scan(models_dir(conf))
    per_dir = {}
    for it in items:
        per_dir.setdefault(Path(it.folder).resolve(), []).append(it)
    n = 0
    for d, (owner, role) in dirs.items():
        its = per_dir.get(d, [])
        for it in its:
            wardrobe.ensure_settings(it)
            base = role or owner
            name = base if len(its) == 1 else f"{base} · {it.stem}"
            # (V3) ชุดของผู้เล่น: ตาเรืองแสง + ตากระพริบ (บอทหาตาให้) — ผมฟิสิกส์เปิดอยู่แล้วเป็นค่าเริ่มต้น
            wardrobe.save_settings(it, {"owners": [owner], "name": name[:60], "eyes": {"glow": True, "blink": True}})
            n += 1
    return n


def from_folder(path):
    """โฟลเดอร์ในเครื่อง -> [(ที่อยู่ (ขึ้นด้วยชื่อโฟลเดอร์), bytes)]"""
    root = Path(path)
    if not root.is_dir():
        raise ValueError("ไม่พบโฟลเดอร์นี้")
    out, total = [], 0
    for f in sorted(root.rglob("*")):
        if f.is_file() and "__MACOSX" not in f.relative_to(root).parts:
            total += f.stat().st_size
            if total > library.MAX_UNZIP:
                raise ValueError("โฟลเดอร์ใหญ่เกินไป (เกิน 600MB)")
            out.append((f"{root.name}/{f.relative_to(root).as_posix()}", f.read_bytes()))
    return out
