# -*- coding: utf-8 -*-
"""
bow_anim_template.py — ท่าธนูชุดใหม่ของผู้ใช้ (rig sci-fi-bow-body.bbmodel) -> ลงท่าง้างที่เหลือ + Save ท่าทั้ง rig ลงไฟล์ท่าของแพ็ก  (23 ต.ค. 2026 08:40)
  ผู้ใช้: "...ผมได้ทำการเปลี่ยนแก้โมเดลนิดหน่อยด้วย แล้วส่วนอนิเมชั่นก็จะให้เอาต้นฉบับใหม่..." +
        "ก็อนิเมชั่นผมทำต้นแบบอันแรกไว้ในอนิเมชั่นการยิงธรรมดาแล้ว แล้วก็ท่าจบยิงธรรมดาด้วย" + "เอาลงแอดออนทั้งหมด ... ถ้ามีคำถามก็ทำตามที่แนะนำที่สุด"
  ต้นแบบ = Bow-Aim (ยิงธรรมดา: เริ่มง้าง 0.4 -> ง้างสุด 0.75) + Bow-Aim-End (ท่าจบ) — ชิ้นธนูขยับแบบใหม่ (riser เลื่อน / ปลายพับ / ประดับ / สาย)
  1) ต้นแบบ: คู่กลุ่มบน-ล่าง (กระจกจาก scifi_bow_install.mirror_side) ฝั่งไหนขยับแต่อีกฝั่งนิ่ง -> เติมคีย์กระจก (End: bow_up_string)
  2) ท่าง้างอื่น: คีย์ทุกกลุ่มของธนู (bow_hand ลงไป ยกเว้นลูกธนู) = ต้นแบบ เลื่อนเวลาให้ช่วงง้าง 0.4..0.75 -> ช่วงง้างของท่านั้น 0.25..0.6
     (= แบบที่ผู้ใช้ทำ Bow-Aim-Walk เอง: คีย์ต้นแบบ -0.15 วิ) / สกิล: ค้างง้างสุดถึงวิที่ปล่อย แล้วกลับท่าพักของต้นแบบ
     ลูกธนู: ท่าเล็ง (เดิน / ย่อ / ย่อเดิน) = ของต้นแบบ / สกิล = ของท่าเดิม (โผล่-หายตามจังหวะสกิล)
  3) Save ท่าทั้ง rig ลงไฟล์ท่าของแพ็ก (แบบ Save All Animations ของ Blockbench: bb_anim.clip_from_bb) — ท่าในไฟล์ที่ไม่มีใน rig คงไว้
  python tools/bow_anim_template.py [--dry]      (สำรองก่อนแก้ใน _backup/bow_anim_<เวลา>)
"""
import copy
import json
import re
import shutil
import sys
import time
import uuid
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import bb_anim  # noqa: E402
import scifi_bow_install as sbi  # noqa: E402

WORK = TOOLS.parent
RIG = sbi.RIG
SRC = sbi.SRC
CLIP = "animation.player_Epic_Fight."
TEMPLATE, TEMPLATE_END = "Bow-Aim", "Bow-Aim-End"
# ท่า: (เริ่มง้าง, ง้างสุด, ค้างถึง, ปล่อย, ลูกธนูจากต้นแบบ)
TARGETS = {
    "Bow-Aim-Walk": (0.25, 0.6, None, None, True),
    "Bow-Aim-Crouch": (0.25, 0.6, None, None, True),
    "Bow-Aim-Crouch-Walk": (0.25, 0.6, None, None, True),
    "Skill-Bow-1": (0.25, 0.6, 0.65, 0.7, False),
    "Skill-Bow-2": (0.25, 0.6, 1.0, 1.05, False),
}
SKIP = {"Bow-Aim2"}      # (08:45) ผู้ใช้: "Bow-Aim2 ไม่เกี่ยวนะ แค่ทำออกแบบเฉย ๆ" -> อยู่ใน rig ได้ แต่ไม่ลงไฟล์ท่าของแพ็ก
BACKUP = WORK / "_backup" / f"bow_anim_{time.strftime('%Y%m%d-%H%M%S')}"
SC = r'(?:[-0-9.eE+]+|"[^"\n]*"|true|false|null)'


def say(m):
    print(m)


def backup(p):
    dst = BACKUP / Path(p).resolve().relative_to(WORK)
    if Path(p).exists() and not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def bow_groups(d):
    """uuid กลุ่มของธนู: bow_hand + ลูกหลาน ยกเว้นกิ่งลูกธนู"""
    G = {g["uuid"]: g for g in d["groups"]}
    gnode, _ = sbi.outline(d)
    hand = next(u for u, g in G.items() if g["name"] == sbi.HAND)
    arrow = next(u for u, g in G.items() if g["name"] == sbi.ARROW)
    gs = set(sbi.subtree(gnode[hand][0])[0]) - set(sbi.subtree(gnode[arrow][0])[0])
    return gs, arrow, G


