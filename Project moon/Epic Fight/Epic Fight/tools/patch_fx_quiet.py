# -*- coding: utf-8 -*-
"""
patch_fx_quiet.py — เสียงตีปกติแยกของคาตานะ Yume / กีตาร์ ใน controller.animation.mb_fx  (18 ต.ค. 2026)
  ผู้ใช้: "เสียงของอาวุธ yume_katana ลดความดังของเสียงทั้งหมดลง 60%" + "ลดเสียงเคียวกีต้าลงมา 50%"
  เดิม: คาตานะ Yume เล่น state fx_kat_* (เสียงคาตานะ — คาตานะ Onimaru / ดาบ Gothic ใช้ร่วม)
        กีตาร์ เล่น state fx_axe_* (v.mb_hold_axe นับกีตาร์ด้วย — ขวานใช้ร่วม)
  -> ไฟล์เสียงเดิมแต่ id แยก (เบากว่า) ต้องมี state ของตัวเอง:
     1) state คาตานะตัดคาตานะ Yume ออก / state ขวานตัดกีตาร์ออก
     2) เพิ่ม state fx_yk_1..3 (แม่แบบ fx_kat_N) / fx_gt_1..3 (แม่แบบ fx_axe_N) — คลิป mb.fx_yk_N / mb.fx_gt_N จาก build_fx.py
  mb_fx.ac.json สร้างโดย build_player.py (ห้ามรันซ้ำ) -> แก้เฉพาะจุดแบบ patch_fx_spear.py / รันซ้ำได้ (แก้แล้ว = ข้าม)
  ลำดับ: python tools/build_fx.py  ->  python tools/patch_fx_quiet.py
"""
import copy
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402
from patch_fx_spear import KAT, dumps, split_header  # noqa: E402

RP = _pp.pack_path(Path(__file__).resolve().parent.parent / "EpicFight - YKatana - Scythe") / "RP"
AC = RP / "animation_controllers" / "mb_fx.ac.json"
FX = RP / "animations" / "mb_fx.animation.json"
HITS = (1, 2, 3)
KAT_Q = KAT[:-1] + " && !v.mb_hold_ykatana)"
AXE, AXE_Q = "v.mb_hold_axe", "(v.mb_hold_axe && !v.mb_hold_guitar)"
# ชุดใหม่: (คำนำหน้า state, state แม่แบบ, เงื่อนไขอาวุธแม่แบบ (หลังแก้), ตัวแปรถือของชุดใหม่)
NEW = [("fx_yk", "fx_kat", KAT_Q, "v.mb_hold_ykatana"),
       ("fx_gt", "fx_axe", AXE_Q, "v.mb_hold_guitar")]


def main():
    text = AC.read_text(encoding="utf-8")
    header, body = split_header(text)
    d = json.loads(body)
    if dumps(d) + "\n" != body:
        raise SystemExit("✘ รูปแบบไฟล์ไม่ตรงแบบ build_player — แก้แบบ dump ไม่ได้ ดูก่อน")
    st = d["animation_controllers"]["controller.animation.mb_fx"]["states"]
    fx = jsonc.load(str(FX))["animations"]
    changed = []
    s = json.dumps(st, ensure_ascii=False)
    if KAT_Q not in s:
        if KAT not in s:
            raise SystemExit("✘ หาเงื่อนไขคาตานะไม่เจอ — ดูไฟล์ก่อน")
        s = s.replace(KAT, KAT_Q)
        changed.append("คาตานะตัดคาตานะ Yume ออก")
    if AXE_Q not in s:
        s = s.replace(AXE, AXE_Q)
        changed.append("ขวานตัดกีตาร์ออก")
    st = json.loads(s)
    for pre, tpl, cond, var in NEW:
        if f"{pre}_1" in st:
            continue
        for h in HITS:
            assert f"animation.mb.{pre}_{h}" in fx, f"รัน build_fx.py ก่อน (คลิป mb.{pre}_N)"
        new_states = {}
        for h in HITS:
            L = fx[f"animation.mb.{pre}_{h}"]["animation_length"]
            t = copy.deepcopy(st[f"{tpl}_{h}"])
            t["animations"] = [f"mb.{pre}_{h}"]
            tr = []
            for x in t["transitions"]:
                (k, v), = x.items()
                if k.startswith(tpl + "_"):
                    if not k[len(tpl) + 1:].isdigit():          # fx_kat_draw — คาตานะ Yume ไม่มีท่าชักฟัน
                        continue
                    x = {pre + k[len(tpl):]: v.replace(cond, var)}
                elif k == "off" and cond in v:
                    if "q.life_time - v.mb_fx_st >=" not in v:
                        raise SystemExit(f"✘ {tpl}_{h}: ทางออก off ไม่ใช่แบบที่รู้จัก: {v}")
                    x = {"off": f"!{var} || q.life_time - v.mb_fx_st >= {L:g}"}
                tr.append(x)
            if any(cond in json.dumps(x, ensure_ascii=False) for x in tr):
                raise SystemExit(f"✘ {pre}_{h}: ยังมีเงื่อนไขของแม่แบบค้าง")
            t["transitions"] = tr
            new_states[f"{pre}_{h}"] = t
        # วางต่อจาก state สุดท้ายของแม่แบบ (อ่านง่าย)
        last = [k for k in st if k.startswith(tpl + "_")][-1]
        out = {}
        for k, v in st.items():
            out[k] = v
            if k == last:
                out.update(new_states)
        st = out
        off = st["off"]["transitions"]
        i = max(j for j, x in enumerate(off) if next(iter(x)).startswith(tpl + "_")) + 1
        off[i:i] = [{f"{pre}_{h}": f"v.mb_in_attack && {var} && v.mb_atk_no == {h}.0"} for h in HITS]
        changed.append(f"state {pre}_1..3")
    if not changed:
        print("mb_fx.ac.json: เสียงคาตานะ Yume / กีตาร์ แยกแล้ว ข้าม")
        return
    d["animation_controllers"]["controller.animation.mb_fx"]["states"] = st
    AC.write_text(header + dumps(d) + "\n", encoding="utf-8")
    jsonc.load(str(AC))
    print("mb_fx.ac.json:", " / ".join(changed))


if __name__ == "__main__":
    main()
