# -*- coding: utf-8 -*-
"""
merge_into_wardrobe.py — รวมงาน Dark Spear (แพ็กพัฒนา) เข้าแพ็กตู้เสื้อผ้า EpicFight-Wardrobe  (2 ต.ค. 2026)
=====================================================================================================
  python tools/merge_into_wardrobe.py            ดูว่าจะเปลี่ยนอะไร (ไม่เขียน)
  python tools/merge_into_wardrobe.py --write    รวมจริง (สำรองแพ็กตู้ก่อนทุกครั้ง)

  B = E:/Project moon/Epic Fight/Epicfight - can use        ฐานกลางของทั้งสองแพ็ก (= Epicfight - axe ที่ผู้ใช้แก้ขวานแล้ว)
  W = E:/Auto Clothes/Auto Clothes - V2/EpicFight-Wardrobe  แพ็กตู้ (+ compat แอดออนตัวอย่าง + Ryuzaki Lunaria + ของในตู้)
  D = E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe   แพ็กหอก (ที่ทำงานจริง)

  กติกาต่อไฟล์ (เทียบกับ "ฐาน" = สำเนา D ตอนรวมครั้งก่อนใน W/_spear_merge_base ถ้ามี ไม่งั้น B):
    D ไม่เปลี่ยน -> ไม่แตะ / W ไม่เปลี่ยน -> เอาของ D / W == D -> ไม่แตะ / เปลี่ยนทั้งคู่ -> รวม 3 ทาง (merge3)
  จุดชนที่แก้เองได้:
    - ฝั่งตู้แค่ลบคอมเมนต์ทิ้ง (ไฟล์ถูก json-dump ใหม่) -> เอาโค้ดของหอกแบบไม่มีคอมเมนต์
    - ไฟล์ท่า (RP/animations) -> เอาของหอก (ท่าทำในสาย D)
    - player.entity.json ลิสต์ render controller / BP player.json / item_texture.json -> เอาของตู้ แล้วเติมของหอกตามแบบ (post-fix)
    ที่เหลือ = หยุด ไม่เขียนอะไรเลย บอกจุดชน
  manifest ของ W ไม่เอาของ D — ขึ้น patch version ให้ (+1 ทั้ง BP/RP + dependency ที่ชี้หากัน) เมื่อมีการเปลี่ยน
  ไฟล์ที่มีแต่ใน W (ตู้ / compat / rl) ไม่แตะ
"""
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import merge3

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsonc  # noqa: E402

B = Path(r"E:\Project moon\Epic Fight\Epicfight - can use")
W = Path(r"E:\Auto Clothes\Auto Clothes - V2\EpicFight-Wardrobe")
D = Path(r"E:\Project moon\Epic Fight\Epic Fight - Upgrade\EpicFight - YKatana - Scythe")
SNAP = W.parent / "_spear_merge_base"   # สำเนา D ตอนรวมครั้งล่าสุด (ฐานของการรวมครั้งถัดไป) — อยู่นอกโฟลเดอร์แพ็ก โปรแกรมตู้ไม่เห็น
BACKUP_ROOT = W.parent / "_backup_spear_merge"
SKIP_DIRS = {"__pycache__"}
TEXT_EXT = {".json", ".js", ".lang", ".txt", ".mcfunction", ".material"}


def tree(root):
    out = {}
    for top in ("BP", "RP"):
        base = root / top
        if not base.exists():
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in SKIP_DIRS]
            for f in fn:
                p = Path(dp) / f
                out[p.relative_to(root).as_posix()] = p
    return out


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest() if p else None


def lines(p):
    return p.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines(True) if p else []


def strip_comments(ls):
    return [x for x in ls if not x.lstrip().startswith("//")]


# ---------------------------------------------------------------- จุดชน
def resolve(rel, base, ours, theirs, conflict):
    """คืน list บรรทัดที่ใช้แทนจุดชน หรือ None = แก้เองไม่ได้"""
    _, z1, z2, a1, a2, b1, b2 = conflict
    bs, ws, ds = base[z1:z2], ours[a1:a2], theirs[b1:b2]
    if rel.startswith("RP/animations/"):
        return ds
    if [x.strip() for x in strip_comments(bs)] == [x.strip() for x in ws]:
        return strip_comments(ds)                 # ฝั่งตู้แค่ลบคอมเมนต์
    if rel in ("RP/entity/player.entity.json", "BP/entities/player.json", "RP/textures/item_texture.json"):
        return ws                                  # เอาของตู้ แล้วเติมของหอกใน post_fix
    if not bs and rel.endswith(".js"):
        # (7 ต.ค.) ต่อท้ายทั้งสองฝั่งที่จุดเดียวกัน (import ใน main.js: ตู้ = compat/menu/rl, หอก = demon_spell) -> ของตู้ก่อน + บรรทัดใหม่ของหอก
        ws = list(ws)
        if ws and not ws[-1].endswith("\n"):
            ws[-1] += "\n"
        return ws + [x for x in ds if x not in ws]
    return None


