# -*- coding: utf-8 -*-
"""
build_scythe_only.py — แพ็กแยก "Epic Fight + เคียว Yume Shirokane อย่างเดียว"  (11 ต.ค. 2026)
  ผู้ใช้: "อยากได้เคียวอย่างเดียว เอาอย่างอื่นออกให้หมดยกเว้นเคียว" / "ทำเป็นโฟลเดอร์แยกออกมาอีกอัน ไม่ต้องแก้ในนั้น แค่สร้างมาใหม่"
  ตอบคำถาม: ไม่ถือเคียว = ท่า Epic Fight มือเปล่า (ระบบพื้นฐานคงไว้) / เคียว = ท่าเดิมของผู้ใช้ + สะพายหลังตอนใส่มือซ้าย
            (เคียวไม่มีสกิล — ถอดไปตั้งแต่ 5 ต.ค.)

  อ่านจากแพ็กหลัก (EpicFight - YKatana - Scythe) อย่างเดียว -> เขียนโฟลเดอร์ใหม่ OUT (มีอยู่แล้ว = ไม่ทับ)
  คงไว้: ระบบ Epic Fight มือเปล่า (_n) / ของทั่วไป (_g) / ธนู-ตรีศูล-หน้าไม้-นอน-ขี่ม้า / ถือของ (mb_item_*) / ตู้เสื้อผ้า (wd_*) / เคียว
  ตัด: อาวุธอื่นทั้งหมด (ไอเทม / attachable / โมเดล / ลาย / ไอคอน / ท่า / สกิล / สคริปต์ / เสียง / particle / ข้อความ / ปุ่มสกิล)
  ตัวคุมท่า: ช่อง "ตระกูลดาบ" (_1/_2) เดิม = คาตานะ x (1 - หอก - เคียว - ...) + คู่ _sc x เคียว
      -> เหลือตระกูลดาบชิ้นเดียว = เคียว: alias ช่องดาบชี้คลิปเคียว (ตัวเดียวกับคู่ _sc) น้ำหนักเหลือ v.mb_w_1/v.mb_w_2 แล้วถอดคู่ _sc
         (ช่วงสลับออกจากเคียว ท่าที่จางออก = ท่าเคียว แทนท่าคาตานะเดิม — ผลรวมน้ำหนักทุก state เท่าเดิม)
  ทุกการตัดตามการอ้างอิงจริง แล้วตรวจซ้ำ: alias/คลิป/โมเดล/ลาย/เสียง/particle ที่ยังถูกอ้างต้องมีอยู่ครบ
  python tools/build_scythe_only.py
"""
import json
import re
import shutil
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
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import bbjson  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
SRC = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
OUT = WORK / "EpicFight - Yume Shirokane (เคียว)"
KEEP_ITEM = "mb:yume_shirokane"
KEEP_ITEM_FILE = "yume_shirokane.json"
REMOVED_HOLDS = ["axe", "dagger", "spear", "ykatana", "reigirisu", "guitar", "gothic", "shield", "lance"]
# alias ของอาวุธที่ตัด: คู่ตามอาวุธ / ขวาน _a / มีดคู่ _d / สกิล / ยกโล่ / เอฟเฟกต์ตีอาวุธ (เคียวไม่มีเสียงตี)
REMOVED_ALIAS = re.compile(r"^mb\.(skill_.*|shield_block.*|fx_.*|.*_(sp|yk|rg|gs|sh|ln|gt|a|d))$")
CLIP = "animation.player_Epic_Fight."
WEAPON_GEOS = {"geometry.axe-epicfight", "geometry.dagger-epicfight", "geometry.demon_spell"}
OUR_ANIM = ("animation.player_Epic_Fight.", "animation.mb.", "animation.katana-epicfight.", "animation.axe-epicfight.", "animation.dagger-epicfight.", "animation.model.")
NAME = "Epic Fight - Yume Shirokane"
DESC = "Epic Fight + เคียว Yume Shirokane อย่างเดียว — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น"

