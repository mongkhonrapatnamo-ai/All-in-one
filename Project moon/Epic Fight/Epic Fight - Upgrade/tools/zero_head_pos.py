# -*- coding: utf-8 -*-
"""
zero_head_pos.py — position ของหัว (PHead) ในท่าผู้เล่นทุกอาวุธ = 0  (ผู้ใช้สั่ง 1 ต.ค. 2026 ค่ำ)
=========================================================================================
  python tools/zero_head_pos.py          แก้ไฟล์ในแพ็ก (สำรองไว้ใน _backup/zero-head-pos_<เวลา>/ ก่อน)
  python tools/zero_head_pos.py --rig    + คีย์ position ของ PHead ในอนิเมชั่นที่ฝังใน spear-model.bbmodel ด้วย
                                           (ไม่ทำถ้า Blockbench เปิดไฟล์นั้นค้างแบบยังไม่เซฟ)

  แก้แบบ "แทนตัวเลขในค่า position ของ PHead" ตรง ๆ ในข้อความ — ส่วนอื่นของไฟล์เหมือนเดิมทุกตัวอักษร
  (ไฟล์อนิเมชั่นของผู้ใช้หน้าตาผสม: บางไฟล์ Blockbench บางไฟล์เครื่องมือเก่า บางไฟล์มีคอมเมนต์)
  คีย์เฟรม (เวลา) ยังอยู่ครบ แค่ค่าเป็น 0 — เปิดใน Blockbench ยังเห็นคีย์เดิม
  ข้ามไฟล์ที่ไม่ใช่ท่าตัวผู้เล่นของอาวุธ: dagger-epicfight (attachable) / mb_arm_layer (ท่ากิน/โล่/กล้องส่อง)
"""
import json
import re
import shutil
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsonc  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
ANIM = WORK / "EpicFight - YKatana - Scythe" / "RP" / "animations"
RIG = WORK / "spear-model.bbmodel"
SKIP = {"dagger-epicfight.animation.json", "mb_arm_layer.animation.json"}
NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def _skip_ws_comments(t, i):
    while i < len(t):
        if t[i] in " \t\r\n":
            i += 1
        elif t.startswith("//", i):
            i = t.find("\n", i)
            i = len(t) if i < 0 else i
        else:
            break
    return i


def _value_end(t, i):
    """จุดจบของค่า JSON ที่เริ่มที่ i (object/array/string/number) — รู้จัก string และคอมเมนต์ //"""
    if t[i] in "{[":
        depth, ins, esc = 0, False, False
        k = i
        while k < len(t):
            c = t[k]
            if ins:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    ins = False
            elif c == '"':
                ins = True
            elif t.startswith("//", k):
                k = t.find("\n", k)
                continue
            elif c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
                if depth == 0:
                    return k + 1
            k += 1
        raise ValueError("วงเล็บไม่ครบ")
    if t[i] == '"':
        k = i + 1
        while t[k] != '"' or t[k - 1] == "\\":
            k += 1
        return k + 1
    m = NUM.match(t, i)
    return m.end()


def _zero_numbers(span):
    """แทนตัวเลขทุกตัวที่ไม่อยู่ใน string ด้วย 0 (ชื่อเวลา "0.2" อยู่ใน string -> ไม่โดน)"""
    out, i, ins, esc = [], 0, False, False
    while i < len(span):
        c = span[i]
        if ins:
            out.append(c)
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                ins = False
            i += 1
            continue
        if c == '"':
            ins = True
            out.append(c)
            i += 1
            continue
        m = NUM.match(span, i)
        if m and (i == 0 or not (span[i - 1].isalnum() or span[i - 1] in "_.")):
            out.append("0")
            i = m.end()
            continue
        out.append(c)
        i += 1
    return "".join(out)


