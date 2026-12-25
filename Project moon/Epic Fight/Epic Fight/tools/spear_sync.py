# -*- coding: utf-8 -*-
"""
spear_sync.py — ดึงท่าหอกล่าสุดจาก spear-model.bbmodel (Blockbench) ลงแพ็ก + จัดตามกติกาหอก  (1 ต.ค. 2026)
=====================================================================================================
  python tools/spear_sync.py            rig -> แพ็ก (เฉพาะคลิปที่ต่างจริง) + ตัด position ของ PHead + ปรับความยาว state
  python tools/spear_sync.py --rig      + ล้าง rig ด้วย: ลบท่าชุด 2 / ท่าชัก-เก็บ / ตีชัก และคีย์ position ของ PHead ในท่าหอก
                                          (ไม่ยอมทำถ้า Blockbench เปิด spear-model ค้างไว้แบบยังไม่เซฟ — กดเซฟแล้วปิดแท็บก่อน)

กติกาหอก (ผู้ใช้สั่ง 1 ต.ค. ค่ำ)
  - ไม่มีชุด 2 (ท่าเก็บอาวุธ) / ท่าชัก-เก็บ / ตีชัก — ถือหอก = ถืออาวุธตลอด
  - หัว (PHead) อยู่ใต้ PBody2 (rig + ตัวคนในเกมตอนถือหอก) -> ท่าหอกไม่ใช้ position ของ PHead
  - ไฟล์: Spear-Move-EpicFight / Spear-Attack-EpicFight / Skill-Spear-N ในไฟล์สกิลรวม Skill-EpicFight
สำรองไฟล์ที่จะแก้ไว้ใน _backup/spear-sync_<เวลา>/ ทุกครั้ง
"""
import copy
import json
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
import bb_anim  # noqa: E402
import bbjson  # noqa: E402
import build_dark_spear as bds  # noqa: E402
import jsonc  # noqa: E402

RIG = bds.WORK / "spear-model.bbmodel"
CLIP = bds.CLIP


def rig_open_unsaved():
    """Blockbench เปิด spear-model ค้างไว้แบบยังไม่เซฟ? (ชื่อหน้าต่างขึ้นต้น ●)"""
    try:
        import ctypes
        from ctypes import wintypes
        titles = []
        cb_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def cb(h, _l):
            if ctypes.windll.user32.IsWindowVisible(h):
                buf = ctypes.create_unicode_buffer(512)
                ctypes.windll.user32.GetWindowTextW(h, buf, 512)
                titles.append(buf.value)
            return True
        ctypes.windll.user32.EnumWindows(cb_t(cb), 0)
        return any(t.startswith("●") and "spear-model" in t and "Blockbench" in t for t in titles)
    except Exception:
        return False


def norm(c):
    out = {"len": round(float(c.get("animation_length", 0) or 0), 4), "loop": c.get("loop")}
    for b, chs in (c.get("bones") or {}).items():
        for ch, v in chs.items():
            if not isinstance(v, dict) or not all(k.replace(".", "", 1).isdigit() for k in v):
                v = {"0.0": v}
            for t, val in v.items():
                if isinstance(val, dict):
                    val = (tuple(val.get("pre", [])), tuple(val.get("post", [])), val.get("lerp_mode"))
                elif isinstance(val, list):
                    val = tuple(round(x, 4) if isinstance(x, float) else x for x in val)
                out[(b, ch, round(float(t), 4))] = val
    return out


def replace_clip_text(text, key, new_clip):
    """แทนคลิปเดียวในไฟล์ (ไฟล์สกิลรวม — ไม่ dump ทั้งไฟล์ ส่วนอื่นต้องเหมือนเดิมทุกตัวอักษร)"""
    head = f"\t\t{json.dumps(key)}: "
    i = text.find(head)
    if i < 0 or text.find(head, i + 1) >= 0:
        raise SystemExit(f"✘ หา {key} ในไฟล์สกิลไม่เจอ/เจอซ้ำ")
    j = i + len(head)
    depth, ins, esc = 0, False, False
    for k in range(j, len(text)):
        c = text[k]
        if ins:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                ins = False
            continue
        if c == '"':
            ins = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[:j] + bbjson.dumps(new_clip, 2) + text[k + 1:]
    raise SystemExit(f"✘ {key}: วงเล็บไม่ครบ")