JSON_MERGE = {"RP/sounds/sound_definitions.json"}   # ไฟล์ JSON ล้วน (build_fx เขียนด้วย json.dumps) — รวมทีละคีย์


def merge_json_keys(base_p, w_p, d_p):
    """(4 ต.ค.) รวม 3 ทางทีละคีย์ใน sound_definitions: ตั้งต้นจาก W / คีย์ที่ D เพิ่มหรือแก้ = เอาของ D /
    คีย์ที่ D ลบ (และ W ไม่ได้แก้) = ลบ — ต่อท้ายของสองฝั่งไม่ชนกันเหมือนรวมทีละบรรทัด"""
    def load(p):
        return json.loads(Path(p).read_text(encoding="utf-8-sig")) if p else {}
    b, w, d = load(base_p), load(w_p), load(d_p)
    out = json.loads(json.dumps(w))
    bs, ws, ds = (x.get("sound_definitions", {}) for x in (b, w, d))
    osd = out.setdefault("sound_definitions", {})
    for k, v in ds.items():
        if bs.get(k) != v:
            osd[k] = v
    for k in bs:
        if k not in ds and ws.get(k) == bs[k]:
            osd.pop(k, None)
    return json.dumps(out, ensure_ascii=False, indent=2) + "\n", []


def merge_file(rel, base_p, w_p, d_p):
    if rel in JSON_MERGE and w_p and d_p:
        return merge_json_keys(base_p, w_p, d_p)
    base, ours, theirs = lines(base_p), lines(w_p), lines(d_p)
    m = merge3.Merge3(base, ours, theirs)
    out, bad = [], []
    for reg in m.merge_regions():
        kind = reg[0]
        if kind == "unchanged":
            out += base[reg[1]:reg[2]]
        elif kind in ("a", "same"):
            out += ours[reg[1]:reg[2]]
        elif kind == "b":
            out += theirs[reg[1]:reg[2]]
        else:
            r = resolve(rel, base, ours, theirs, reg)
            if r is None:
                bad.append(reg)
            else:
                out += r
    return "".join(out), bad


# ---------------------------------------------------------------- post-fix (ทำซ้ำได้)
SPEAR_RC = ('"controller.render.mb_player_spear": "!variable.is_first_person && !variable.map_face_icon && '
            '!variable.is_paperdoll && (variable.mb_hold_spear ?? 0.0)"')
SWORD_OLD = '(variable.mb_hold_sword ?? 0.0)"'
SWORD_NEW = '(variable.mb_hold_sword ?? 0.0) && !(variable.mb_hold_spear ?? 0.0)"'


def _d_rc_list():
    """ลิสต์ render controller ของตัวละครในแพ็กหอก (D) [(ชื่อ, เงื่อนไข)] ตามลำดับ"""
    ent = jsonc.load(str(D / "RP/entity/player.entity.json"))["minecraft:client_entity"]["description"]
    return [next(iter(x.items())) for x in ent.get("render_controllers", []) if isinstance(x, dict)]


SKILL_RANGE = re.compile(r'"mb:skill": \{\s*"type": "int",\s*"range": \[\s*0,\s*(\d+)\s*\]')


