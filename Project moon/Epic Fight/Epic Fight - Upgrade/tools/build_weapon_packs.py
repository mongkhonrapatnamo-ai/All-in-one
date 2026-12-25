# -*- coding: utf-8 -*-
r"""
build_weapon_packs.py — แพ็กแยกรายอาวุธ "ทุกชิ้น" 2 แบบ (มีอนิเมชั่น / ไม่มีอนิเมชั่น) + ล็อกโค้ด  (21 ต.ค. 2026)
  ผู้ใช้: "ทำแยกให้แต่ละอาวุธด้วย แบบอาวุธนึงแยกออกมาทั้งอนิเมชั่นกับไม่มีอนิเมชั่น แยกมาอีกโฟลเดอร์นึงมานะ ทำทุกอาวุธเลย
          ... ล็อกไฟล์ให้ด้วย ที่เป็นแยกอาวุธในแต่ละแอดออนอะ ล็อกโค้ดด้วย ด้วยโปรแกรมที่ผมทำ"
  ต่อยอดจาก tools/build_spear_only.py (12 ต.ค. หอกม่วงชิ้นเดียว) -> ทุกชิ้น / ตัดแบบทั่วไปตามการอ้างอิงจริง (ไม่ผูกกับชื่ออาวุธ)

  ต้นทาง (อ่านอย่างเดียว): มีอนิเมชั่น   = แพ็กหลัก EpicFight - YKatana - Scythe (โครงแยกโฟลเดอร์ย่อย — ใช้ตามที่เป็น)
                          ไม่มีอนิเมชั่น = Epic Fight 4/Epic Fight - No Animation (tools/build_noanim.py)
  ปลายทาง: OUT/<ลำดับ> <ชื่อ>/{มีอนิเมชั่น,ไม่มีอนิเมชั่น}/{BP, RP, <ชื่อแพ็ก>.mcaddon}
           ทุกไฟล์ในนี้ล็อกแล้ว = V2/tools/addon_lock.py (สูตรเดียวกับโปรแกรม Test Addon Project ของผู้ใช้: สุ่ม UUID + obfuscate JS + เข้ารหัส JSON)
           ฉบับไม่ล็อก (ตรวจ/ดูโค้ด) = _work/weapon_packs/<ชื่อ>/{anim,noanim} — สร้างใหม่ทุกรอบ (ของรอบก่อนลงถังขยะ)

  มีอนิเมชั่น: ไม่ถืออาวุธชิ้นนี้ = ระบบ Epic Fight มือเปล่า/ของทั่วไปคงไว้ (เหมือนแพ็กหลัก)
    ตัด: ไอเทม / attachable / สคริปต์สกิล (BP/scripts/skills) / entity ของชิ้นอื่น / lore ของชิ้นอื่น
         ตัวแปรถือ v.mb_hold_* = ตัดชื่อไอเทมอื่นออก (เหลือไม่มี = 0.0) / render controller ที่ถือชิ้นนี้แล้วไม่มีทางขึ้น (โมเดลอาวุธอื่น)
         แล้วไล่ตัด โมเดล / ลาย / particle / เสียง / ไอคอน ที่ไม่มีใครอ้างแล้ว
    คงไว้: ท่าทั้งหมด (คลิป + ตัวคุมท่า — ช่องของชิ้นอื่นน้ำหนัก 0 เพราะตัวแปรถือ = 0 / ตัดคลิปต้องรื้อตัวคุมท่า เสี่ยงท่าพัง ~1.3 MB)
          combo.js ทั้งไฟล์ (ตารางตามไอเทม — ชิ้นที่ไม่มีไม่ถูกเรียก) / BP mb_input.ac.json / BP player.json
  ไม่มีอนิเมชั่น: แบบเดียวกัน + คลิปที่ไม่มีใครอ้าง / input.js เหลือปุ่มของชิ้นนี้ / skill_sounds เหลือท่าของชิ้นนี้
  ของที่ "ต้นทางเองก็ไม่มีใครอ้าง" (ลายที่เกมใช้เอง / ชื่อที่สคริปต์ประกอบเอง) = ไม่แตะ
  ตรวจทุกแพ็กด้วย tools/validate_pack.py ก่อนล็อก (ไม่ผ่าน = หยุด)
  (21 ต.ค. 19:20) ผู้ใช้: "ทำของอาวุธทั้งหมด แบบไม่มีอนิเมชั่นมาให้ด้วยนะ ก็จะแยกไว้อีกโฟลเดอร์นึงให้หน่อย"
    -> แพ็ก No Animation ทั้งชุด (ทุกอาวุธ) ล็อกแล้ว โฟลเดอร์แยก
  (21 ต.ค. 21:00) ผู้ใช้: "แล้วอันที่มีอนิเมชั่น อาวุธทั้งหมดละ" -> SETS["all"] 2 แบบ -> `Epic Fight - อาวุธทั้งหมด\` (แทนโฟลเดอร์ไม่มีอนิเมชั่นอย่างเดียว)
  (21 ต.ค. 19:40) ผู้ใช้: "เอาธนูออกให้หน่อย แยกมาอีกโฟลเดอร์ แอดออนอีกอันที่ไม่มีธนูแต่มีอาวุธอื่นครบ"
    -> SETS = แพ็กหลายอาวุธ (ตัดแบบเดียวกับแพ็กแยก แต่เหลือหลายชิ้น): nobow = ทุกชิ้นยกเว้นธนู 2 แบบ -> OUT_SETS[...]
       (ทำเมื่อสร้างครบทุกชิ้น หรือใส่ --set <ชื่อ>)

  python tools/build_weapon_packs.py [ชื่อ ...] [--no-lock]     ชื่อ = key ใน WEAPONS (ไม่ใส่ = ทุกชิ้น)
"""
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402