def anim(d, name):
    return next(a for a in d["animations"] if a["name"] == CLIP + name)


def window_of(a, G):
    """ช่วงง้างของต้นแบบ: เริ่ม = คีย์ bow_hand ที่หมุน z ~67.5 (มือหงายรับธนู) / สุด = ความยาวท่า"""
    hand = next(u for u, g in G.items() if g["name"] == sbi.HAND)
    ks = [k for k in a["animators"][hand]["keyframes"] if k["channel"] == "rotation" and abs((fnum(k["data_points"][0].get("z")) or 0) - 67.5) < 1]
    if len(ks) != 1:
        raise SystemExit(f"✘ {a['name']}: หาเวลาเริ่มง้างจาก bow_hand (z 67.5) ไม่เจอ")
    return float(ks[0]["time"]), float(a["length"])


def mapper(ts, tf, ws, wf):
    def f(t):
        t = float(t)
        if t <= ts:
            return round(t * ws / ts, 4) if ts > 0 else 0.0
        return round(ws + (t - ts) * (wf - ws) / (tf - ts), 4)
    return f


def kf_copy(k, t):
    n = copy.deepcopy(k)
    n["time"] = t
    n["uuid"] = str(uuid.uuid4())
    return n


def mapped_animator(src, f, hold=None, release=None):
    """animator ของต้นแบบ -> เวลาใหม่ (+ ค้างค่าสุดท้ายถึง hold / กลับค่าแรกที่ release)"""
    out = copy.deepcopy(src)
    kfs = src.get("keyframes", [])
    out["keyframes"] = [kf_copy(k, f(k["time"])) for k in kfs]
    for ch in sorted({k["channel"] for k in kfs}):
        ck = sorted((k for k in kfs if k["channel"] == ch), key=lambda k: float(k["time"]))
        if hold is not None:
            out["keyframes"].append(kf_copy(ck[-1], hold))
        if release is not None:
            out["keyframes"].append(kf_copy(ck[0], release))
    return out


def nonzero(an, ch):
    return any(any(abs(fnum(dp.get(a, 0)) or 0) > 1e-6 for a in "xyz") for k in (an or {}).get("keyframes", []) if k["channel"] == ch
               for dp in k["data_points"])


def mirror_fill(d, a, pairs, G):
    """คู่ต้นแบบ-อีกฝั่ง: ช่องที่ฝั่งหนึ่งขยับ อีกฝั่งนิ่ง/ไม่มีคีย์ -> คีย์กระจก (หมุน (-x, y, -z) / เลื่อน (x, -y, z) แกน Blockbench)"""
    sign = {"rotation": (-1, 1, -1), "position": (1, -1, 1)}
    done = []
    for t, u in list(pairs.items()) + [(u, t) for t, u in pairs.items()]:
        st, su = a["animators"].get(t), a["animators"].get(u)
        for ch, sg in sign.items():
            if nonzero(st, ch) and not nonzero(su, ch):
                if su is None:
                    su = a["animators"][u] = {"name": G[u]["name"], "type": "bone", "rotation_global": False,
                                              "quaternion_interpolation": False, "keyframes": []}
                su["keyframes"] = [k for k in su.get("keyframes", []) if k["channel"] != ch]
                for k in st["keyframes"]:
                    if k["channel"] != ch:
                        continue
                    n = kf_copy(k, k["time"])
                    for dp in n["data_points"]:
                        for i, ax in enumerate("xyz"):
                            v = fnum(dp.get(ax, 0))
                            if v is None:
                                raise SystemExit(f"✘ {a['name']} {G[t]['name']}: คีย์เป็นสูตร — กระจกเองไม่ได้")
                            dp[ax] = str(round(v * sg[i], 4) + 0.0)
                    su["keyframes"].append(n)
                done.append(f"{G[u]['name']}.{ch}")
    return done


def bb_dump(obj):
    """JSON แบบไฟล์ท่าของ Blockbench: tab / array ตัวเลขบรรทัดเดียว / {pre, post} บรรทัดเดียว"""
    t = json.dumps(obj, ensure_ascii=False, indent="\t")
    t = re.sub(r"\[\s*(" + SC + r"(?:,\s*" + SC + r")*)\s*\]", lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]", t)
    item = r'"(?:pre|post|lerp_mode)": (?:\[[^\[\]\n]*\]|"[^"\n]*")'
    return re.sub(r"\{\s*(" + item + r"(?:,\s*" + item + r")*)\s*\}", lambda m: "{" + re.sub(r",\s*\n\s*", ", ", m.group(1)) + "}", t) + "\n"