def post_fix(rel, text):
    """(4 ต.ค.) ทั่วไปขึ้น: ยึดค่าจากแพ็กหอก (D) — อาวุธใหม่ (หอก / คาตานะ Yume / เคียว Yume) ไม่ต้องเขียนกติกาเพิ่มทีละชิ้น"""
    if rel == "RP/entity/player.entity.json":
        rcs = _d_rc_list()
        d_cond = dict(rcs)
        # เงื่อนไขคาตานะ = ของ D (ตัดอาวุธที่ต่อสายแบบคาตานะออกครบทุกชิ้น)
        sw = d_cond.get("controller.render.mb_player_sword")
        m = re.search(r'"controller\.render\.mb_player_sword": "[^"]*"', text)
        if sw and m and m.group(0) != f'"controller.render.mb_player_sword": "{sw}"':
            text = text.replace(m.group(0), f'"controller.render.mb_player_sword": "{sw}"', 1)
        # (21 ต.ค.) RC ของแพ็กเราทุกตัว (controller.render.mb_*) ที่ W มีอยู่ = เงื่อนไขตาม D (เช่น ขวานไม่วาดตอนถือกีตาร์)
        for name, cond in rcs:
            # (24 ต.ค.) ช่องตู้เสื้อผ้า mb_wd_* = โปรแกรมตู้ (Auto Clothes) ตั้งเงื่อนไขเอง (เช่น ซ่อนชุดอกตอนใส่เกราะ) — ไม่ทับด้วยของ D
            if not name.startswith("controller.render.mb_") or name.startswith("controller.render.mb_wd_"):
                continue
            m = re.search(r'"' + re.escape(name) + r'": "[^"]*"', text)
            if m and m.group(0) != f'"{name}": "{cond}"':
                text = text.replace(m.group(0), f'"{name}": "{cond}"', 1)
        # render controller ที่ D มีแต่ W ไม่มี -> แทรกต่อจากตัวก่อนหน้าตามลำดับของ D (ตัวแรกสุดต่อจาก dagger)
        #   (21 ต.ค.) ทุกตัวที่ขึ้นต้น controller.render.mb_ (เดิมเฉพาะ mb_player_* — locator ธนู/กีตาร์ mb_bow_loc / mb_guitar_loc ตกหล่น)
        names = [n for n, _c in rcs]
        for i, (name, cond) in enumerate(rcs):
            if f'"{name}"' in text or not name.startswith("controller.render.mb_") or name.startswith("controller.render.mb_wd_"):
                continue
            prev = next((names[j] for j in range(i - 1, -1, -1) if f'"{names[j]}"' in text),
                        "controller.render.mb_player_dagger")
            m = re.search(r'\n(\s*)\{\n(\s*)"' + re.escape(prev) + r'": "[^"]*"\n\s*\},', text)
            assert m, f"หา RC {prev} ในลิสต์ไม่เจอ"
            ind, ind2 = m.group(1), m.group(2)
            text = text[:m.end()] + f'\n{ind}{{\n{ind2}"{name}": "{cond}"\n{ind}}},' + text[m.end():]
    elif rel == "BP/entities/player.json":
        m = SKILL_RANGE.search(text)
        assert m, "หา property mb:skill ไม่เจอ"
        dm = SKILL_RANGE.search((D / "BP/entities/player.json").read_text(encoding="utf-8"))
        want = max(12, int(dm.group(1)) if dm else 12)
        if int(m.group(1)) < want:
            s, e = m.span(1)
            text = text[:s] + str(want) + text[e:]
        # (21 ต.ค.) property ที่ D มีแต่ W ไม่มี (เช่น mb:bash_cd ตีพิเศษโล่) -> แทรกต้นรายการ properties ของ W
        d_props = jsonc.load(str(D / "BP/entities/player.json"))["minecraft:entity"]["description"].get("properties", {})
        pm = re.search(r'"properties"\s*:\s*\{', text)
        assert pm, "หา properties ใน player.json ไม่เจอ"
        add = [f'\n        "{k}": {json.dumps(v, ensure_ascii=False)},' for k, v in d_props.items() if f'"{k}"' not in text]
        if add:
            text = text[:pm.end()] + "".join(add) + text[pm.end():]
    elif rel == "RP/textures/item_texture.json":
        d_tex = jsonc.load(str(D / "RP/textures/item_texture.json")).get("texture_data", {})
        # (7 ต.ค.) ทุกไอคอนที่แพ็กหอกมีแต่ตู้ยังไม่มี (เดิมเฉพาะ dark_spear/yume_* — demon_spell ตกหล่น)
        for key in d_tex:
            if f'"{key}"' not in text:
                m = re.search(r'("texture_data"\s*:\s*\{)', text)
                assert m, "หา texture_data ไม่เจอ"
                text = text[:m.end()] + f'\n    "{key}": {{ "textures": "{d_tex[key]["textures"]}" }},' + text[m.end():]
    return text


# ---------------------------------------------------------------- ไฟล์ที่สร้างใหม่จากของในแพ็กตู้เอง (ไม่คัดลอกจาก D)
#  mb_player_body_spear = ตัวคนตอนถือหอก สร้างจาก EpicFight_body (build_dark_spear.py) — EpicFight_body ของตู้มีแก้ uv แขน (ของตู้เอง)
#  -> ต้องสร้างจากตัวคนของตู้ ไม่งั้นถือหอกแล้วแขนใช้ uv เก่า
GENERATED = {"RP/models/entity/mb_player_body_spear.geo.json"}