WORK = TOOLS.parent
SRC_A = WORK / "EpicFight - YKatana - Scythe"
SRC_N = WORK.parent / "Epic Fight 4" / "Epic Fight - No Animation"
OUT = WORK / "Epic Fight - แยกอาวุธ"
# แพ็กหลายอาวุธ: ชื่อ -> (โฟลเดอร์, ชื่อแพ็ก, คำอธิบาย, key ที่เหลือ (ฟังก์ชันจาก WEAPONS))
SETS = {
    "all": ("Epic Fight - อาวุธทั้งหมด", "Epic Fight - All Weapons", "Epic Fight อาวุธครบทุกชิ้น", lambda ws: list(ws)),
    "nobow": ("Epic Fight - ไม่มีธนู", "Epic Fight - No Bow", "Epic Fight อาวุธครบทุกชิ้นยกเว้นธนู",
              lambda ws: [k for k in ws if k != "bow"]),
}
STAGE = WORK / "_work" / "weapon_packs"
LOCK_TOOLS = Path(r"E:\Auto Clothes\Auto Clothes - V2") / "tools"
SRC_W = Path(r"E:\Auto Clothes\Auto Clothes - V2") / "EpicFight-Wardrobe"     # ตู้เสื้อผ้า (อ่านอย่างเดียว) -> <ชุด>\ตู้เสื้อผ้า\

# key -> (ไอเทม, ชื่อโฟลเดอร์, ชื่อแพ็ก, สคริปต์ของชิ้นนี้, entity ของชิ้นนี้, เลขท่าสกิล)
#   สคริปต์ = ชื่อไฟล์ (ไม่มี .js) — แพ็กหลัก: BP/scripts/skills/ / No Animation: BP/scripts/
#   No Animation มีเพิ่ม: โล่ = guard_na (ยกโล่ + กันดาเมจระหว่างสกิล) / เคียว = scythe_combo (ท่าตี 3 ไม้)
WEAPONS = {
    "axe": ("mb:axe", "ขวานดารา (Axe)", "Axe", ["skill_axe"], [], (1, 2, 3)),
    "dagger": ("mb:dagger", "มีดคู่เงา (Dagger)", "Dagger", ["skill_dagger"], [], (4, 5, 6)),
    "katana": ("mb:onimaru_kunitsuna", "Onimaru Kunitsuna (คาตานะ)", "Onimaru Kunitsuna", ["skill_katana"], [], (7, 8, 9)),
    "spear": ("mb:dark_spear", "Dark Spear (หอกม่วง)", "Dark Spear", ["skill_spear"], [], (10, 11, 12)),
    "ykatana": ("mb:yume_katana", "Yume Katana (คาตานะ Yume)", "Yume Katana", ["skill_ykatana"], [], (13, 14, 15)),
    "scythe": ("mb:yume_shirokane", "Yume Shirokane (เคียว)", "Yume Shirokane", ["scythe_combo"], [], ()),
    "guitar": ("mb:guitasyckle", "Guitasyckle (กีตาร์เคียว)", "Guitasyckle", ["skill_guitar"], [], (19, 20, 21)),
    "gothic": ("mb:gothic_sword", "Gothic Sword (ดาบหมู)", "Gothic Sword", ["skill_gothic"], [], (22, 23, 24)),
    "shield": ("mb:aegis_shield", "Aegis Shield (โล่)", "Aegis Shield", ["skill_shield", "guard_na"], [], (25, 26, 27)),
    "lance": ("mb:lance", "Lance (หอกปา)", "Lance", ["lance_throw"], ["mb:thrown_lance", "mb:lance_stuck"], ()),
    "reigirisu": ("mb:reigirisu", "Reigirisu", "Reigirisu", [], [], ()),
    "bow": ("mb:bow", "Sci-Fi Bow (ธนู)", "Sci-Fi Bow", ["bow"], ["mb:bow_arrow", "mb:bow_arrow_blast", "mb:bow_arrow_stun"], (28, 29)),
    "demon_spell": ("mb:demon_spell", "DEMON Spell (เวท)", "DEMON Spell", ["demon_spell"], [], ()),
}
# สคริปต์ของอาวุธ (ที่เหลือ = สคริปต์กลาง คงไว้ทุกแพ็ก)
WEAPON_SCRIPTS = {s for w in WEAPONS.values() for s in w[3]}
TEXT_EXT = (".json", ".js", ".lang", ".material", ".txt")
IMG_EXT = (".png", ".tga", ".jpg", ".jpeg")
SND_EXT = (".ogg", ".wav", ".fsb", ".mp3")

