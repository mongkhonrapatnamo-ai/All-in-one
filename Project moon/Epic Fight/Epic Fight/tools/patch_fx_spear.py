# -*- coding: utf-8 -*-
"""
patch_fx_spear.py — เสียงตีธรรมดาของ Dark Spear ใน controller.animation.mb_fx  (2 ต.ค. 2026)
  mb_fx.ac.json ตอนนี้สร้างโดย build_player.py (ห้ามรันซ้ำ) — build_fx.py รุ่นเก่าเขียนทับไม่ได้ (กติกาไม่เหมือนกัน)
  -> แก้เฉพาะจุด:
     1) state เสียงคาตานะ: v.mb_hold_sword -> (v.mb_hold_sword && !v.mb_hold_spear)  (หอกต่อสายแบบคาตานะ ไม่งั้นเสียงคาตานะดังซ้อน)
     2) เพิ่ม state fx_spear_1..3 (คลิป mb.fx_spear_N จาก build_fx.py) โครงเดียวกับ state ตีอาวุธอื่นในไฟล์
  รันซ้ำได้ (เจอว่าแก้แล้ว = ข้าม) / ตรวจว่า dump แล้วหน้าตาเหมือนต้นฉบับก่อนแก้
"""
import copy
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402

RP = _pp.pack_path(Path(__file__).resolve().parent.parent / "EpicFight - YKatana - Scythe") / "RP"
AC = RP / "animation_controllers" / "mb_fx.ac.json"
FX = RP / "animations" / "mb_fx.animation.json"
HITS = (1, 2, 3)
KAT_OLD = "(v.mb_hold_sword && !v.mb_hold_spear)"
# (4 ต.ค.) เคียว Yume Shirokane ต่อสายแบบคาตานะ (v.mb_hold_sword) เหมือนหอก -> ตัดออกจากเสียงคาตานะด้วย
KAT_4OCT = "(v.mb_hold_sword && !v.mb_hold_spear && !v.mb_hold_scythe)"
# (8 ต.ค.) อาวุธชุดใหม่ (tools/build_weapons5.py): Reigirisu (ท่าเคียว) / หอก Lance (ท่าหอก) / โล่ (ท่าโล่) ตัดออกด้วย
#   — ดาบ Gothic = ท่าคาตานะ Yume ใช้เสียงคาตานะเหมือนคาตานะ Yume
KAT = "(v.mb_hold_sword && !v.mb_hold_spear && !v.mb_hold_scythe && !v.mb_hold_reigirisu && !v.mb_hold_lance && !v.mb_hold_shield)"


def dumps(obj, ind=0):
    """หน้าตาแบบ build_player: ย่อหน้า 2 / array ของค่าเดี่ยวอยู่บรรทัดเดียว "[ "a", "b" ]" """
    sp = "  "
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        items = [f"{sp * (ind + 1)}{json.dumps(k, ensure_ascii=False)}: {dumps(v, ind + 1)}" for k, v in obj.items()]
        return "{\n" + ",\n".join(items) + "\n" + sp * ind + "}"
    if isinstance(obj, list):
        if not obj:
            return "[]"
        if all(not isinstance(x, (dict, list)) for x in obj):
            return "[ " + ", ".join(json.dumps(x, ensure_ascii=False) for x in obj) + " ]"
        items = [f"{sp * (ind + 1)}{dumps(x, ind + 1)}" for x in obj]
        return "[\n" + ",\n".join(items) + "\n" + sp * ind + "]"
    return json.dumps(obj, ensure_ascii=False)


def split_header(text):
    lines = text.split("\n")
    n = 0
    while n < len(lines) and lines[n].lstrip().startswith("//"):
        n += 1
    return "\n".join(lines[:n]) + "\n", "\n".join(lines[n:])


def main():
    text = AC.read_text(encoding="utf-8")
    header, body = split_header(text)
    d = json.loads(body)
    if dumps(d) + "\n" != body:
        raise SystemExit("✘ รูปแบบไฟล์ไม่ตรงแบบ build_player — แก้แบบ dump ไม่ได้ ดูก่อน")
    ctl = d["animation_controllers"]["controller.animation.mb_fx"]
    st = ctl["states"]
    fx = jsonc.load(str(FX))["animations"]
    changed = []
    s = json.dumps(st, ensure_ascii=False)
    if KAT_OLD in s:                                  # รุ่นก่อน 4 ต.ค. (ตัดแค่หอก)
        st = json.loads(s.replace(KAT_OLD, KAT))
        changed.append("คาตานะตัดเคียวออก")
    elif KAT_4OCT in s:                               # รุ่น 4 ต.ค. (หอก + เคียว) -> + อาวุธชุด 8 ต.ค.
        st = json.loads(s.replace(KAT_4OCT, KAT))
        changed.append("คาตานะตัด Reigirisu / หอก Lance / โล่ออก")
    if "fx_spear_1" not in st:
        st = add_spear_attacks(st, fx)
        changed.append("คาตานะตัดหอกออก + state fx_spear_1..3")
    for n in SPEAR_SKILLS:
        if f"animation.mb.fx_skill_{n}" in fx and f"fx_skill_{n}" not in st:
            st = add_skill(st, fx, n)
            changed.append(f"state fx_skill_{n}")
    if not changed:
        print("mb_fx.ac.json: มีเสียงหอก/คาตานะ Yume ครบแล้ว ข้าม")
        return
    ctl["states"] = st
    AC.write_text(header + dumps(d) + "\n", encoding="utf-8")
    jsonc.load(str(AC))
    print("mb_fx.ac.json:", " / ".join(changed))