def gen_body_spear():
    import build_dark_spear as bds
    body = jsonc.load(str(W / "RP/models/entity/EpicFight_body.geo.json"))
    bg = json.loads(json.dumps(body["minecraft:geometry"][0]))
    bg["description"] = dict(bg["description"], identifier="geometry.mb_player_body_spear")
    next(b for b in bg["bones"] if b["name"] == "PHead")["parent"] = "PBody2"
    tmp = Path(os.environ.get("TEMP", ".")) / "mw_body_spear.json"
    bds.jdump(tmp, {"format_version": body.get("format_version", "1.12.0"), "minecraft:geometry": [bg]},
              ["สร้างโดย tools/merge_into_wardrobe.py จาก EpicFight_body.geo.json ของแพ็กตู้ — ห้ามแก้ไฟล์นี้",
               "geometry.mb_player_body_spear = ตัวคนตอนถือ Dark Spear (PHead ใต้ PBody2 / uv แขนตามตัวคนของตู้)"])
    return tmp.read_text(encoding="utf-8")


# ---------------------------------------------------------------- manifest
def bump(manifests):
    docs, new_ver = {}, {}
    for p in manifests:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        v = d["header"]["version"]
        nv = [v[0], v[1], v[2] + 1]
        d["header"]["version"] = nv
        for mod in d.get("modules", []):
            if "version" in mod and isinstance(mod["version"], list):
                mod["version"] = list(nv)
        new_ver[d["header"]["uuid"]] = nv
        docs[p] = d
    for p, d in docs.items():
        for dep in d.get("dependencies", []):
            if dep.get("uuid") in new_ver:
                dep["version"] = list(new_ver[dep["uuid"]])
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    return [".".join(map(str, d["header"]["version"])) for d in docs.values()]


# ---------------------------------------------------------------- main
def flat_source():
    """(21 ต.ค.) แพ็กหลักแยกโฟลเดอร์ย่อยแล้ว (tools/reorg_pack.py) แต่ตู้ยังโครงเดิม -> รวมจากสำเนาแบบเดิม (tools/flatten_pack.py)
    สำเนาเก็บที่ W.parent/_epicfight_flat (สร้างใหม่ทุกรอบ — ของรอบก่อนย้ายลงถังขยะ) / ฐานรอบหน้า (SNAP) = สำเนานี้ = โครงเดียวกับตู้"""
    global D
    if not (D / "RP/animations/core").exists():
        return
    import flatten_pack
    out = W.parent / "_epicfight_flat"
    if out.exists():
        _recycle(out)
    flatten_pack.flatten(D, out)
    print(f"(แพ็กหลักแยกโฟลเดอร์ย่อย -> รวมจากสำเนาแบบเดิม {out})")
    D = out


def _recycle(p):
    """ย้ายลงถังขยะ (กติกาผู้ใช้: ลบ = ถังขยะ) — ไม่ได้ = ย้ายไปไว้ข้าง ๆ ชื่อมีเวลา"""
    try:
        import subprocess
        ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
              f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory('{p}', 'OnlyErrorDialogs', 'SendToRecycleBin')")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True)
        if not Path(p).exists():
            return
    except Exception:
        pass
    shutil.move(str(p), str(p) + "_old_" + time.strftime("%Y%m%d-%H%M%S"))