def export(d):
    """Save All Animations: ท่าทุกท่าใน rig -> ไฟล์ตาม path (เทียบโฟลเดอร์ rig) / bones จาก bb_anim.clip_from_bb"""
    files = {}
    for a in d["animations"]:
        if not a.get("path") or a["name"].replace(CLIP, "") in SKIP:
            continue
        if any(v.get("type") == "effect" and v.get("keyframes") for v in (a.get("animators") or {}).values()):
            raise SystemExit(f"✘ {a['name']}: มีคีย์เสียง/particle ใน rig — ยังไม่รองรับ")
        files.setdefault(a["path"], []).append(a)
    out = {}
    for rel, anims in files.items():
        p = (RIG.parent / rel)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"format_version": "1.8.0", "animations": {}}
        for a in anims:
            c = bb_anim.clip_from_bb(a)
            old = data["animations"].get(a["name"], {})
            e = {}
            if "loop" in c:
                e["loop"] = c["loop"]
            if c.get("animation_length"):
                e["animation_length"] = c["animation_length"]
            if a.get("anim_time_update"):
                e["anim_time_update"] = a["anim_time_update"]
            if a.get("override"):
                e["override_previous_animation"] = True
            for k in ("blend_weight", "start_delay", "loop_delay"):
                if a.get(k) not in (None, ""):
                    e[k] = fnum(a[k]) if fnum(a[k]) is not None else a[k]
            e["bones"] = c["bones"]
            for k in ("sound_effects", "particle_effects", "timeline"):
                if k in old:
                    e[k] = old[k]
            data["animations"][a["name"]] = e
        out[p] = bb_dump(data)
    return out


def main():
    dry = "--dry" in sys.argv
    mt = RIG.stat().st_mtime_ns
    d = json.loads(RIG.read_text(encoding="utf-8"))
    gs, arrow, G = bow_groups(d)
    tmp = copy.deepcopy(d)
    sbi.say = lambda m: None
    sbi.mirror_side(tmp)
    pairs = dict(sbi.LAST_PAIRS)
    notes = []
    # 1) ต้นแบบ: เติมกระจก
    for n in (TEMPLATE, TEMPLATE_END):
        fill = mirror_fill(d, anim(d, n), pairs, G)
        if fill:
            notes.append(f"{n}: เติมกระจก {', '.join(fill)}")
    # 2) ท่าง้างอื่น
    tp = anim(d, TEMPLATE)
    ts, tf = window_of(tp, G)
    for n, (ws, wf, hold, release, use_arrow) in TARGETS.items():
        a = anim(d, n)
        f = mapper(ts, tf, ws, wf)
        names = {G[u]["name"] for u in gs}
        drop = [u for u, an in a["animators"].items()
                if u in gs or (u not in G and str(an.get("name", "")).startswith("bow") and an.get("name") != sbi.ARROW)]
        for u in drop:
            del a["animators"][u]
        for u, src in tp["animators"].items():
            if u in gs:
                a["animators"][u] = mapped_animator(src, f, hold, release)
        if use_arrow and arrow in tp["animators"]:
            a["animators"][arrow] = mapped_animator(tp["animators"][arrow], f)
        if hold is None and abs(float(a["length"]) - wf) > 1e-6:
            raise SystemExit(f"✘ {n}: ยาว {a['length']} ไม่เท่าง้างสุด {wf}")
        notes.append(f"{n}: ชิ้นธนู {len([u for u in tp['animators'] if u in gs])} กลุ่มจากต้นแบบ (เวลา {ts:g}..{tf:g} -> {ws:g}..{wf:g}"
                     + (f" / ค้างถึง {hold:g} ปล่อย {release:g}" if hold else "") + (" / ลูกธนูตามต้นแบบ" if use_arrow else " / ลูกธนูเดิม")
                     + f" / ลบคีย์เก่า {len(drop)} กลุ่ม)")
        del names
    # 3) Save ท่าลงแพ็ก
    files = export(d)
    for p, text in files.items():
        json.loads(text)
    for m in notes:
        say("  " + m)
    if dry:
        for p, text in files.items():
            say(f"  (dry) จะเขียน {p.name} ({len(json.loads(text)['animations'])} ท่า)")
        say("เสร็จ (dry)")
        return
    if RIG.stat().st_mtime_ns != mt:
        raise SystemExit("✘ rig ถูก Save ใหม่ระหว่างรัน — ไม่เขียน รันใหม่")
    backup(RIG)
    RIG.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    for p, text in files.items():
        old = p.read_text(encoding="utf-8") if p.exists() else None
        if old != text:
            backup(p)
            p.write_text(text, encoding="utf-8", newline="\n")
            say(f"  เขียน {p.relative_to(WORK)} ({len(json.loads(text)['animations'])} ท่า)")
    say(f"สำรอง: {BACKUP}\nเสร็จ")


if __name__ == "__main__":
    main()