def zero_text(t):
    """ทุก "PHead": {...} -> ค่า "position" ข้างในเป็น 0 — คืน (ข้อความใหม่, จำนวนบล็อกที่แก้)"""
    n = 0
    pos = 0
    while True:
        i = t.find('"PHead"', pos)
        if i < 0:
            break
        j = _skip_ws_comments(t, i + len('"PHead"'))
        if t[j] != ":":
            pos = i + 1
            continue
        j = _skip_ws_comments(t, j + 1)
        if t[j] != "{":
            pos = i + 1
            continue
        end = _value_end(t, j)
        blk = t[j:end]
        # หา "position" ที่เป็นคีย์ชั้นแรกของบล็อก PHead
        k, depth, ins, esc, found = 1, 0, False, False, None
        while k < len(blk) - 1:
            c = blk[k]
            if ins:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    ins = False
                k += 1
                continue
            if c == '"':
                if depth == 0 and blk.startswith('"position"', k):
                    found = k
                    break
                ins = True
            elif c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
            k += 1
        if found is not None:
            v0 = _skip_ws_comments(blk, _skip_ws_comments(blk, found + len('"position"')) + 1)
            v1 = _value_end(blk, v0)
            newv = _zero_numbers(blk[v0:v1])
            if newv != blk[v0:v1]:
                blk = blk[:v0] + newv + blk[v1:]
                t = t[:j] + blk + t[end:]
                n += 1
            end = j + len(blk)
        pos = end
    return t, n


def check_same_except_head(old, new):
    """ทุกอย่างต้องเหมือนเดิม ยกเว้น position ของ PHead ที่ต้องเป็น 0 หมด"""
    def strip(d):
        for c in (d.get("animations") or {}).values():
            ph = (c.get("bones") or {}).get("PHead")
            if ph and "position" in ph:
                ph["position"] = "<HEAD>"
        return d

    def zeros(v):
        if isinstance(v, dict):
            return all(zeros(x) for x in v.values())
        if isinstance(v, list):
            return all(zeros(x) for x in v)
        return v == 0

    ok_zero = all(zeros(((c.get("bones") or {}).get("PHead") or {}).get("position", 0))
                  for c in (new.get("animations") or {}).values())
    return strip(old) == strip(new), ok_zero


def main():
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = WORK / "_backup" / f"zero-head-pos_{stamp}"
    bk.mkdir(parents=True, exist_ok=True)
    total = 0
    for f in sorted(ANIM.glob("*.json")):
        if f.name in SKIP:
            continue
        t = f.read_text(encoding="utf-8")
        new, n = zero_text(t)
        if not n:
            continue
        old_d = jsonc.loads(t) if hasattr(jsonc, "loads") else json.loads(jsonc.strip(t))
        new_d = jsonc.loads(new) if hasattr(jsonc, "loads") else json.loads(jsonc.strip(new))
        same, zero = check_same_except_head(old_d, new_d)
        if not (same and zero):
            raise SystemExit(f"✘ {f.name}: ตรวจไม่ผ่าน (ส่วนอื่นเปลี่ยน={not same} / ยังไม่เป็น 0={not zero}) — ไม่เขียน")
        shutil.copy2(f, bk / f.name)
        f.write_text(new, encoding="utf-8")
        total += n
        print(f"  {f.name:<44} {n} คลิป")
    print(f"แพ็ก: position ของ PHead = 0 รวม {total} คลิป (สำรอง -> {bk})")

    if "--rig" in sys.argv and RIG.exists():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from spear_sync import rig_open_unsaved
        if rig_open_unsaved():
            print("✘ ไม่แก้ rig: Blockbench เปิด spear-model ค้างแบบยังไม่เซฟ (●)")
            return
        shutil.copy2(RIG, bk / RIG.name)
        d = json.load(open(RIG, encoding="utf-8"))
        nk = 0
        for a in d.get("animations", []):
            for an in (a.get("animators") or {}).values():
                if an.get("name") != "PHead":
                    continue
                for kf in an.get("keyframes", []):
                    if kf.get("channel") == "position":
                        for dp in kf.get("data_points", []):
                            for ax in ("x", "y", "z"):
                                if ax in dp:
                                    dp[ax] = "0" if isinstance(dp[ax], str) else 0
                        nk += 1
        RIG.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"rig: คีย์ position ของ PHead = 0 รวม {nk} คีย์")


if __name__ == "__main__":
    main()