def main():
    write = "--write" in sys.argv
    flat_source()
    b, w, d = tree(B), tree(W), tree(D)
    snap = tree(SNAP) if SNAP.exists() else {}
    plan, problems = [], []
    for rel in sorted(set(d) | set(b) | set(snap)):
        if rel.endswith("manifest.json") or rel in GENERATED:
            continue
        base_p = snap.get(rel) if snap else b.get(rel)
        if snap and rel not in snap:
            base_p = None if rel in d else b.get(rel)
        d_p, w_p = d.get(rel), w.get(rel)
        hb, hd, hw = md5(base_p), md5(d_p), md5(w_p)
        if hd == hb:
            continue                                  # D ไม่ได้เปลี่ยน
        if hw == hd:
            continue                                  # เหมือนกันแล้ว
        if hw == hb:
            plan.append(("copy" if d_p else "delete", rel, None))
            continue
        if not d_p:
            problems.append(f"{rel}: D ลบไฟล์ แต่ W แก้ไฟล์นี้ — ไม่แตะ ดูเอง")
            continue
        if Path(rel).suffix.lower() not in TEXT_EXT:
            problems.append(f"{rel}: ไฟล์ไบนารีถูกแก้ทั้งสองฝั่ง")
            continue
        text, bad = merge_file(rel, base_p, w_p, d_p)
        if bad:
            problems.append(f"{rel}: รวมเองไม่ได้ {len(bad)} จุด " + ", ".join(f"base[{c[1]}:{c[2]}]" for c in bad[:5]))
            continue
        plan.append(("merge", rel, text))
    for rel in ("RP/entity/player.entity.json", "BP/entities/player.json", "RP/textures/item_texture.json"):
        if not any(x[1] == rel for x in plan) and rel in w:
            cur = w[rel].read_text(encoding="utf-8")
            if post_fix(rel, cur) != cur:
                plan.append(("merge", rel, cur))
    for rel in GENERATED:
        text = gen_body_spear()       # EpicFight_body ของตู้ที่จะใช้ = ฉบับปัจจุบัน (ไฟล์นี้ไม่มีใน plan รอบนี้ถ้า D ไม่ได้แก้)
        if any(x[1] == "RP/models/entity/EpicFight_body.geo.json" for x in plan):
            print("  (EpicFight_body เปลี่ยนรอบนี้ — รันซ้ำอีกครั้งหลัง --write เพื่อสร้าง mb_player_body_spear ใหม่)")
        if not (W / rel).exists() or (W / rel).read_text(encoding="utf-8") != text:
            plan.append(("merge", rel, text))

    kinds = {}
    for k, rel, _ in plan:
        kinds.setdefault(k, []).append(rel)
    for k, v in kinds.items():
        print(f"== {k}: {len(v)}")
        for rel in v:
            print("    ", rel)
    if problems:
        print("✘ จุดที่รวมเองไม่ได้ — ยังไม่เขียนอะไร:")
        for p in problems:
            print("    ", p)
        raise SystemExit(1)
    if not plan:
        print("แพ็กตู้มีงานหอกล่าสุดครบแล้ว")
        return
    # ตรวจผลก่อนเขียน: JSON อ่านได้ + ไม่มีเครื่องหมายชน
    staged = {}
    for k, rel, text in plan:
        if k == "merge":
            text = post_fix(rel, text)
            assert "<<<<<<<" not in text and ">>>>>>>" not in text, rel
            if rel.endswith(".json"):
                tmp = Path(os.environ.get("TEMP", ".")) / "mw_check.json"
                tmp.write_text(text, encoding="utf-8")
                jsonc.load(str(tmp))
            staged[rel] = text
    if not write:
        print("(ดูอย่างเดียว — ใส่ --write เพื่อรวมจริง)")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = BACKUP_ROOT / stamp
    for top in ("BP", "RP"):
        shutil.copytree(W / top, bk / top, ignore=shutil.ignore_patterns("__pycache__"))
    for f in ("wardrobe.json", "wardrobe_protocol.json"):
        if (W / f).exists():
            shutil.copy2(W / f, bk / f)
    print(f"สำรองแพ็กตู้ -> {bk}")
    for k, rel, _ in plan:
        dst = W / rel
        if k == "copy":
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(d[rel], dst)
        elif k == "delete":
            dst.unlink()
        else:
            dst.write_text(staged[rel], encoding="utf-8")
    vers = bump([W / "BP" / "manifest.json", W / "RP" / "manifest.json"])
    # ฐานครั้งถัดไป = D ตอนนี้
    if SNAP.exists():
        shutil.move(str(SNAP), str(bk / "_spear_merge_base_prev"))   # (21 ต.ค.) ฐานเก่าเก็บไว้ในสำรอง (ไม่ลบทิ้ง)
    for top in ("BP", "RP"):
        shutil.copytree(D / top, SNAP / top, ignore=shutil.ignore_patterns("__pycache__", "manifest.json"))
    print(f"รวมแล้ว {len(plan)} ไฟล์ / แพ็กตู้เวอร์ชัน {vers} / ฐานรอบหน้า -> {SNAP}")


if __name__ == "__main__":
    raise SystemExit("[Upgrade copy] ปิดไว้: tool นี้เขียนลงตู้เสื้อผ้า V2 จริง — ห้ามรันจากโฟลเดอร์ Upgrade (ใช้ตัวในโฟลเดอร์ Epic Fight เดิมเมื่อผู้ใช้สั่ง)")
if False:
    main()