SPEAR_SKILLS = (10, 11, 12, 13, 14, 15, 19, 20, 21, 22, 23, 24, 25, 26, 27)   # mb:skill หอก 10-12 / (4 ต.ค.) คาตานะ Yume 13-15 (เคียว 16-18 ถอดแล้ว 5 ต.ค.) / (19 ต.ค.) กีตาร์ Gothic โล่ 19-27
#   เติม state ให้เฉพาะเลขที่ build_fx มีคลิป fx_skill_N (ตอนนี้ 12 = s3 หอก / 13-15 = เสียงสกิลคาตานะ Yume)


def add_skill(st, fx, n):
    """state เสียงสกิล n โครงเดียวกับ fx_skill_7..9 ของ build_player + ทางเข้าจาก off และจากทุก state ตี"""
    L = fx[f"animation.mb.fx_skill_{n}"]["animation_length"]
    enter = {f"fx_skill_{n}": f"v.mb_in_skill && v.mb_skill_cur == {n}.0"}
    for k, v in st.items():
        tr = v.get("transitions") or []
        idx = [j for j, t in enumerate(tr) if next(iter(t)).startswith("fx_skill_")]
        if idx and k != "init":
            tr.insert(idx[-1] + 1, dict(enter))
    st[f"fx_skill_{n}"] = {"animations": [f"mb.fx_skill_{n}"], "on_entry": ["v.mb_fx_st = q.life_time;"],
                           "transitions": [{"off": f"!v.mb_in_skill || v.mb_skill_cur != {n}.0 || q.life_time - v.mb_fx_st >= {L:g}"}]}
    return st


def add_spear_attacks(st, fx):
    for h in HITS:
        assert f"animation.mb.fx_spear_{h}" in fx, "รัน build_fx.py ก่อน (คลิป mb.fx_spear_N)"
    # 1) คาตานะไม่ทำงานตอนถือหอก
    s = json.dumps(st, ensure_ascii=False)
    s = s.replace("v.mb_hold_sword", KAT)
    st = json.loads(s)
    # 2) state หอก — แม่แบบ = fx_kat_1 (โครงเดียวกัน: ทางไปสกิล / off ตอนสกิล / ไม้อื่น / ตีไม้เดิมซ้ำ / ครบเวลา)
    tpl = st["fx_kat_1"]
    skill_tr = [t for t in tpl["transitions"] if next(iter(t)).startswith("fx_skill") or (next(iter(t)) == "off" and t["off"] == "v.mb_in_skill")]
    new_states = {}
    for h in HITS:
        L = fx[f"animation.mb.fx_spear_{h}"]["animation_length"]
        tr = copy.deepcopy(skill_tr)
        tr += [{f"fx_spear_{o}": f"v.mb_hold_spear && v.mb_atk_no == {o}.0"} for o in HITS if o != h]
        tr += [{"off": f"v.mb_atk_no == {h}.0 && v.mb_st > v.mb_fx_st"},
               {"off": f"!v.mb_hold_spear || q.life_time - v.mb_fx_st >= {L:g}"}]
        new_states[f"fx_spear_{h}"] = {"animations": [f"mb.fx_spear_{h}"], "on_entry": ["v.mb_fx_st = q.life_time;"], "transitions": tr}
    # ใส่ต่อจาก fx_kat_draw (ก่อน state สกิล) ให้ลำดับอ่านง่าย
    out = {}
    for k, v in st.items():
        out[k] = v
        if k == "fx_kat_draw":
            out.update(new_states)
    # off: ทางเข้า state หอก (ต่อจากทางเข้าคาตานะ)
    off = out["off"]["transitions"]
    i = max(j for j, t in enumerate(off) if next(iter(t)).startswith("fx_kat")) + 1
    off[i:i] = [{f"fx_spear_{h}": f"v.mb_in_attack && v.mb_hold_spear && v.mb_atk_no == {h}.0"} for h in HITS]
    return out


if __name__ == "__main__":
    main()