log = []


def say(m):
    log.append(m)
    print(m)


def load(p):
    return jsonc.load(str(p))


def dump(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rm(p):
    p = Path(p)
    if p.is_dir():
        shutil.rmtree(p)
    elif p.exists():
        p.unlink()


# ═════════════════════════════ BP ═════════════════════════════

def do_bp():
    bp = OUT / "BP"
    gone = [f.name for f in (bp / "items").glob("*.json") if f.name != KEEP_ITEM_FILE]
    for f in gone:
        rm(bp / "items" / f)
    say(f"BP ไอเทม: เหลือ {KEEP_ITEM_FILE} / ตัด {len(gone)}: {', '.join(sorted(gone))}")
    # สคริปต์ทั้งหมดเป็นของอาวุธอื่น (สกิล / คอมโบขวาน-หอก / lore / กันมือซ้ายของคาตานะ / Demon Spell) -> ไม่มีสคริปต์เลย
    rm(bp / "scripts")
    m = load(bp / "manifest.json")
    m["modules"] = [x for x in m["modules"] if x.get("type") != "script"]
    m["dependencies"] = [d for d in m.get("dependencies", []) if "module_name" not in d]
    if not m["dependencies"]:
        m.pop("dependencies")
    dump(bp / "manifest.json", m)
    # ปุ่มสกิล (mb_input) + สัญญาณคลิกให้ combo.js (mb_swing) -> ไม่ใช้แล้ว
    rm(bp / "animation_controllers")
    pj = load(bp / "entities" / "player.json")
    d = pj["minecraft:entity"]["description"]
    d.pop("animations", None)
    d.pop("scripts", None)
    dump(bp / "entities" / "player.json", pj)
    say("BP: ตัด scripts/ ทั้งโฟลเดอร์ + โมดูลสคริปต์ใน manifest / ตัด mb_input (ปุ่มสกิล) + mb_swing / player.json คง properties (ตู้เสื้อผ้า + mb:skill ที่ RP อ่าน)")


# ═════════════════════════════ RP: entity / render controller ═════════════════════════════

def is_removed_alias(a):
    return bool(REMOVED_ALIAS.match(a))


def do_entity_rc():
    rp = OUT / "RP"
    ep = rp / "entity" / "player.entity.json"
    ent = load(ep)
    d = ent["minecraft:client_entity"]["description"]
    # ตัวแปรถืออาวุธ: รายการไอเทมเหลือแต่เคียว / อาวุธที่ตัด = 0.0
    pre = d["scripts"]["pre_animation"]
    out = []
    for line in pre:
        m = re.match(r"^v\.(mb_hold_\w+) = q\.is_item_name_any\('slot\.weapon\.mainhand', 0, (.*)\);$", line)
        if m:
            items = re.findall(r"'([^']+)'", m.group(2))
            keep = [i for i in items if i == KEEP_ITEM]
            line = (f"v.{m.group(1)} = q.is_item_name_any('slot.weapon.mainhand', 0, {', '.join(repr(i) for i in keep)});"
                    if keep else f"v.{m.group(1)} = 0.0;")
        out.append(line)
    d["scripts"]["pre_animation"] = out
    # render controller ของอาวุธที่ตัด
    rcp = rp / "render_controllers" / "mb_player.rc.json"
    rcd = load(rcp)
    rcs = rcd["render_controllers"]
    dead_rc = [k for k in rcs if re.match(r"controller\.render\.mb_(player_(sword|axe|dagger|spear|ykatana|reigirisu|guitar|gothic|shield|lance)|axe_loc)$", k)]
    for k in dead_rc:
        rcs.pop(k)
    # ตัวคน: ตัดกิ่ง "ถือหอก -> โครงตัวสำหรับหอก" (ไม่มีหอกแล้ว)
    for k, v in rcs.items():
        g = v.get("geometry", "")
        g2 = g.replace("((variable.mb_hold_spear ?? 0.0) ? Geometry.mb_player_body_spear : Geometry.mb_player_body)", "Geometry.mb_player_body")
        if g2 != g:
            v["geometry"] = g2
    dump(rcp, rcd)
    d["render_controllers"] = [r for r in d["render_controllers"] if next(iter(r)) not in dead_rc]
    # geometry / texture ที่ไม่มี RC ไหนใช้แล้ว (เช็กจากทุก RC ที่เหลือ + ของเกม default/cape/vanilla_body)
    used = set()
    for f in (rp / "render_controllers").glob("*.json"):
        t = f.read_text(encoding="utf-8")
        used |= {("geometry", x) for x in re.findall(r"Geometry\.(\w+)", t)}
        used |= {("textures", x) for x in re.findall(r"Texture\.(\w+)", t)}
    for kind in ("geometry", "textures"):
        drop = [k for k in d[kind] if k.startswith("mb_") and (kind, k) not in used]
        for k in drop:
            d[kind].pop(k)
        say(f"entity {kind}: ตัด {drop}")
    d["particle_effects"] = {}
    say(f"render controller: ตัด {len(dead_rc)} ตัว ({', '.join(k.split('.')[-1] for k in dead_rc)}) / ตัวคนไม่สลับโครงตอนถือหอกแล้ว")
    return ent, ep


# ═════════════════════════════ RP: ตัวคุมท่า ═════════════════════════════

def prune_controllers(ent):
    rp = OUT / "RP"
    aliases = ent["minecraft:client_entity"]["description"]["animations"]
    merged, retarget_missing = 0, []
    removed_entries = 0
    removed_states = []
    for acp in sorted((rp / "animation_controllers").glob("*.json")):
        data = load(acp)
        for cn, c in data["animation_controllers"].items():
            states = c["states"]
            # 1) ช่องที่น้ำหนักเป็น 0 ตลอด (ของอาวุธที่ตัด)
            for sn, st in states.items():
                anims = st.get("animations")
                if anims is None:
                    continue
                keep = []
                for a in anims:
                    name = a if isinstance(a, str) else next(iter(a))
                    if is_removed_alias(name):
                        removed_entries += 1
                        continue
                    keep.append(a)
                # 2) ช่องตระกูลดาบ (คาตานะเดิม) + คู่ _sc -> ช่องเดียวชี้คลิปเคียว น้ำหนัก = ส่วนหน้า
                names = {(a if isinstance(a, str) else next(iter(a))) for a in keep}
                out = []
                for a in keep:
                    if isinstance(a, dict):
                        name, w = next(iter(a.items()))
                        mm = re.match(r"^(\(v\.mb_w_1 \+ v\.mb_w_2\)|\(v\.mb_w_1\)|\(v\.mb_w_2\)) \* \(1\.0 - v\.mb_hold_\w+( - v\.mb_hold_\w+)*\)$", w)
                        if mm:
                            twin = name + "_sc"
                            if twin in aliases and twin in names:
                                aliases[name] = aliases[twin]
                                out.append({name: mm.group(1)})
                                merged += 1
                                continue
                            retarget_missing.append(f"{sn}:{name}")
                            out.append({name: mm.group(1) + " * (1.0 - v.mb_hold_scythe)"})
                            continue
                        if name.endswith("_sc") and name[:-3] in names:
                            removed_entries += 1          # รวมเข้าช่องตระกูลดาบแล้ว
                            continue
                    out.append(a)
                had = bool(anims)
                st["animations"] = out
                if had and not out:
                    removed_states.append((acp.name, cn, sn))
            # 3) state ที่เหลือแต่ของอาวุธที่ตัด -> ตัดทั้ง state + transition ที่ไปหา (ยกเว้น state ของระบบ)
            dead = {sn for f, cc, sn in removed_states if f == acp.name and cc == cn}      # รวม state skill (เคียวไม่มีสกิล)
            for sn in dead:
                states.pop(sn, None)
            for sn, st in states.items():
                if "transitions" in st:
                    st["transitions"] = [t for t in st["transitions"] if next(iter(t)) not in dead]
        dump(acp, data)
    say(f"ตัวคุมท่า: ตัดช่องของอาวุธอื่น {removed_entries} ช่อง / ช่องตระกูลดาบ -> เคียว {merged} ช่อง / "
        f"state ที่เหลือแต่ของอาวุธอื่น: {', '.join(f'{c.split(".")[-1]}.{s}' for _f, c, s in removed_states)}")
    if retarget_missing:
        say(f"  ⚠ ช่องตระกูลดาบที่ไม่มีคู่เคียว (คงคลิปเดิม): {retarget_missing}")


def prune_aliases(ent):
    rp = OUT / "RP"
    d = ent["minecraft:client_entity"]["description"]
    used = set(x if isinstance(x, str) else next(iter(x)) for x in d["scripts"].get("animate", []))
    for acp in (rp / "animation_controllers").glob("*.json"):
        for c in load(acp)["animation_controllers"].values():
            for st in c["states"].values():
                for a in st.get("animations") or []:
                    used.add(a if isinstance(a, str) else next(iter(a)))
    before = len(d["animations"])
    # ตัดเฉพาะ alias ของแพ็กเอง (mb.*) — alias ของเกม (root / first_person_* / move.arms ...) ตัวคุมท่าของเกมใช้ ห้ามแตะ
    d["animations"] = {k: v for k, v in d["animations"].items() if k in used or not k.startswith("mb.")}
    missing = sorted(used - set(d["animations"]))
    say(f"alias: {before} -> {len(d['animations'])}")
    if missing:
        raise SystemExit(f"✘ ตัวคุมท่าอ้าง alias ที่ไม่มี: {missing[:10]}")
    # เสียงตีของอาวุธอื่น: เหลือแต่ที่คลิปที่เหลือใช้ (เช็กทีหลังใน prune_sounds)
    return d


# ═════════════════════════════ RP: attachable / ท่า ═════════════════════════════

def do_attachables():
    att = OUT / "RP" / "attachables"
    gone = []
    for f in att.glob("mb_*.json"):
        if f.name.startswith("mb_item_"):
            continue
        ident = load(f)["minecraft:attachable"]["description"]["identifier"]
        if ident != KEEP_ITEM:
            rm(f)
            gone.append(f.name)
    say(f"attachable: ตัด {len(gone)}: {', '.join(sorted(gone))} (เหลือ mb_yume_shirokane + ถือของทั่วไป mb_item_*)")


def text_refs(root, exts=(".json", ".lang", ".js", ".material")):
    out = []
    for f in root.rglob("*"):
        if f.is_file() and f.suffix in exts:
            out.append((f, f.read_text(encoding="utf-8", errors="replace")))
    return out


def prune_clips(ent):
    rp = OUT / "RP"
    d = ent["minecraft:client_entity"]["description"]
    used = set(d["animations"].values())
    for f, t in text_refs(rp):
        if f.parent.name == "animations":
            continue
        used |= set(re.findall(r'"(animation\.[^"]+)"', t))
    kept_files, gone_files, n_gone = [], [], 0
    for f in sorted((rp / "animations").glob("*.json")):
        data = load(f)
        anims = data.get("animations") or {}
        keep = {k: v for k, v in anims.items() if k in used}
        n_gone += len(anims) - len(keep)
        if not keep:
            rm(f)
            gone_files.append(f.name)
        elif len(keep) != len(anims):
            data["animations"] = keep
            bbjson.dump_file(f, data)
            kept_files.append(f"{f.name} ({len(keep)}/{len(anims)})")
    allc = set()
    for f in (rp / "animations").glob("*.json"):
        allc |= set((load(f).get("animations") or {}).keys())
    miss = sorted(v for v in set(d["animations"].values()) - allc if v.startswith(OUR_ANIM))      # ของเกม (animation.player.* / humanoid.*) อยู่ในเกมเอง
    if miss:
        raise SystemExit(f"✘ alias ชี้คลิปที่ไม่มี: {miss[:10]}")
    say(f"คลิป: ตัด {n_gone} คลิป / ลบไฟล์ {len(gone_files)}: {', '.join(gone_files)}")
    say(f"  ไฟล์ที่เหลือบางส่วน: {', '.join(kept_files) or '-'}")
    return allc


# ═════════════════════════════ RP: โมเดล / ลาย / เสียง / particle / ข้อความ ═════════════════════════════

def prune_assets(ent, ep):
    rp = OUT / "RP"
    d = ent["minecraft:client_entity"]["description"]
    # เสียงใน entity: เหลือแต่ที่คลิปที่เหลือเรียก
    snd_used = set()
    for f in (rp / "animations").glob("*.json"):
        for c in (load(f).get("animations") or {}).values():
            for k in (c.get("sound_effects") or {}).values():
                for e in (k if isinstance(k, list) else [k]):
                    snd_used.add(e.get("effect") if isinstance(e, dict) else e)
    d["sound_effects"] = {k: v for k, v in (d.get("sound_effects") or {}).items() if k in snd_used}
    if not d["sound_effects"]:
        d.pop("sound_effects")
    if not d.get("particle_effects"):
        d.pop("particle_effects", None)
    dump(ep, ent)
    refs = text_refs(rp) + text_refs(OUT / "BP")
    alltext = "\n".join(t for _f, t in refs)
    # โมเดล: ไฟล์ที่ไม่มี geometry ไหนถูกอ้าง
    gone = []
    for f in sorted((rp / "models").rglob("*.json")):
        ids = [g["description"]["identifier"] for g in load(f).get("minecraft:geometry", [])]
        others = "\n".join(t for ff, t in refs if ff != f)
        ours = all(i.startswith("geometry.mb_") or i in WEAPON_GEOS for i in ids)      # ของเกมที่ทับไว้ (เกราะ/หัว) ห้ามแตะ
        if ids and ours and not any(re.search(re.escape(i) + r'(?![\w.])', others) for i in ids):
            rm(f)
            gone.append(f.name)
    say(f"โมเดล: ลบ {len(gone)}: {', '.join(gone)}")
    # particle: id ที่ไม่มีใครอ้าง
    refs = text_refs(rp) + text_refs(OUT / "BP")
    gone = []
    for f in sorted((rp / "particles").glob("*.json")):
        pid = load(f)["particle_effect"]["description"]["identifier"]
        others = "\n".join(t for ff, t in refs if ff != f)
        if pid not in others:
            rm(f)
            gone.append(pid)
    say(f"particle: ลบ {len(gone)} ตัว (เหลือ {len(list((rp / 'particles').glob('*.json')))})")
    # item_texture.json: เหลือไอคอนที่ไอเทมยังใช้
    itp = rp / "textures" / "item_texture.json"
    it = load(itp)
    bp_text = "\n".join(t for _f, t in text_refs(OUT / "BP"))
    icons_used = set(re.findall(r'"minecraft:icon"\s*:\s*(?:\{\s*"texture"\s*:\s*)?"([^"]+)"', bp_text))
    att_text = "\n".join(t for _f, t in text_refs(rp / "attachables"))
    before = list(it["texture_data"])
    it["texture_data"] = {k: v for k, v in it["texture_data"].items() if k in icons_used}
    dump(itp, it)
    say(f"item_texture.json: ตัด {sorted(set(before) - set(it['texture_data']))}")
    # เสียง: นิยามที่ไม่มีใครเรียก (ยกเว้นชื่อเสียงของเกมที่ทับไว้ เช่น ปิดเสียงเหวี่ยงลม)
    sdp = rp / "sounds" / "sound_definitions.json"
    sd = load(sdp)
    refs = text_refs(rp) + text_refs(OUT / "BP")
    others = "\n".join(t for f, t in refs if f != sdp)
    defs = sd["sound_definitions"]
    drop = [k for k in defs if k.startswith("mb.") and k not in others]
    for k in drop:
        defs.pop(k)
    dump(sdp, sd)
    sd_text = sdp.read_text(encoding="utf-8")
    gone_files = []
    for f in sorted((rp / "sounds").rglob("*")):
        if f.is_file() and f.suffix in (".ogg", ".wav", ".fsb"):
            rel = f.relative_to(rp).with_suffix("").as_posix()
            if rel not in sd_text:
                rm(f)
                gone_files.append(f.name)
    say(f"เสียง: ตัดนิยาม {len(drop)} / ลบไฟล์ {len(gone_files)} (เหลือ {[k for k in defs]})")
    # ข้อความชื่อไอเทม
    for lp in (rp / "texts").glob("*.lang"):
        lines = lp.read_text(encoding="utf-8").splitlines()
        keep = [ln for ln in lines if not re.match(r"^item\.mb:", ln) or ln.startswith(f"item.{KEEP_ITEM}")]
        lp.write_text("\n".join(keep) + "\n", encoding="utf-8")
        say(f"{lp.name}: เหลือ {keep}")
    # UI ของ Demon Spell
    ui = rp / "ui"
    if (ui / "demon_spell_title_scale.json").exists():
        rm(ui)
        say("ui/: ตัด (มีแต่ขนาดตัวอักษรของ Demon Spell)")
    # ลาย: ใต้ textures/ ที่ไม่มีใครอ้าง (เทียบชื่อไฟล์ไม่มีนามสกุล) — เฉพาะโฟลเดอร์ของอาวุธ/ไอคอน/particle
    refs = text_refs(rp) + text_refs(OUT / "BP")
    alltext = "\n".join(t for _f, t in refs)
    gone = []
    for sub in ("attachables", "items", "particle"):
        base = rp / "textures" / sub
        if not base.exists():
            continue
        for f in sorted(base.rglob("*")):
            if f.is_file() and f.suffix.lower() in (".png", ".tga", ".jpg"):
                rel = f.relative_to(rp).with_suffix("").as_posix()
                if rel not in alltext:
                    rm(f)
                    gone.append(rel)
    say(f"ลาย: ลบ {len(gone)} ไฟล์ ({', '.join(g.split('/', 1)[1] for g in gone[:40])}{' ...' if len(gone) > 40 else ''})")


# ═════════════════════════════ manifest / ตรวจ ═════════════════════════════

def do_manifests():
    for top, tag in (("BP", "BP"), ("RP", "RP")):
        p = OUT / top / "manifest.json"
        m = load(p)
        m["header"]["name"] = f"{NAME} [{tag}]"
        m["header"]["description"] = DESC
        m["header"]["uuid"] = str(uuid.uuid4())
        for mod in m.get("modules", []):
            mod["uuid"] = str(uuid.uuid4())
        dump(p, m)
    say(f"manifest: ชื่อ \"{NAME} [BP/RP]\" / UUID ใหม่ทั้งหมด (แพ็กใหม่ ไม่ชนตัวหลัก) / เวอร์ชันเท่าตัวหลัก")


def verify():
    rp = OUT / "RP"
    bad = 0
    for f in OUT.rglob("*.json"):
        try:
            load(f)
        except Exception as e:  # noqa: BLE001
            bad += 1
            say(f"  ✘ JSON {f}: {e}")
    ent = load(rp / "entity" / "player.entity.json")["minecraft:client_entity"]["description"]
    geos = set()
    for f in (rp / "models").rglob("*.json"):
        geos |= {g["description"]["identifier"] for g in load(f).get("minecraft:geometry", [])}
    probs = []
    for k, v in ent["geometry"].items():
        if v not in geos and not v.startswith(("geometry.humanoid", "geometry.cape")):
            probs.append(f"entity geometry {k} -> {v} ไม่มีไฟล์")
    for f in (rp / "attachables").glob("*.json"):
        a = load(f)["minecraft:attachable"]["description"]
        for v in (a.get("geometry") or {}).values():
            if v not in geos and not v.startswith(("geometry.humanoid", "geometry.item_sprite")):
                probs.append(f"{f.name}: geometry {v} ไม่มีไฟล์")
    for k, v in ent["textures"].items():
        if v.startswith("textures/") and not any((rp / (v + ext)).exists() for ext in (".png", ".tga", ".jpg")):
            if not v.startswith(("textures/entity/steve", "textures/entity/cape_invisible", "textures/misc")):
                probs.append(f"entity texture {k} -> {v} ไม่มีไฟล์")
    allc = set()
    for f in (rp / "animations").glob("*.json"):
        allc |= set((load(f).get("animations") or {}).keys())
    for f in (rp / "attachables").glob("*.json"):
        for v in (load(f)["minecraft:attachable"]["description"].get("animations") or {}).values():
            if v.startswith("animation.") and v not in allc and not v.startswith(("animation.humanoid", "animation.player")):
                probs.append(f"{f.name}: animation {v} ไม่มี")
    items = [load(f)["minecraft:item"]["description"]["identifier"] for f in (OUT / "BP" / "items").glob("*.json")]
    text = "\n".join(t for _f, t in text_refs(OUT))
    leftovers = [w for w in ("onimaru", "dark_spear", "yume_katana", "guitasyckle", "gothic_sword", "aegis_shield", "mb:lance",
                             "reigirisu", "demon_spell", "mb:axe", "mb:dagger") if w in text]
    say(f"ตรวจ: JSON เสีย {bad} / ไอเทม {items} / ปัญหาอ้างอิง {probs or 'ไม่มี'}")
    say(f"  คำของอาวุธอื่นที่ยังเหลือในข้อความ (ชื่อตัวแปร/คอมเมนต์ที่ไม่มีผล): {leftovers or 'ไม่มี'}")
    if bad or probs:
        raise SystemExit("✘ ตรวจไม่ผ่าน")


def main():
    if OUT.exists():
        raise SystemExit(f"มีโฟลเดอร์ {OUT} อยู่แล้ว — ไม่ทับ (ลบ/ย้ายเองก่อนถ้าจะสร้างใหม่)")
    OUT.mkdir()
    for top in ("BP", "RP"):
        shutil.copytree(SRC / top, OUT / top)
    say(f"คัดลอก BP + RP จาก {SRC.name} -> {OUT.name} (แพ็กหลักไม่แตะ)")
    do_bp()
    ent, ep = do_entity_rc()
    prune_controllers(ent)
    prune_aliases(ent)
    dump(ep, ent)
    do_attachables()
    prune_clips(ent)
    prune_assets(ent, ep)
    do_manifests()
    # rig ทำท่าเคียว (path ท่า RP/animations/... = โฟลเดอร์นี้ -> Save All ลงแพ็กใหม่)
    shutil.copy2(SRC / "scythe-model.bbmodel", OUT / "scythe-model.bbmodel")
    say("rig: scythe-model.bbmodel (สำเนา — Save All เขียนลงแพ็กใหม่นี้)")
    verify()
    (OUT / "อ่านก่อน.txt").write_text(
        "Epic Fight - Yume Shirokane (เคียวอย่างเดียว)\n"
        f"สร้างจากแพ็กหลัก {SRC.name} ด้วย tools/build_scythe_only.py (11 ต.ค. 2026)\n\n" + "\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