def main():
    clean_rig = "--rig" in sys.argv
    keep_head = "--keep-head-pos" in sys.argv
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = bds.WORK / "_backup" / f"spear-sync_{stamp}"
    bk.mkdir(parents=True, exist_ok=True)
    files = {k: bds.SPEAR_FILES[k] for k in ("move", "attack", "skill")}
    for p in list(files.values()) + [RIG]:
        if p.exists():
            shutil.copy2(p, bk / p.name)
    print(f"สำรอง -> {bk}")

    # ---- 1. rig -> คลิป ----
    rig = json.load(open(RIG, encoding="utf-8")) if RIG.exists() else {"animations": []}
    rig_clips, unfinished = {}, []
    for a in rig.get("animations", []):
        n = a["name"].replace(CLIP, "")
        if "Spear" not in n or bds.is_set2(n) or not a["name"].startswith(CLIP):
            continue
        c = bb_anim.clip_from_bb(a)
        # ท่าที่ยาว > 0 แต่มีคีย์แค่ที่ 0 วิ = ท่านิ่ง (น่าจะยังทำไม่เสร็จ) -> ไม่เอาเข้าแพ็ก เว้นแต่สั่ง --all
        times = [float(k["time"]) for an in (a.get("animators") or {}).values() for k in an.get("keyframes", [])]
        if float(a.get("length") or 0) > 0.05 and times and max(times) == 0 and "--all" not in sys.argv:
            unfinished.append(n)
            continue
        if not keep_head:
            bds.strip_head_pos(c)
        rig_clips[n] = c
    if unfinished:
        print(f"⚠ ยังไม่เอาเข้าแพ็ก (ใน rig มีคีย์แค่ที่ 0 วิ — ยังทำไม่เสร็จ?): {unfinished}  ใส่ --all ถ้าตั้งใจ")

    # ---- 2. แพ็ก: ตัด position หัว + เอาคลิปจาก rig ที่ต่างจริง ----
    changed, stripped = [], []
    for kind in ("move", "attack"):
        p = files[kind]
        data = jsonc.load(str(p))
        anims = data["animations"]
        dirty = False
        for k in list(anims):
            n = k.replace(CLIP, "")
            if "Spear" not in n:
                continue
            if not keep_head and bds.strip_head_pos(anims[k]):
                stripped.append(n)
                dirty = True
            if n in rig_clips and norm(rig_clips[n]) != norm(anims[k]):
                anims[k] = copy.deepcopy(rig_clips[n])
                changed.append(n)
                dirty = True
        for n, c in rig_clips.items():          # คลิปหอกใหม่ที่มีแต่ใน rig
            if bds.spear_file_kind(n) == kind and CLIP + n not in anims:
                anims[CLIP + n] = copy.deepcopy(c)
                changed.append(n + " (ใหม่)")
                dirty = True
        if dirty:
            bbjson.dump_file(p, data)
    p = files["skill"]
    text = p.read_text(encoding="utf-8")
    skills = json.loads(text)["animations"]
    for n in bds.SKILL_CLIPS:
        k = CLIP + n
        if k not in skills:
            continue
        cur = copy.deepcopy(skills[k])
        s = (not keep_head) and bds.strip_head_pos(cur)
        new = rig_clips.get(n)
        if new is not None and norm(new) != norm(cur):
            cur = copy.deepcopy(new)
            changed.append(n)
        elif s:
            stripped.append(n)
        else:
            continue
        text = replace_clip_text(text, k, cur)
    p.write_text(text, encoding="utf-8")
    json.loads(p.read_text(encoding="utf-8"))
    print(f"แพ็ก: เอาจาก rig {len(changed)} คลิป {changed}")
    print(f"แพ็ก: ตัด position ของ PHead {len(stripped)} คลิป")

    # ---- 3. ล้าง rig (ถ้าสั่ง) ----
    if clean_rig:
        if rig_open_unsaved():
            print("✘ ไม่ล้าง rig: Blockbench เปิด spear-model ค้างไว้แบบยังไม่เซฟ (●) — กดเซฟ ปิดแท็บ แล้วรันใหม่")
        else:
            keep, dropped, nkf = [], 0, 0
            for a in rig.get("animations", []):
                n = a["name"].replace(CLIP, "")
                if "Spear" in n and bds.is_set2(n):
                    dropped += 1
                    continue
                if "Spear" in n and not keep_head:
                    for an in (a.get("animators") or {}).values():
                        if an.get("name") == "PHead":
                            before = len(an.get("keyframes", []))
                            an["keyframes"] = [kf for kf in an.get("keyframes", []) if kf.get("channel") != "position"]
                            nkf += before - len(an["keyframes"])
                keep.append(a)
            rig["animations"] = keep
            RIG.write_text(json.dumps(rig, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"rig: ลบท่าชุด 2/ชัก-เก็บ/ตีชัก {dropped} ท่า / ลบคีย์ position ของ PHead {nkf} คีย์")

    # ---- 4. ความยาว state ตอนถือหอก = ความยาวคลิปจริง ----
    bds.log.clear()
    kmap = bds.katana_aliases()
    bds.patch_ac(kmap)

    # ---- 5. ท่าตี: เวลาเล่น/skip อยู่ในตาราง attack_timing.json (ผู้ใช้ตั้งเอง) — แค่เตือนถ้าคลิปยาวไม่ตรงตาราง ----
    import apply_attack_timing as aat
    table = json.loads(aat.TABLE.read_text(encoding="utf-8-sig"))
    warn, _err = aat.check_table(table)
    for w in warn:
        print("⚠ attack_timing.json:", w)


if __name__ == "__main__":
    main()
