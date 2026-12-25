# -*- coding: utf-8 -*-
r"""
bow_hurt.py — ถือธนูโดนตี = ท่าโดนตีของธนู (Damaged-first/Sec/third-Bow)  (23 ต.ค. 2026 21:00)
  ผู้ใช้: "2 ผูกเลย" (ท่าโดนตีธนูที่ทำไว้ใน Bow-Move-EpicFight.animation.json ยังไม่ได้ผูกเข้าเกม)
  เดิม: ธนูนับเป็นมือเปล่า (v.mb_global ไม่รวมธนู) -> hurt_1/2/3 เล่น mb.hurt_N_n (Damaged-*-Normal)
  ใหม่: แบบเดียวกับท่าเดิน/ยืนของธนู — mb.hurt_N_n น้ำหนัก (v.mb_w_n) * (1.0 - v.mb_hold_bow) / mb.hurt_N_bw น้ำหนัก (v.mb_w_n) * v.mb_hold_bow
        + v.mb_len ตอนเข้า state = ความยาวคลิปธนู (0.5 / 0.5 / 0.6)
  mb_player_body.ac.json สร้างโดย build_player.py แต่ห้ามรัน build_player.py กับแพ็กนี้ -> แก้ด้วยสคริปต์นี้ (รันซ้ำได้ ข้ามถ้าทำแล้ว)
  python tools/bow_hurt.py [แพ็ก]
"""
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402
import packpaths as _pp  # noqa: E402

WORK = TOOLS.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PACK = _pp.pack_path(Path(args[0])) if args else _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP = PACK / "RP"
CLIPS = {1: "Damaged-first-Bow", 2: "Damaged-Sec-Bow", 3: "Damaged-third-Bow"}


def clip_len(name):
    d = jsonc.load(str(RP / "animations/Bow-Move-EpicFight.animation.json"))
    return float(d["animations"][f"animation.player_Epic_Fight.{name}"]["animation_length"])


def main():
    bk = WORK / "_backup" / f"bow_hurt_{time.strftime('%Y%m%d-%H%M%S')}"
    done = []

    def save(p, old, new):
        if old == new:
            return
        dst = bk / p.resolve().relative_to(WORK)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
        p.write_bytes(new.encode("utf-8"))
        jsonc.load(str(p))
        done.append(p.name)
    # 1) ชื่อย่อ mb.hurt_N_bw ต่อจาก mb.hurt_N_n
    ep = RP / "entity/player.entity.json"
    old = ep.read_bytes().decode("utf-8")
    t = old
    nl = "\r\n" if "\r\n" in t else "\n"
    for n, clip in CLIPS.items():
        if f'"mb.hurt_{n}_bw"' in t:
            continue
        m = re.search(rf'^( *)"mb\.hurt_{n}_n": "[^"]*",[ \t]*$', t, re.M)
        if not m:
            raise SystemExit(f"✘ player.entity.json: หา mb.hurt_{n}_n ไม่เจอ")
        t = t[:m.end()] + nl + f'{m.group(1)}"mb.hurt_{n}_bw": "animation.player_Epic_Fight.{clip}",' + t[m.end():]
    save(ep, old, t)
    # 2) state hurt_N: แบ่งน้ำหนัก _n / _bw + ความยาว
    cp = RP / "animation_controllers/mb_player_body.ac.json"
    old = cp.read_bytes().decode("utf-8")
    t = old
    for n, clip in CLIPS.items():
        st = re.search(rf'\n( *)"hurt_{n}": \{{', t)
        if not st:
            raise SystemExit(f"✘ mb_player_body.ac.json: หา state hurt_{n} ไม่เจอ")
        end = t.find(f'\n{st.group(1)}}}', st.end())
        body = t[st.end():end]
        if f'"mb.hurt_{n}_bw"' not in body:
            m = re.search(rf'\n( *)\{{\s*\n( *)"mb\.hurt_{n}_n": "v\.mb_w_n"\s*\n *\}},', body)
            if not m:
                raise SystemExit(f"✘ hurt_{n}: หา mb.hurt_{n}_n ไม่เจอ")
            a, b = m.group(1), m.group(2)
            rep = (f'\n{a}{{\n{b}"mb.hurt_{n}_n": "(v.mb_w_n) * (1.0 - v.mb_hold_bow)"\n{a}}},'
                   f'\n{a}{{\n{b}"mb.hurt_{n}_bw": "(v.mb_w_n) * v.mb_hold_bow"\n{a}}},')
            body = body[:m.start()] + rep + body[m.end():]
        if "v.mb_hold_bow ?" not in body:
            m = re.search(r'"v\.mb_len = [^"]*\(v\.mb_global \? ', body)
            if not m:
                raise SystemExit(f"✘ hurt_{n}: หา v.mb_len ไม่เจอ")
            i = m.end() - len("(v.mb_global ? ")
            body = body[:i] + f"(v.mb_hold_bow ? {clip_len(clip):g} : " + body[i:]
            j = body.find(";", i)
            body = body[:j] + ")" + body[j:]
        t = t[:st.end()] + body + t[end:]
    save(cp, old, t)
    print(f"{PACK.name}: " + (", ".join(done) if done else "ครบแล้ว (ข้าม)") + (f" / สำรอง {bk}" if bk.exists() else ""))


if __name__ == "__main__":
    main()