log = []


def say(m=""):
    log.append(m)
    print(m)


def jl(data):
    return json.loads(jsonc.strip(data.decode("utf-8-sig")))


def jd(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_pack(root):
    files = {}
    for top in ("BP", "RP"):
        for p in sorted((root / top).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                files[p.relative_to(root).as_posix()] = p.read_bytes()
    return files


def read_wardrobe():
    """ตู้เสื้อผ้า BP + RP — ไม่เอาไฟล์ต้นทางของชุด (แบบ wardrobe_core.export_mcaddon / game_launch.wardrobe_source_files)"""
    sys.path.insert(0, str(LOCK_TOOLS))
    from game_launch import wardrobe_source_files
    skip = wardrobe_source_files(SRC_W)
    files = read_pack(SRC_W)
    return {r: d for r, d in files.items() if not (r.startswith("RP/") and r[3:] in skip)}


def text_of(files, rel):
    try:
        return files[rel].decode("utf-8-sig")
    except UnicodeDecodeError:
        return ""


def find_one(files, pred, what):
    hits = [r for r in files if pred(r)]
    if len(hits) != 1:
        raise SystemExit(f"✘ หา {what} ไม่ได้ (เจอ {len(hits)})")
    return hits[0]


# ═════════════════════════════ ตัดตามการอ้างอิง (ทั่วไป) ═════════════════════════════

def unreferenced(files):
    """ของที่ไม่มีใครอ้าง -> set ของ (ชนิด, ตัว) — ชนิด: file (ลบไฟล์) / sound (นิยามเสียง) / icon (ไอคอนใน item_texture)
       ค้นในข้อความทุกไฟล์ยกเว้นโมเดล (โมเดลไม่อ้างอะไร — ใหญ่สุดในแพ็ก ไม่ต้องค้น)"""
    texts = {r: text_of(files, r) for r in files if r.endswith(TEXT_EXT) and not r.startswith("RP/models/")}
    corpus = "\n".join(texts.values())
    q = lambda s: corpus.count(f'"{s}"') + corpus.count(f"'{s}'") + corpus.count(f"`{s}`")  # noqa: E731
    out = set()
    for r in files:
        if r.startswith("RP/models/") and r.endswith(".json"):
            try:
                ids = [g["description"]["identifier"] for g in jl(files[r]).get("minecraft:geometry", [])]
            except Exception:
                continue
            if ids and not any(q(i) for i in ids):
                out.add(("file", r))
        elif r.startswith("RP/particles/") and r.endswith(".json"):
            try:
                pid = jl(files[r])["particle_effect"]["description"]["identifier"]
            except Exception:
                continue
            own = texts[r]
            if q(pid) - (own.count(f'"{pid}"')) <= 0:
                out.add(("file", r))
        elif r.startswith("RP/textures/") and r.lower().endswith(IMG_EXT):
            base = r[3:].rsplit(".", 1)[0]
            if not (corpus.count(base + '"') or corpus.count(base + "'") or any(corpus.count(base + e + '"') for e in IMG_EXT)):
                out.add(("file", r))
        elif r.startswith("RP/sounds/") and r.lower().endswith(SND_EXT):
            base = r[3:].rsplit(".", 1)[0]
            if not (corpus.count(base + '"') or corpus.count(base + "'")):
                out.add(("file", r))
    sdp = "RP/sounds/sound_definitions.json"
    if sdp in files:
        own = texts[sdp]
        for k in jl(files[sdp]).get("sound_definitions", {}):
            if k.startswith("mb.") and q(k) - own.count(f'"{k}"') <= 0:
                out.add(("sound", k))
    itp = "RP/textures/item_texture.json"
    if itp in files:
        own = texts[itp]
        for k in jl(files[itp]).get("texture_data", {}):
            if q(k) - own.count(f'"{k}"') <= 0:
                out.add(("icon", k))
    return out


def prune_refs(files, protected):
    """ตัดของที่ไม่มีใครอ้างซ้ำจนนิ่ง (ตัดไฟล์ particle แล้วลายของมันหลุดตาม ฯลฯ) — protected = ที่ต้นทางเองก็ไม่มีใครอ้าง"""
    total = {"file": 0, "sound": 0, "icon": 0}
    while True:
        gone = unreferenced(files) - protected
        if not gone:
            break
        sd_keys = {k for t, k in gone if t == "sound"}
        ic_keys = {k for t, k in gone if t == "icon"}
        for t, k in gone:
            if t == "file":
                files.pop(k, None)
            total[t] += 1
        if sd_keys:
            d = jl(files["RP/sounds/sound_definitions.json"])
            d["sound_definitions"] = {k: v for k, v in d["sound_definitions"].items() if k not in sd_keys}
            files["RP/sounds/sound_definitions.json"] = jd(d)
        if ic_keys:
            d = jl(files["RP/textures/item_texture.json"])
            d["texture_data"] = {k: v for k, v in d["texture_data"].items() if k not in ic_keys}
            files["RP/textures/item_texture.json"] = jd(d)
    say(f"  ตัดของที่ไม่มีใครอ้าง: ไฟล์ {total['file']} / นิยามเสียง {total['sound']} / ไอคอน {total['icon']}")


# ═════════════════════════════ ตัดของชิ้นอื่น (ใช้ทั้งสองแบบ) ═════════════════════════════

def pick(keys):
    """key ที่เหลือ -> (ไอเทม, สคริปต์, entity, เลขท่าสกิล) รวมทุกชิ้น"""
    items, scripts, ents, variants = set(), set(), set(), set()
    for k in keys:
        item, _f, _n, sc, en, va = WEAPONS[k]
        items.add(item)
        scripts |= set(sc)
        ents |= set(en)
        variants |= set(va)
    return items, scripts, ents, variants


def drop_other_items(files, items):
    """ตัดไอเทมอาวุธที่ไม่อยู่ในชุด — ไอเทมอื่น (ของตู้เสื้อผ้า: ตู้ / เมนูชุด / ...) คงไว้"""
    all_items = {w[0] for w in WEAPONS.values()}
    gone = []
    for r in [r for r in files if r.startswith("BP/items/") and r.endswith(".json")]:
        i = jl(files[r])["minecraft:item"]["description"]["identifier"]
        if i in all_items and i not in items:
            files.pop(r)
            gone.append(Path(r).stem)
    say(f"  ไอเทม: เหลือ {', '.join(sorted(items))} / ตัด {len(gone)}")


def drop_other_attachables(files, items):
    all_items = {w[0] for w in WEAPONS.values()}
    gone = []
    for r in [r for r in files if r.startswith("RP/attachables/") and r.endswith(".json")]:
        i = jl(files[r])["minecraft:attachable"]["description"]["identifier"]
        if i in all_items and i not in items:
            files.pop(r)
            gone.append(i)
    say(f"  attachable: ตัด {len(gone)}")


def drop_other_entities(files, keep_ids):
    gone = []
    for r in [r for r in files if (r.startswith("BP/entities/") or r.startswith("RP/entity/")) and r.endswith(".json")]:
        d = jl(files[r])
        i = (d.get("minecraft:entity") or d.get("minecraft:client_entity"))["description"]["identifier"]
        if i != "minecraft:player" and i not in keep_ids:
            files.pop(r)
            gone.append(i)
    say(f"  entity: เหลือ {sorted(keep_ids) or '-'} / ตัด {sorted(set(gone))}")


def prune_js_map(text, start_marker, keep):
    """ตาราง JS แบบ new Map([ ["mb:xxx", { ... }], ... ]) -> เหลือแต่ key ใน keep (แบบ build_spear_only.prune_js_map แต่หลายตัว)"""
    lines = text.split("\n")
    out, i, removed = [], 0, []
    while i < len(lines):
        m = re.match(r'^(\s*)\["(mb:[a-z_]+)", \{', lines[i])
        if m and start_marker in text:
            ind, key = m.group(1), m.group(2)
            j = i
            while j < len(lines) and not lines[j].startswith(ind + "}],"):
                j += 1
            if key not in keep:
                removed.append(key)
            else:
                out.extend(lines[i:j + 1])
            i = j + 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), removed


def drop_other_scripts(files, keep, items):
    """สคริปต์ของอาวุธอื่นออก + บรรทัด import ใน main.js"""
    gone = set()
    for r in [r for r in files if r.startswith("BP/scripts/") and r.endswith(".js")]:
        name = Path(r).stem
        if name in WEAPON_SCRIPTS and name not in keep:
            files.pop(r)
            gone.add(name)
    mp = "BP/scripts/main.js"
    lines = text_of(files, mp).split("\n")
    out = [ln for ln in lines if not (m := re.match(r'^\s*import\s+"\./(?:skills/)?([A-Za-z0-9_]+)(?:\.js)?";', ln)) or m.group(1) not in gone]
    files[mp] = "\n".join(out).encode("utf-8")
    # lore.js: ตาราง WEAPONS เหลือชิ้นที่อยู่ในแพ็ก
    lp = "BP/scripts/lore.js"
    if lp in files:
        t, rem = prune_js_map(text_of(files, lp), "const WEAPONS = new Map", items)
        files[lp] = t.encode("utf-8")
    else:
        rem = []
    say(f"  สคริปต์: ตัด {sorted(gone)} (main.js ตัด import ตาม) / lore ตัด {len(rem)}")


def drop_ui(files, keys):
    ui = [r for r in files if r.startswith("RP/ui/")]
    if "demon_spell" not in keys and ui and all("demon_spell" in r or Path(r).name == "_ui_defs.json" for r in ui):
        defs = text_of(files, "RP/ui/_ui_defs.json")
        if all("demon_spell" in x for x in re.findall(r'"(ui/[^"]+)"', defs)):
            for r in ui:
                files.pop(r)
            say("  ui/: ตัด (ของ DEMON Spell)")


def manifests(files, name, desc):
    mapping, docs = {}, {}
    for top in ("BP", "RP"):
        rel = f"{top}/manifest.json"
        m = jl(files[rel])
        m["header"]["name"] = f"{name} [{top}]"
        m["header"]["description"] = desc
        for o in [m["header"]] + list(m.get("modules", [])):
            new = str(uuid.uuid4())
            mapping[o["uuid"]] = new
            o["uuid"] = new
        docs[rel] = m
    for rel, m in docs.items():
        for dep in m.get("dependencies", []):
            if dep.get("uuid") in mapping:
                dep["uuid"] = mapping[dep["uuid"]]
        files[rel] = jd(m)


# ═════════════════════════════ มีอนิเมชั่น ═════════════════════════════

def anim_entity(files, keep_items):
    ep = find_one(files, lambda r: r.startswith("RP/entity/") and r.endswith("player.entity.json"), "player.entity.json")
    ent = jl(files[ep])
    d = ent["minecraft:client_entity"]["description"]
    hold, lists, pre = {}, {}, []
    for line in d["scripts"]["pre_animation"]:
        m = re.match(r"^v\.mb_hold_(\w+) = q\.is_item_name_any\('slot\.weapon\.mainhand', 0, (.*)\);$", line)
        if m:
            lists[m.group(1)] = re.findall(r"'([^']+)'", m.group(2))
            items = [i for i in lists[m.group(1)] if i in keep_items]
            hold[m.group(1)] = 1 if items else 0
            line = (f"v.mb_hold_{m.group(1)} = q.is_item_name_any('slot.weapon.mainhand', 0, {', '.join(repr(i) for i in items)});"
                    if items else f"v.mb_hold_{m.group(1)} = 0.0;")
        pre.append(line)
    d["scripts"]["pre_animation"] = pre
    # render controller ที่ถือชิ้นไหนในแพ็กก็ขึ้นไม่ได้ (ต้องถือชิ้นที่ตัดไป / ห้ามถือชิ้นที่เหลือ) = ตัด
    dead = []
    for r in d["render_controllers"]:
        if not isinstance(r, dict):
            continue
        n, cond = next(iter(r.items()))
        terms = re.findall(r"(!?)\(variable\.mb_hold_(\w+) \?\? 0\.0\)", cond)
        if not n.startswith("controller.render.mb_") or not terms or any(v not in hold for _neg, v in terms):
            continue
        def ok(item):
            return all((item not in lists[v]) if neg else (item in lists[v]) for neg, v in terms)
        if not any(ok(i) for i in keep_items):
            dead.append(n)
    d["render_controllers"] = [r for r in d["render_controllers"] if (next(iter(r)) if isinstance(r, dict) else r) not in dead]
    rc_texts = []
    for r in [r for r in files if r.startswith("RP/render_controllers/") and r.endswith(".json")]:
        rd = jl(files[r])
        rcs = rd.get("render_controllers") or {}
        if any(k in rcs for k in dead):
            for k in dead:
                rcs.pop(k, None)
            files[r] = jd(rd)
        rc_texts.append(text_of(files, r))
    used = "\n".join(rc_texts)
    dropped = {}
    for kind, pre_ in (("geometry", "Geometry."), ("textures", "Texture.")):
        drop = [k for k in d.get(kind, {}) if k.startswith("mb_") and not re.search(re.escape(pre_ + k) + r"(?!\w)", used)]
        for k in drop:
            d[kind].pop(k)
        dropped[kind] = drop
    files[ep] = jd(ent)
    say(f"  ตัวแปรถือ: เหลือ {sorted(k for k, v in hold.items() if v) or '-'} / render controller ตัด {len(dead)} "
        f"/ entity geometry ตัด {len(dropped['geometry'])} textures ตัด {len(dropped['textures'])}")


def build_anim(keys, src_files, protected, name, desc):
    items, scripts, ents, _vars = pick(keys)
    files = dict(src_files)
    drop_other_items(files, items)
    drop_other_attachables(files, items)
    drop_other_entities(files, ents)
    drop_other_scripts(files, scripts, items)
    drop_ui(files, keys)
    anim_entity(files, items)
    prune_refs(files, protected)
    manifests(files, name, desc)
    return files


# ═════════════════════════════ ไม่มีอนิเมชั่น ═════════════════════════════

def prune_clips(files, protected_clips):
    """คลิปที่ไม่มีใครอ้าง (attachable / สคริปต์ / entity) — ต้นทางเองก็ไม่มีใครอ้าง (ชื่อประกอบในสคริปต์) = คงไว้"""
    corpus = "\n".join(text_of(files, r) for r in files if r.endswith(TEXT_EXT) and not r.startswith(("RP/animations/", "RP/models/")))
    n = 0
    for r in [r for r in files if r.startswith("RP/animations/") and r.endswith(".json")]:
        d = jl(files[r])
        anims = d.get("animations") or {}
        keep = {k: v for k, v in anims.items() if f'"{k}"' in corpus or k in protected_clips}
        if len(keep) == len(anims):
            continue
        n += len(anims) - len(keep)
        if keep:
            d["animations"] = keep
            files[r] = jd(d)
        else:
            files.pop(r)
    say(f"  คลิป: ตัด {n}")


def clip_refs(files):
    corpus = "\n".join(text_of(files, r) for r in files if r.endswith(TEXT_EXT) and not r.startswith(("RP/animations/", "RP/models/")))
    out = set()
    for r in files:
        if r.startswith("RP/animations/") and r.endswith(".json"):
            out |= {k for k in (jl(files[r]).get("animations") or {}) if f'"{k}"' not in corpus}
    return out


def build_noanim(keys, src_files, protected, protected_clips, name, desc, script_desc):
    items, scripts, ents, variants = pick(keys)
    files = dict(src_files)
    drop_other_items(files, items)
    drop_other_attachables(files, items)
    drop_other_entities(files, ents)
    drop_other_scripts(files, scripts, items)
    if "scythe" not in keys:
        files.pop("RP/animations/na_scythe_attack.animation.json", None)   # ท่าตีเคียว (scythe_combo.js ประกอบชื่อเอง)
    # ปุ่มสกิล: เหลือชิ้นนี้
    ip = "BP/scripts/input.js"
    t = text_of(files, ip)
    m = re.search(r"^const WEAPON = (\{.*\});$", t, re.M)
    if not m:
        raise SystemExit("✘ input.js: หาตาราง WEAPON ไม่เจอ")
    table = {k: v for k, v in json.loads(m.group(1)).items() if k in items}
    files[ip] = (t[:m.start(1)] + json.dumps(table, ensure_ascii=False) + t[m.end(1):]).encode("utf-8")
    sp = "BP/scripts/skill_sounds.js"
    t = text_of(files, sp)
    m = re.search(r"^const SKILL_SOUNDS = (\{.*\});$", t, re.M)
    if not m:
        raise SystemExit("✘ skill_sounds.js: หาตาราง SKILL_SOUNDS ไม่เจอ")
    snd = {k: v for k, v in json.loads(m.group(1)).items() if int(k) in variants}
    files[sp] = (t[:m.start(1)] + json.dumps(snd, ensure_ascii=False) + t[m.end(1):]).encode("utf-8")
    say(f"  input.js: ปุ่มของ {list(table) or '- (ไม่มีสกิล)'} / skill_sounds: ท่า {sorted(snd, key=int) or '-'}")
    drop_ui(files, keys)
    prune_clips(files, protected_clips)
    prune_refs(files, protected)
    m = jl(files["BP/manifest.json"])
    for mod in m.get("modules", []):
        if mod.get("type") == "script":
            mod["description"] = script_desc
    files["BP/manifest.json"] = jd(m)
    manifests(files, name, desc)
    return files


# ═════════════════════════════ เขียน / ตรวจ / ล็อก ═════════════════════════════

def recycle(p):
    """ลงถังขยะ (กติกาผู้ใช้: ลบ = ถังขยะ)"""
    ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
          f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory('{p}', 'OnlyErrorDialogs', 'SendToRecycleBin')")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    if Path(p).exists():
        raise SystemExit(f"✘ ย้าย {p} ลงถังขยะไม่ได้")


def write_tree(files, root):
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def check(files, root, want, anim):
    import validate_pack
    probs = []
    all_items = {w[0] for w in WEAPONS.values()}
    items = [i for i in (jl(files[r])["minecraft:item"]["description"]["identifier"] for r in files if r.startswith("BP/items/"))
             if i in all_items]                        # ไอเทมอาวุธ (ของตู้เสื้อผ้าไม่นับ)
    if sorted(items) != sorted(want):
        probs.append(f"ไอเทมในแพ็ก {sorted(items)} (ต้อง {sorted(want)})")
    atts = [jl(files[r])["minecraft:attachable"]["description"]["identifier"] for r in files if r.startswith("RP/attachables/")]
    for item in sorted(set(want) - set(atts)):
        probs.append(f"ไม่มี attachable ของ {item}")
    if not anim and any(r.endswith(("player.json", "player.entity.json")) for r in files):
        probs.append("แบบไม่มีอนิเมชั่นห้ามมี player.json / player.entity.json (ชนกับ Clothes)")
    for p in probs:
        say(f"  ✘ {p}")
    rc = validate_pack.main([str(root), "--quiet"])
    if probs or rc:
        raise SystemExit(f"✘ ตรวจไม่ผ่าน: {root}")


def lock_and_write(files, out_dir, pack_name, lock):
    sys.path.insert(0, str(LOCK_TOOLS))
    import addon_lock
    zf = dict(files)
    if lock and addon_lock.lock_enabled():
        zf = addon_lock.lock_files(zf, log=lambda m: say("  " + m.strip()))
    write_tree(zf, out_dir)
    addon_lock.write_mcaddon(zf, out_dir / f"{pack_name}.mcaddon")
    size = (out_dir / f"{pack_name}.mcaddon").stat().st_size / 1e6
    where = out_dir.relative_to(OUT) if out_dir.is_relative_to(OUT) else out_dir.name
    say(f"  -> {where} ({len(zf)} ไฟล์ / {pack_name}.mcaddon {size:.1f} MB{' ล็อกแล้ว' if lock else ''})")


def main(argv):
    lock = "--no-lock" not in argv
    keys = [a for a in argv if not a.startswith("--")] or list(WEAPONS)
    if "--all" in argv:                                # (เดิม) --all = ชุดอาวุธทั้งหมด
        argv = argv + ["--set", "all"]
    sets = [argv[i + 1] for i, a in enumerate(argv) if a == "--set" and i + 1 < len(argv)] or (list(SETS) if len(keys) == len(WEAPONS) else [])
    keys = [k for k in keys if k not in sets]
    bad = [k for k in keys if k not in WEAPONS]
    if bad:
        raise SystemExit(f"✘ ไม่รู้จัก {bad} — มี {list(WEAPONS)}")
    src_a, src_n = read_pack(SRC_A), read_pack(SRC_N)
    prot_a, prot_n, prot_clips = unreferenced(src_a), unreferenced(src_n), clip_refs(src_n)
    say(f"ต้นทาง: มีอนิเมชั่น {len(src_a)} ไฟล์ (ไม่มีใครอ้างตั้งแต่ต้น {len(prot_a)} = ไม่แตะ) / "
        f"ไม่มีอนิเมชั่น {len(src_n)} ไฟล์ (ไม่มีใครอ้าง {len(prot_n)})")
    for d in (STAGE, OUT):
        if d.exists() and (d is STAGE or len(keys) == len(WEAPONS)):
            recycle(d)
    for i, key in enumerate(WEAPONS, 1):
        if key not in keys:
            continue
        item, folder, name = WEAPONS[key][:3]
        wdir = OUT / f"{i:02d} {folder}"
        for anim in (True, False):
            say(f"== {folder} — {'มีอนิเมชั่น' if anim else 'ไม่มีอนิเมชั่น'}")
            if anim:
                files = build_anim([key], src_a, prot_a, f"Epic Fight - {name}",
                                   f"Epic Fight + {name} อย่างเดียว (มีอนิเมชั่น) — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น")
            else:
                files = build_noanim([key], src_n, prot_n, prot_clips, f"Epic Fight - {name} No Animation",
                                     f"{name} อย่างเดียว ไม่มีอนิเมชั่น (สกิลจากสคริปต์ล้วน) — ใช้คู่ตู้เสื้อผ้า Clothes ได้",
                                     f"สกิลของ {name} (ไม่มีอนิเมชั่น)")
            stage = STAGE / key / ("anim" if anim else "noanim")
            if stage.exists():
                recycle(stage)
            write_tree(files, stage)
            check(files, stage, [item], anim)
            out_dir = wdir / ("มีอนิเมชั่น" if anim else "ไม่มีอนิเมชั่น")
            if out_dir.exists():
                recycle(out_dir)
            lock_and_write(files, out_dir, f"Epic Fight - {name}" + ("" if anim else " No Animation"), lock)
    src_w = prot_w = None
    for sname in sets:
        folder, name, desc, choose = SETS[sname]
        skeys = choose(list(WEAPONS))
        root = WORK / folder
        if root.exists():
            recycle(root)
        for anim in (True, False):
            say(f"== {folder} — {'มีอนิเมชั่น' if anim else 'ไม่มีอนิเมชั่น'} ({len(skeys)} ชิ้น)")
            if anim:
                files = build_anim(skeys, src_a, prot_a, name, f"{desc} (มีอนิเมชั่น) — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น")
            else:
                files = build_noanim(skeys, src_n, prot_n, prot_clips, f"{name} No Animation",
                                     f"{desc} ไม่มีอนิเมชั่น (สกิลจากสคริปต์ล้วน) — ใช้คู่ตู้เสื้อผ้า Clothes ได้", f"สกิล {desc} (ไม่มีอนิเมชั่น)")
            stage = STAGE / f"_{sname}" / ("anim" if anim else "noanim")
            if stage.exists():
                recycle(stage)
            write_tree(files, stage)
            check(files, stage, sorted(pick(skeys)[0]), anim)
            lock_and_write(files, root / ("มีอนิเมชั่น" if anim else "ไม่มีอนิเมชั่น"), name + ("" if anim else " No Animation"), lock)
        # (21 ต.ค. 21:10) ผู้ใช้: "ทำแบบไม่มีธนูกับอาวุธทั้งหมดลงตู้เสื้อผ้าด้วย แต่แยกกันกับอาวุธทั้งหมดนะ"
        #   ตู้เสื้อผ้า EpicFight-Wardrobe (V2 — อ่านอย่างเดียว) ตัดแบบเดียวกับแบบมีอนิเมชั่น -> <ชุด>\ตู้เสื้อผ้า\ (แพ็กแยกของชุดนั้น ไม่รวมกับชุดอื่น)
        say(f"== {folder} — ตู้เสื้อผ้า ({len(skeys)} ชิ้น)")
        if src_w is None:
            src_w = read_wardrobe()
            prot_w = unreferenced(src_w)
        files = build_anim(skeys, src_w, prot_w, f"{name} Wardrobe",
                           f"{desc} + ตู้เสื้อผ้า (มีอนิเมชั่น) — ห้ามเปิดคู่กับ Epic Fight / ตู้เสื้อผ้าตัวอื่น")
        stage = STAGE / f"_{sname}" / "wardrobe"
        if stage.exists():
            recycle(stage)
        write_tree(files, stage)
        check(files, stage, sorted(pick(skeys)[0]), True)
        lock_and_write(files, root / "ตู้เสื้อผ้า", f"{name} Wardrobe", lock)
        (root / "อ่านก่อน.txt").write_text(
            f"{folder} — {desc} (สร้างด้วย tools/build_weapon_packs.py 21 ต.ค. 2026)\n"
            "  มีอนิเมชั่น\\    = Epic Fight + อาวุธชุดนี้ (ไม่ถืออาวุธ = ท่า Epic Fight มือเปล่า) — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น\n"
            "  ไม่มีอนิเมชั่น\\  = อาวุธชุดนี้ + สกิลจากสคริปต์ล้วน (ตัวผู้เล่นของเกม) — ใช้คู่ตู้เสื้อผ้า Clothes ได้\n"
            "  ตู้เสื้อผ้า\\      = ตู้เสื้อผ้า EpicFight-Wardrobe + อาวุธชุดนี้ (มีอนิเมชั่น) — สร้างจากตู้ล่าสุดทุกครั้งที่รัน (ชุดที่ทำในโปรแกรมตู้ตามมาด้วย)\n"
            "  BP + RP + .mcaddon ล็อกโค้ดแล้ว (สุ่ม UUID + ล็อก JS/JSON แบบ Test Addon Project)\n"
            f"  อาวุธ: {', '.join(WEAPONS[k][1] for k in skeys)}\n", encoding="utf-8")
    if not keys:                                       # (--set อย่างเดียว) ไม่ได้ทำแพ็กแยก -> ไม่เขียนทับคำอธิบายของ OUT
        say("เสร็จ")
        return
    (OUT / "อ่านก่อน.txt").write_text(
        "Epic Fight - แยกอาวุธ — อาวุธละ 2 แบบ (สร้างด้วย tools/build_weapon_packs.py 21 ต.ค. 2026)\n"
        "  มีอนิเมชั่น\\    = Epic Fight + อาวุธชิ้นนั้นอย่างเดียว (ไม่ถืออาวุธ = ท่า Epic Fight มือเปล่า) — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น\n"
        "  ไม่มีอนิเมชั่น\\  = อาวุธชิ้นนั้น + สกิลจากสคริปต์ล้วน (ตัวผู้เล่นของเกม) — ใช้คู่ตู้เสื้อผ้า Clothes ได้\n"
        "  แต่ละโฟลเดอร์: BP + RP + .mcaddon ล็อกโค้ดแล้ว (สุ่ม UUID + ล็อก JS/JSON แบบ Test Addon Project)\n"
        "  ไอเทมชื่อเดียวกับแพ็กหลัก -> เปิดทีละแพ็ก (ห้ามเปิดคู่กับแพ็กหลัก/ตัวแยกอื่นของ Epic Fight)\n\n"
        + "\n".join(log) + "\n", encoding="utf-8")
    say(f"เสร็จ -> {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
