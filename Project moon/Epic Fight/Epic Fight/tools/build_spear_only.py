# -*- coding: utf-8 -*-
r"""
build_spear_only.py — แพ็กแยก "หอกม่วง Dark Spear อย่างเดียว" 2 แบบ  (12 ต.ค. 2026)
  ผู้ใช้: "แยกเอาแอดออนหอกม่วงออกมาเดียว ๆ ทั้งมีอนิเมชั่น กับไม่มีอนิเมชั่น ให้หน่อย เป็นอีกโฟลเดอร์นึงนะ ไม่รวมกับอันนั้น"
  แบบเดียวกับแพ็กเคียวอย่างเดียว (tools/build_scythe_only.py 11 ต.ค.): ไม่ถือหอก = ระบบ Epic Fight มือเปล่าคงไว้ / ของอื่นตัดหมด
  ต่างจากเคียว: หอกมีสกิล 3 ตัว + ไม้ 3 แทงพุ่ง (combo.js) -> สคริปต์ของหอกคงไว้ (core / util / lore / combo / skill_spear)

  OUT = WORK/"EpicFight - Dark Spear (หอกม่วง)" (มีอยู่แล้ว = ไม่ทับ)
    มีอนิเมชั่น\    <- แพ็กหลัก EpicFight - YKatana - Scythe (อ่านอย่างเดียว)
    ไม่มีอนิเมชั่น\  <- Epic Fight 4\Epic Fight - No Animation (อ่านอย่างเดียว)
  แต่ละแบบ: BP + RP + .mcaddon (สุ่ม UUID + ล็อกโค้ดแบบ pack_mcaddon) / manifest ชื่อใหม่ UUID ใหม่ (ไม่ชนตัวหลัก) / เวอร์ชันเท่าต้นทาง
  ทุกการตัดตามการอ้างอิงจริง แล้วตรวจซ้ำ (ฟังก์ชันกลางยืมจาก build_scythe_only)
  python tools/build_spear_only.py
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
import bbjson  # noqa: E402
import build_scythe_only as bso  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
SRC_A = WORK / "EpicFight - YKatana - Scythe"
SRC_N = WORK.parent / "Epic Fight 4" / "Epic Fight - No Animation"
ROOT = WORK / "EpicFight - Dark Spear (หอกม่วง)"
OUT_A = ROOT / "มีอนิเมชั่น"
OUT_N = ROOT / "ไม่มีอนิเมชั่น"
KEEP_ITEM = "mb:dark_spear"
KEEP_ITEM_FILE = "dark_spear.json"
SPEAR_VARIANTS = ("10", "11", "12")          # เลขท่าสกิลหอก (skill_spear.js variant)
OTHER_WORDS = ("onimaru", "yume_katana", "yume_shirokane", "guitasyckle", "gothic_sword", "aegis_shield", "mb:lance",
               "reigirisu", "demon_spell", "mb:axe", "mb:dagger")

log = []


def say(m):
    log.append(m)
    print(m)


load, dump, rm = bso.load, bso.dump, bso.rm


def prune_js_map(text, start_marker, keep_key):
    """ตาราง JS แบบ new Map([ ["mb:xxx", { ... }], ... ]) -> เหลือแต่ keep_key (ตัดเป็นก้อนตามบรรทัด '    ["mb:' ถึง '    }],')"""
    lines = text.split("\n")
    out, i, removed = [], 0, []
    while i < len(lines):
        m = re.match(r'^(\s*)\["(mb:[a-z_]+)", \{', lines[i])
        if m and start_marker in text:
            ind, key = m.group(1), m.group(2)
            j = i
            while j < len(lines) and not lines[j].startswith(ind + "}],"):
                j += 1
            if key != keep_key:
                removed.append(key)
                i = j + 1
                continue
            out.extend(lines[i:j + 1])
            i = j + 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), removed


def pack(out_dir, name):
    sys.path.insert(0, str(Path(r"E:\Auto Clothes\Auto Clothes - V2") / "tools"))
    import addon_lock
    files = {}
    for top in ("BP", "RP"):
        for p in sorted((out_dir / top).rglob("*")):
            if p.is_file():
                files[p.relative_to(out_dir).as_posix()] = p.read_bytes()
    if addon_lock.lock_enabled():
        files = addon_lock.lock_files(files)
    dst = out_dir / f"{name}.mcaddon"
    addon_lock.write_mcaddon(files, dst)
    vers = [".".join(map(str, json.loads((out_dir / k / "manifest.json").read_text(encoding="utf-8-sig"))["header"]["version"]))
            for k in ("BP", "RP")]
    say(f".mcaddon: {dst.name} ({len(files)} ไฟล์ / BP {vers[0]} RP {vers[1]})")


def manifests(out_dir, name, desc):
    for top in ("BP", "RP"):
        p = out_dir / top / "manifest.json"
        m = load(p)
        m["header"]["name"] = f"{name} [{top}]"
        m["header"]["description"] = desc
        m["header"]["uuid"] = str(uuid.uuid4())
        for mod in m.get("modules", []):
            mod["uuid"] = str(uuid.uuid4())
        dump(p, m)
    say(f"manifest: \"{name} [BP/RP]\" / UUID ใหม่ทั้งหมด (ไม่ชนตัวหลัก) / เวอร์ชันเท่าต้นทาง")


# ═════════════════════════════ แบบมีอนิเมชั่น ═════════════════════════════

REMOVED_ALIAS_A = re.compile(r"^mb\.(skill_(?!spear_).*|shield_block.*|fx_(?!spear_|skill_(1[0-2])$).*|.*_(sc|yk|rg|gs|sh|ln|gt|a|d))$")
NAME_A = "Epic Fight - Dark Spear (หอกม่วง)"
DESC_A = "Epic Fight + หอกม่วง Dark Spear อย่างเดียว (มีอนิเมชั่น) — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น"


def a_bp():
    bp = OUT_A / "BP"
    gone = [f.name for f in (bp / "items").glob("*.json") if f.name != KEEP_ITEM_FILE]
    for f in gone:
        rm(bp / "items" / f)
    say(f"BP ไอเทม: เหลือ {KEEP_ITEM_FILE} / ตัด {len(gone)}: {', '.join(sorted(gone))}")
    sc = bp / "scripts"
    keep = {"main.js", "core.js", "util.js", "lore.js", "combo.js", "skill_spear.js"}
    gone = sorted(f.name for f in sc.glob("*.js") if f.name not in keep)
    for f in gone:
        rm(sc / f)
    (sc / "main.js").write_text(
        "// Epic Fight - Dark Spear (หอกม่วง) — สคริปต์ของหอกอย่างเดียว (tools/build_spear_only.py จากแพ็กหลัก)\n"
        "//   core.js = เครื่องยนต์สกิล (ปุ่มจาก BP/animation_controllers/mb_input.ac.json -> tag mbc_spear1..3)\n"
        "//   lore.js = คำอธิบาย + คูลดาวน์บนแถบล่าง / util.js = ของใช้ร่วม / combo.js = ไม้ 3 แทงพุ่ง\n"
        'import "./core";\nimport "./lore";\nimport "./skill_spear";    // Dark Spear: สกิล 3 ตัว + บัพตอนถือ\n'
        'import "./combo";          // ไม้ 3 แทงพุ่ง (ดาเมจกล่องหน้าตัว + เส้นพุ่ง)\n', encoding="utf-8")
    t, rem = prune_js_map((sc / "lore.js").read_text(encoding="utf-8"), "const WEAPONS = new Map", KEEP_ITEM)
    (sc / "lore.js").write_text(t, encoding="utf-8")
    import apply_attack_timing as aat
    ct = (sc / "combo.js").read_text(encoding="utf-8")
    rem_c = []
    for key in ("mb:axe", "mb:guitasyckle"):
        span = aat._block_span(ct, key)
        a, b = span
        # ตัดคอมเมนต์บรรทัดก่อนหน้า (หัวข้อของก้อนนั้น) + ก้อน + จุลภาคท้าย
        start = ct.rfind("\n", 0, a) + 1
        while True:
            prev = ct.rfind("\n", 0, start - 1) + 1
            if ct[prev:start].strip().startswith("//"):
                start = prev
            else:
                break
        end = b                                   # _block_span: b = หลังวงเล็บปิดของก้อน
        if ct[end:end + 1] == ",":
            end += 1
        if ct[end:end + 1] == "\n":
            end += 1
        ct = ct[:start] + ct[end:]
        rem_c.append(key)
    (sc / "combo.js").write_text(ct, encoding="utf-8")
    say(f"BP scripts: เหลือ {sorted(keep)} / ตัด {gone} / lore.js ตัด {rem} / combo.js ตัดก้อน {rem_c}")
    # ปุ่มสกิล: เหลือแต่หอก (spr_1..3) / mb_swing คงไว้ (combo.js นับไม้ 3)
    acp = bp / "animation_controllers" / "mb_input.ac.json"
    ac = load(acp)
    st = ac["animation_controllers"]["controller.animation.mb_input"]["states"]
    st["default"]["transitions"] = [t for t in st["default"]["transitions"] if f"'{KEEP_ITEM}'" in next(iter(t.values()))]
    keep_st = {"default"} | {next(iter(t)) for t in st["default"]["transitions"]}
    for k in [k for k in st if k not in keep_st]:
        st.pop(k)
    dump(acp, ac)
    say(f"mb_input: เหลือ state {sorted(keep_st)} / mb_swing คงไว้")


def a_entity_rc():
    rp = OUT_A / "RP"
    ep = rp / "entity" / "player.entity.json"
    ent = load(ep)
    d = ent["minecraft:client_entity"]["description"]
    out = []
    for line in d["scripts"]["pre_animation"]:
        m = re.match(r"^v\.(mb_hold_\w+) = q\.is_item_name_any\('slot\.weapon\.mainhand', 0, (.*)\);$", line)
        if m:
            items = re.findall(r"'([^']+)'", m.group(2))
            keep = [i for i in items if i == KEEP_ITEM]
            line = (f"v.{m.group(1)} = q.is_item_name_any('slot.weapon.mainhand', 0, {', '.join(repr(i) for i in keep)});"
                    if keep else f"v.{m.group(1)} = 0.0;")
        out.append(line)
    d["scripts"]["pre_animation"] = out
    rcp = rp / "render_controllers" / "mb_player.rc.json"
    rcd = load(rcp)
    rcs = rcd["render_controllers"]
    dead_rc = [k for k in rcs if re.match(r"controller\.render\.mb_(player_(sword|axe|dagger|scythe|ykatana|reigirisu|guitar|gothic|shield|lance)|axe_loc)$", k)]
    for k in dead_rc:
        rcs.pop(k)
    dump(rcp, rcd)          # ตัวคน: กิ่ง "ถือหอก -> โครงตัวสำหรับหอก" คงไว้
    d["render_controllers"] = [r for r in d["render_controllers"] if next(iter(r)) not in dead_rc]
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
    say(f"render controller: ตัด {len(dead_rc)} ตัว ({', '.join(k.split('.')[-1] for k in dead_rc)})")
    return ent, ep


def a_controllers(ent):
    """แบบ bso.prune_controllers แต่คู่ของหอก = _sp (ช่องตระกูลดาบ -> คลิปหอก)"""
    rp = OUT_A / "RP"
    aliases = ent["minecraft:client_entity"]["description"]["animations"]
    merged, removed_entries, removed_states, missing = 0, 0, [], []
    for acp in sorted((rp / "animation_controllers").glob("*.json")):
        data = load(acp)
        for cn, c in data["animation_controllers"].items():
            states = c["states"]
            for sn, st in states.items():
                anims = st.get("animations")
                if anims is None:
                    continue
                keep = []
                for a in anims:
                    name = a if isinstance(a, str) else next(iter(a))
                    if REMOVED_ALIAS_A.match(name):
                        removed_entries += 1
                        continue
                    keep.append(a)
                names = {(a if isinstance(a, str) else next(iter(a))) for a in keep}
                out = []
                for a in keep:
                    if isinstance(a, dict):
                        name, w = next(iter(a.items()))
                        mm = re.match(r"^(\(v\.mb_w_1 \+ v\.mb_w_2\)|\(v\.mb_w_1\)|\(v\.mb_w_2\)) \* \(1\.0 - v\.mb_hold_\w+( - v\.mb_hold_\w+)*\)$", w)
                        if mm:
                            twin = name + "_sp"
                            if twin in aliases and twin in names:
                                aliases[name] = aliases[twin]
                                out.append({name: mm.group(1)})
                                merged += 1
                                continue
                            missing.append(f"{sn}:{name}")
                            out.append({name: mm.group(1) + " * (1.0 - v.mb_hold_spear)"})
                            continue
                        if name.endswith("_sp") and name[:-3] in names:
                            removed_entries += 1
                            continue
                    out.append(a)
                had = bool(anims)
                st["animations"] = out
                if had and not out:
                    removed_states.append((acp.name, cn, sn))
            dead = {sn for f, cc, sn in removed_states if f == acp.name and cc == cn}
            for sn in dead:
                states.pop(sn, None)
            for sn, st in states.items():
                if "transitions" in st:
                    st["transitions"] = [t for t in st["transitions"] if next(iter(t)) not in dead]
            if c.get("initial_state") in dead:
                raise SystemExit(f"✘ {cn}: initial_state ถูกตัด")
        dump(acp, data)
    say(f"ตัวคุมท่า: ตัดช่องของอาวุธอื่น {removed_entries} ช่อง / ช่องตระกูลดาบ -> หอก {merged} ช่อง / "
        f"state ที่เหลือแต่ของอาวุธอื่น (ตัด): {', '.join(f'{c.split(chr(46))[-1]}.{s}' for _f, c, s in removed_states) or '-'}")
    if missing:
        say(f"  ⚠ ช่องตระกูลดาบที่ไม่มีคู่หอก (คงคลิปเดิม x (1 - ถือหอก)): {missing}")


def a_particle_effects(ent):
    """particle ใน entity: เหลือแต่ที่คลิปที่เหลือเรียก"""
    d = ent["minecraft:client_entity"]["description"]
    used = set()
    for f in (OUT_A / "RP" / "animations").glob("*.json"):
        for c in (load(f).get("animations") or {}).values():
            for k in (c.get("particle_effects") or {}).values():
                for e in (k if isinstance(k, list) else [k]):
                    used.add(e.get("effect") if isinstance(e, dict) else e)
    before = list(d.get("particle_effects") or {})
    d["particle_effects"] = {k: v for k, v in (d.get("particle_effects") or {}).items() if k in used}
    say(f"entity particle_effects: {len(before)} -> {len(d['particle_effects'])} ({sorted(d['particle_effects'])})")


def build_anim():
    OUT_A.mkdir(parents=True)
    for top in ("BP", "RP"):
        shutil.copytree(SRC_A / top, OUT_A / top)
    say(f"== มีอนิเมชั่น: คัดลอก BP + RP จาก {SRC_A.name} (แพ็กหลักไม่แตะ)")
    bso.OUT, bso.KEEP_ITEM, bso.KEEP_ITEM_FILE = OUT_A, KEEP_ITEM, KEEP_ITEM_FILE
    bso.REMOVED_ALIAS = REMOVED_ALIAS_A
    bso.log = log
    bso.say = say
    a_bp()
    ent, ep = a_entity_rc()
    a_controllers(ent)
    bso.prune_aliases(ent)
    dump(ep, ent)
    bso.do_attachables()
    log[-1] = log[-1].replace("เหลือ mb_yume_shirokane", "เหลือ mb_dark_spear")      # ข้อความของ build_scythe_only
    bso.prune_clips(ent)
    a_particle_effects(ent)
    bso.prune_assets(ent, ep)
    manifests(OUT_A, NAME_A, DESC_A)
    verify(OUT_A, anim=True)
    pack(OUT_A, NAME_A)


# ═════════════════════════════ แบบไม่มีอนิเมชั่น ═════════════════════════════

NAME_N = "Epic Fight - Dark Spear (หอกม่วง) No Animation"
DESC_N = "หอกม่วง Dark Spear อย่างเดียว ไม่มีอนิเมชั่น (สกิลจากสคริปต์ล้วน) — ใช้คู่ตู้เสื้อผ้า Clothes ได้"


def n_bp():
    bp = OUT_N / "BP"
    gone = [f.name for f in (bp / "items").glob("*.json") if f.name != KEEP_ITEM_FILE]
    for f in gone:
        rm(bp / "items" / f)
    say(f"BP ไอเทม: เหลือ {KEEP_ITEM_FILE} / ตัด {len(gone)}: {', '.join(sorted(gone))}")
    sc = bp / "scripts"
    keep = {"main.js", "core.js", "util.js", "lore.js", "input.js", "skill_sounds.js", "skill_spear.js"}
    gone = sorted(f.name for f in sc.glob("*.js") if f.name not in keep)
    for f in gone:
        rm(sc / f)
    (sc / "main.js").write_text(
        "/**\n * Epic Fight - Dark Spear (หอกม่วง) No Animation — หอกอย่างเดียว (tools/build_spear_only.py จาก Epic Fight - No Animation)\n"
        " *   input.js ปุ่มสกิลจากสคริปต์ล้วน / core.js เครื่องยนต์สกิล (+ skill_sounds.js) / lore.js คำอธิบาย + คูลดาวน์\n */\n"
        'import "./core";\nimport "./input";\nimport "./lore";\nimport "./skill_spear";\n', encoding="utf-8")
    t, rem = prune_js_map((sc / "lore.js").read_text(encoding="utf-8"), "const WEAPONS = new Map", KEEP_ITEM)
    (sc / "lore.js").write_text(t, encoding="utf-8")
    it = (sc / "input.js").read_text(encoding="utf-8")
    it2, n = re.subn(r"const WEAPON = \{[^}]*\};", 'const WEAPON = {"mb:dark_spear": "spear"};', it)
    if n != 1:
        raise SystemExit("✘ input.js: หาตาราง WEAPON ไม่เจอ")
    (sc / "input.js").write_text(it2, encoding="utf-8")
    ss = (sc / "skill_sounds.js").read_text(encoding="utf-8")
    m = re.search(r"const SKILL_SOUNDS = (\{.*?\});\n", ss, re.S)
    table = json.loads(m.group(1))
    table = {k: v for k, v in table.items() if k in SPEAR_VARIANTS}
    ss = ss[:m.start(1)] + json.dumps(table, ensure_ascii=False) + ss[m.end(1):]
    (sc / "skill_sounds.js").write_text(ss, encoding="utf-8")
    say(f"BP scripts: เหลือ {sorted(keep)} / ตัด {gone} / lore.js ตัด {rem} / input.js เหลือหอก / skill_sounds เหลือท่า {sorted(table)}")
    man = load(bp / "manifest.json")
    for mod in man.get("modules", []):
        if mod.get("type") == "script":
            mod["description"] = "สกิลของหอกม่วง Dark Spear"
    dump(bp / "manifest.json", man)


def n_rp():
    rp = OUT_N / "RP"
    gone = []
    for f in (rp / "attachables").glob("*.json"):
        if load(f)["minecraft:attachable"]["description"]["identifier"] != KEEP_ITEM:
            rm(f)
            gone.append(f.name)
    say(f"attachable: ตัด {sorted(gone)}")
    # คลิป: เหลือแต่ที่ถูกอ้าง (attachable / RC / สคริปต์)
    refs = bso.text_refs(rp) + bso.text_refs(OUT_N / "BP")
    used = set()
    for f, t in refs:
        if f.parent.name != "animations":
            used |= set(re.findall(r'"(animation\.[^"]+)"', t))
    n_gone, files_gone = 0, []
    for f in sorted((rp / "animations").glob("*.json")):
        data = load(f)
        anims = data.get("animations") or {}
        keep = {k: v for k, v in anims.items() if k in used}
        n_gone += len(anims) - len(keep)
        if not keep:
            rm(f)
            files_gone.append(f.name)
        elif len(keep) != len(anims):
            data["animations"] = keep
            dump(f, data)
    say(f"คลิป: ตัด {n_gone} / ลบไฟล์ {files_gone}")
    # โมเดล
    refs = bso.text_refs(rp) + bso.text_refs(OUT_N / "BP")
    gone = []
    for f in sorted((rp / "models").rglob("*.json")):
        ids = [g["description"]["identifier"] for g in load(f).get("minecraft:geometry", [])]
        others = "\n".join(t for ff, t in refs if ff != f)
        if ids and not any(re.search(re.escape(i) + r'(?![\w.])', others) for i in ids):
            rm(f)
            gone.append(f.name)
    say(f"โมเดล: ลบ {gone}")
    # particle
    refs = bso.text_refs(rp) + bso.text_refs(OUT_N / "BP")
    gone = []
    for f in sorted((rp / "particles").glob("*.json")):
        pid = load(f)["particle_effect"]["description"]["identifier"]
        if pid not in "\n".join(t for ff, t in refs if ff != f):
            rm(f)
            gone.append(pid)
    say(f"particle: ลบ {len(gone)} (เหลือ {len(list((rp / 'particles').glob('*.json')))})")
    # ไอคอน
    itp = rp / "textures" / "item_texture.json"
    if itp.exists():
        it = load(itp)
        bp_text = "\n".join(t for _f, t in bso.text_refs(OUT_N / "BP"))
        icons = set(re.findall(r'"minecraft:icon"\s*:\s*(?:\{\s*"texture"\s*:\s*)?"([^"]+)"', bp_text))
        before = set(it["texture_data"])
        it["texture_data"] = {k: v for k, v in it["texture_data"].items() if k in icons}
        dump(itp, it)
        say(f"item_texture.json: ตัด {sorted(before - set(it['texture_data']))}")
    # เสียง
    sdp = rp / "sounds" / "sound_definitions.json"
    if sdp.exists():
        sd = load(sdp)
        refs = bso.text_refs(rp) + bso.text_refs(OUT_N / "BP")
        others = "\n".join(t for f, t in refs if f != sdp)
        defs = sd["sound_definitions"]
        drop = [k for k in defs if k.startswith("mb.") and k not in others]
        for k in drop:
            defs.pop(k)
        dump(sdp, sd)
        sd_text = sdp.read_text(encoding="utf-8")
        gf = []
        for f in sorted((rp / "sounds").rglob("*")):
            if f.is_file() and f.suffix in (".ogg", ".wav", ".fsb"):
                if f.relative_to(rp).with_suffix("").as_posix() not in sd_text:
                    rm(f)
                    gf.append(f.name)
        say(f"เสียง: ตัดนิยาม {len(drop)} / ลบไฟล์ {len(gf)} (เหลือ {sorted(defs)})")
    for lp in (rp / "texts").glob("*.lang"):
        lines = lp.read_text(encoding="utf-8").splitlines()
        keep = [ln for ln in lines if not re.match(r"^item\.mb:", ln) or ln.startswith(f"item.{KEEP_ITEM}")]
        lp.write_text("\n".join(keep) + "\n", encoding="utf-8")
    if (rp / "ui").exists() and all("demon_spell" in p.name or p.name.startswith("_") for p in (rp / "ui").rglob("*.json")):
        rm(rp / "ui")
        say("ui/: ตัด (ของ Demon Spell)")
    refs = bso.text_refs(rp) + bso.text_refs(OUT_N / "BP")
    alltext = "\n".join(t for _f, t in refs)
    gone = []
    for sub in ("attachables", "items", "particle"):
        base = rp / "textures" / sub
        if base.exists():
            for f in sorted(base.rglob("*")):
                if f.is_file() and f.suffix.lower() in (".png", ".tga", ".jpg"):
                    if f.relative_to(rp).with_suffix("").as_posix() not in alltext:
                        rm(f)
                        gone.append(f.name)
    say(f"ลาย: ลบ {len(gone)} ไฟล์")


def build_noanim():
    OUT_N.mkdir(parents=True)
    for top in ("BP", "RP"):
        shutil.copytree(SRC_N / top, OUT_N / top)
    say(f"== ไม่มีอนิเมชั่น: คัดลอก BP + RP จาก {SRC_N.name} (แพ็กต้นทางไม่แตะ)")
    n_bp()
    n_rp()
    manifests(OUT_N, NAME_N, DESC_N)
    verify(OUT_N, anim=False)
    pack(OUT_N, NAME_N)


# ═════════════════════════════ ตรวจ ═════════════════════════════

def verify(out, anim):
    rp = out / "RP"
    bad = 0
    for f in out.rglob("*.json"):
        try:
            load(f)
        except Exception as e:  # noqa: BLE001
            bad += 1
            say(f"  ✘ JSON {f}: {e}")
    geos = set()
    for f in (rp / "models").rglob("*.json"):
        geos |= {g["description"]["identifier"] for g in load(f).get("minecraft:geometry", [])}
    allc = set()
    for f in (rp / "animations").glob("*.json"):
        allc |= set((load(f).get("animations") or {}).keys())
    probs = []
    if anim:
        ent = load(rp / "entity" / "player.entity.json")["minecraft:client_entity"]["description"]
        for k, v in ent["geometry"].items():
            if v not in geos and not v.startswith(("geometry.humanoid", "geometry.cape")):
                probs.append(f"entity geometry {k} -> {v} ไม่มีไฟล์")
        for k, v in ent["animations"].items():
            if v.startswith(bso.OUR_ANIM) and v not in allc:
                probs.append(f"alias {k} -> {v} ไม่มีคลิป")
    for f in (rp / "attachables").glob("*.json"):
        a = load(f)["minecraft:attachable"]["description"]
        for v in (a.get("geometry") or {}).values():
            if v not in geos and not v.startswith(("geometry.humanoid", "geometry.item_sprite")):
                probs.append(f"{f.name}: geometry {v} ไม่มีไฟล์")
        for v in (a.get("animations") or {}).values():
            if v.startswith("animation.") and v not in allc and not v.startswith(("animation.humanoid", "animation.player")):
                probs.append(f"{f.name}: animation {v} ไม่มี")
    # particle / เสียงที่สคริปต์เรียก: ถ้าเป็นของที่ต้นทางมี -> แพ็กใหม่ต้องมีด้วย
    src = SRC_A if anim else SRC_N
    sc = "\n".join(t for f, t in bso.text_refs(out / "BP") if f.suffix == ".js")
    ids = lambda root: {load(f)["particle_effect"]["description"]["identifier"] for f in (root / "RP" / "particles").glob("*.json")}  # noqa: E731
    src_p, out_p = ids(src), ids(out)
    for p in set(re.findall(r'"((?:mb|shadow):[a-z0-9_]+)"', sc)):
        if p in src_p and p not in out_p:
            probs.append(f"สคริปต์เรียก particle {p} แต่ถูกตัด")
    sd = lambda root: set(load(root / "RP" / "sounds" / "sound_definitions.json")["sound_definitions"])  # noqa: E731
    src_s, out_s = sd(src), sd(out)
    for s in set(re.findall(r'"(mb\.[a-z0-9_.]+)"', sc)):
        if s in src_s and s not in out_s:
            probs.append(f"สคริปต์เรียกเสียง {s} แต่ถูกตัด")
    items = [load(f)["minecraft:item"]["description"]["identifier"] for f in (out / "BP" / "items").glob("*.json")]
    text = "\n".join(t for _f, t in bso.text_refs(out))
    leftovers = [w for w in OTHER_WORDS if w in text]
    say(f"ตรวจ: JSON เสีย {bad} / ไอเทม {items} / ปัญหาอ้างอิง {probs or 'ไม่มี'}")
    say(f"  คำของอาวุธอื่นที่ยังเหลือในข้อความ (ตัวแปร/คอมเมนต์/ตารางที่ไม่มีผล): {leftovers or 'ไม่มี'}")
    if bad or probs:
        raise SystemExit("✘ ตรวจไม่ผ่าน")


def main():
    if ROOT.exists():
        raise SystemExit(f"มีโฟลเดอร์ {ROOT} อยู่แล้ว — ไม่ทับ (ย้ายลงถังขยะเองก่อนถ้าจะสร้างใหม่)")
    ROOT.mkdir()
    build_anim()
    build_noanim()
    (ROOT / "อ่านก่อน.txt").write_text(
        "Epic Fight - Dark Spear (หอกม่วง) — แยกหอกม่วงอย่างเดียว 2 แบบ\n"
        f"สร้างด้วย tools/build_spear_only.py (12 ต.ค. 2026)\n"
        "  มีอนิเมชั่น\\    = Epic Fight + หอกม่วง (ไม่ถือหอก = ท่า Epic Fight มือเปล่า) — ห้ามเปิดคู่กับ Epic Fight ตัวอื่น\n"
        "  ไม่มีอนิเมชั่น\\  = หอกม่วง + สกิลจากสคริปต์ล้วน (ไม่มีท่าตัว) — ใช้คู่ตู้เสื้อผ้า Clothes ได้\n"
        "  เปิดแบบเดียว (สองแบบใช้ไอเทม mb:dark_spear ตัวเดียวกัน ห้ามเปิดคู่กัน)\n\n" + "\n".join(log) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
