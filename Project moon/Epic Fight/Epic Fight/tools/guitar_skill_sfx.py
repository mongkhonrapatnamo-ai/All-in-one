# -*- coding: utf-8 -*-
r"""
guitar_skill_sfx.py — เสียงสกิลเคียวกีต้า (Guitasyckle) เรียงจากคลังเสียงของผู้ใช้ ให้กระแทกตรงจังหวะท่าแต่ละสกิล + เบสหนัก  (23 ต.ค. 2026)
  ผู้ใช้: "อยากได้เสียงเบสหนัก ๆ" + "ทำเสียงมาให้ฟังก่อนนะ แล้วค่อยทำในแอดออน" + "หาเสียงที่มันไว้ใช้สำหรับให้ตรงจังหวะสกิลแต่ละสกิลได้ไหม"
  คลัง = สำเนา Downloads\เคียวกีต้า\เคียวกีต้า -> weapons5 + prompt\เสียงเคียวกีต้า คลัง (สำเนา 23 ต.ค.)\ (Downloads ไม่แตะ)
  จังหวะ = skill_guitar.js CFG (วินาทีในคลิปท่า):
    สกิล 1 (1.45 วิ)  หมุนตัว 0.2-0.8 / ฟาด 0.7
    สกิล 2 (5.45 วิ)  ดีด 5 ครั้ง 0.35 1.35 2.35 3.35 4.35 (ครั้งสุดท้ายหนักสุด)
    สกิล 3 (4.45 วิ)  คลื่นเสียง 4 ครั้ง 0.35 1.35 2.35 3.35 (ครั้งสุดท้ายระเบิด)
  แต่ละเสียงในตาราง: (เวลาในท่า, ไฟล์, dB, ยาว, เฟดออก) — วางให้ "จุดกระแทก" ของไฟล์ (หาอัตโนมัติ) ตรงเวลาในท่า
  ผสม -> แยกย่าน 200 Hz ดันเบส + ขับ tanh (แบบ guitar_bass_preview "เบสหนัก") -> พีค -1 dB -> .ogg + รูปเส้นเวลา
  python tools/guitar_skill_sfx.py
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
WORK = Path(__file__).resolve().parent.parent
LIB = WORK / "weapons5 + prompt" / "เสียงเคียวกีต้า คลัง (สำเนา 23 ต.ค.)"
OUT = WORK / "weapons5 + prompt" / "เสียงเคียวกีต้า ตามจังหวะสกิล (ตัวอย่าง 23 ต.ค.)"
SR = 44100
FONT = "C:/Windows/Fonts/tahoma.ttf"

SUB = "11325622-mega-bass-sub-drop-effect-240472.mp3"
RISER = "audiopapkin-riser-hit-sfx-127-508586.mp3"
SLASH_D = "daviddumaisaudio-sword-slash-with-a-designed-impact-185434.mp3"
SLASH_S = "daviddumaisaudio-sword-slash-with-metal-shield-impact-185433.mp3"
SLASH_M = "daviddumaisaudio-sword-slash-with-metallic-impact-185435.mp3"
BASSDROP = "freesound_community-bass-dropmp3-14596.mp3"
BOOM = "universfield-impact-cinematic-boom-03-567239.mp3"
CH1 = "ดีด/freesound_community-guitar-chord-1-93562.mp3"
CH2 = "ดีด/freesound_community-guitar-chord-2-78925.mp3"
EM = ["ดีด/zs3/sound_garage-em-guitar-chord-strum-3-309533.mp3", "ดีด/zs3/sound_garage-em-guitar-chord-strum-4-309537.mp3",
      "ดีด/zs3/sound_garage-em-guitar-chord-strum-6-309538.mp3"]
SLICE = "สกิลสาม/dragon-studio-sword-slice-2-393845.mp3"
EXPL = "สกิลสาม/freesound_community-explosion-drop-6879.mp3"
SYNTH = "สกิลสาม/freesound_community-synth-bass-drop-impact-14706.mp3"
# จุดกระแทกของไฟล์ (วางให้ตรงจังหวะท่า): ค่าตั้งต้น "first" = จังหวะแรกที่ดังขึ้นแรง (ฟัน / คอร์ด / ซับ / บูม / ระเบิด)
#   "max" + เวลา = จุดที่ดังขึ้นแรงสุดแถวเวลานั้น (ไฟล์ที่มีหลายจังหวะ) / "peak" = จุดดังสุดของไฟล์ (เสียงวืดที่ค่อย ๆ ดังขึ้น)
HIT_MODE = {RISER: ("max", 3.39), SLASH_D: ("max", 0.3), SLICE: ("peak", None)}

STRUM2 = [0.35, 1.35, 2.35, 3.35, 4.35]
WAVE3 = [0.35, 1.35, 2.35, 3.35]
SKILLS = {
    # ชื่อ: (ความยาวท่า, เหตุการณ์ในท่า [(เวลา, ป้าย)], เสียง [(เวลา, ไฟล์, dB, ยาว, เฟด)])
    "สกิล1 ริฟฟ์วงโค้ง": (1.45, [(0.2, "เริ่มหมุน"), (0.7, "ฟาด")], [
        (0.70, RISER, -6, 1.4, 0.9),          # เสียงไต่ขึ้นตอนหมุนตัว -> กระแทกตรงฟาด
        (0.70, SLASH_M, -4, 1.2, 0.6),        # ฟันเคียว
        (0.70, EM[0], -6, 1.6, 0.9),          # คอร์ดกีตาร์ตอนฟาด
        (0.70, SUB, 0, 1.3, 0.5),             # ซับกระแทก
        (0.70, BOOM, -2, 2.2, 1.2),           # บูมหาง
    ]),
    # (23 ต.ค. 20:00) ผู้ใช้: "สกิล 2 เอาเสียงที่เป็นจังหวะสุดท้ายดีกว่า ส่วนเสียงที่เป็นจังหวะ 1 - 4 ก็เป็นเสียงจังหวะ 5 แต่หนักลงมาหน่อย"
    #   -> ดีด 1-4 = ชุดเดียวกับดีด 5 (คอร์ดใหญ่ + เบสดรอป + บูม + ซับ) เบาลง (คอร์ด -2 dB / เบส -4 dB) หางสั้นจบก่อนดีดถัดไป
    "สกิล2 เบสกระแทก": (5.45, [(t, f"ดีด {i + 1}") for i, t in enumerate(STRUM2)], [
        *[(t, CH2, -4, 0.95, 0.4) for t in STRUM2[:4]],
        *[(t, BASSDROP, -4, 0.95, 0.4) for t in STRUM2[:4]],
        *[(t, BOOM, -6, 0.95, 0.4) for t in STRUM2[:4]],
        *[(t, SUB, -4, 0.95, 0.4) for t in STRUM2[:4]],
        (4.35, CH2, -2, 2.6, 1.6),            # ครั้งสุดท้าย: คอร์ดใหญ่ + เบสดรอป + บูม
        (4.35, BASSDROP, 0, 2.6, 1.4),
        (4.35, BOOM, -2, 2.6, 1.4),
        (4.35, SUB, 0, 1.3, 0.5),
    ]),
    "สกิล3 คลื่นเสียง": (4.45, [(t, f"คลื่น {i + 1}") for i, t in enumerate(WAVE3)], [
        *[(t, SLICE, -5, 0.9, 0.4) for t in WAVE3],
        *[(t, (CH1 if i % 2 == 0 else CH2), -4, 0.95, 0.4) for i, t in enumerate(WAVE3[:3])],
        *[(t, SYNTH, -2, 0.95, 0.35) for t in WAVE3[:3]],
        (3.35, CH1, -3, 2.6, 1.6),            # คลื่นสุดท้าย: ระเบิด
        (3.35, EXPL, 0, 2.8, 1.4),
        (3.35, BOOM, -3, 2.6, 1.4),
    ]),
}
LOW, DRIVE, HIGH = 6, 0.8, -3        # = guitar_bass_preview "เบสหนัก"


def load(name):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(LIB / name), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    return x / (np.abs(x).max() + 1e-9)          # พีค 1 ทุกไฟล์ แล้วค่อยใส่ dB ในตาราง


def hit_time(x, near=None, mode="max"):
    """จุดกระแทก: max = เฟรมที่ความดัง (dB) กระโดดขึ้นมากสุด / first = เฟรมแรกที่กระโดด >= ครึ่งของมากสุด (ถ้ามี near = หาใกล้ ๆ ±0.25 วิ)"""
    hop = 128
    m = np.abs(x).max(1)
    n = len(m) // hop
    env = 20 * np.log10(np.sqrt(np.mean(m[:n * hop].reshape(n, hop) ** 2, 1)) + 1e-9)
    jump = np.diff(env, prepend=env[0])
    jump[env < env.max() - 20] = 0
    if near is not None:
        lo, hi = int((near - 0.25) * SR / hop), int((near + 0.25) * SR / hop)
        mask = np.zeros_like(jump)
        mask[max(lo, 0):hi] = 1
        jump = jump * mask
    if mode == "first":
        return float(np.argmax(jump >= 0.5 * jump.max())) * hop / SR
    if mode == "peak":
        return float(np.argmax(env)) * hop / SR
    return float(np.argmax(jump)) * hop / SR


def place(mix, x, t_hit_target, t_hit_src, length, fade, gain_db):
    start = int(round((t_hit_target - t_hit_src) * SR))
    seg_from = max(0, -start)
    seg = x[seg_from:int((t_hit_src + length) * SR)].copy()          # จากจุดเริ่ม (หรือเท่าที่ล้นหน้าท่า) ถึงหลังกระแทก length วิ
    fl = min(int(fade * SR), len(seg))
    if fl:
        seg[-fl:] *= np.linspace(1, 0, fl)[:, None]
    seg *= 10 ** (gain_db / 20)
    s = max(0, start)
    need = s + len(seg)
    if need > len(mix):
        mix = np.vstack([mix, np.zeros((need - len(mix), 2))])
    mix[s:need] += seg
    return mix


def ff(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(r.stderr[-600:])


def peak_db(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8")
    return float(next(ln for ln in r.stderr.splitlines() if "max_volume" in ln).split(":")[1].split()[0])


def bass(src, dst):
    ch = (f"[0:a]asplit=2[x][y];[y]anullsink;[x]acrossover=split=200:order=4th[lo][hi];"
          f"[lo]volume={LOW}dB,asoftclip=type=tanh:threshold={DRIVE},lowpass=f=700[l2];[hi]volume={HIGH}dB[h2];"
          "[l2][h2]amix=inputs=2:normalize=0,acompressor=threshold=-22dB:ratio=3:attack=10:release=180:makeup=1.5[o]")
    tmp = dst.with_suffix(".tmp.wav")
    ff(["-i", str(src), "-filter_complex", ch, "-map", "[o]", "-ar", str(SR), str(tmp)])
    g = -1.0 - peak_db(tmp)
    ff(["-i", str(tmp), "-af", f"volume={g:.2f}dB,alimiter=limit=0.89:attack=5:release=60:level=disabled", "-ar", str(SR),
        "-c:a", "libvorbis", "-q:a", "6", str(dst)])
    tmp.unlink()


def timeline(rows, path):
    W, H = 1400, 230
    img = Image.new("RGB", (W, H * len(rows)), (246, 246, 242))
    dr = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 15)
    for r, (name, length, events, x) in enumerate(rows):
        y0 = r * H
        dur = len(x) / SR
        sc = (W - 60) / max(dur, length)
        m = np.abs(x).max(1)
        hop = max(1, int(SR / sc))
        n = len(m) // hop
        env = m[:n * hop].reshape(n, hop).max(1)
        mid = y0 + 120
        for i, v in enumerate(env):
            dr.line([(40 + i, mid - v * 70), (40 + i, mid + v * 70)], fill=(70, 90, 150))
        dr.rectangle([40, y0 + 42, 40 + length * sc, y0 + 46], fill=(120, 180, 120))
        for t, lab in events:
            xx = 40 + t * sc
            dr.line([(xx, y0 + 40), (xx, y0 + 200)], fill=(220, 60, 60), width=2)
            dr.text((xx + 3, y0 + 202), f"{lab} {t:g}", fill=(200, 40, 40), font=f)
        for s in range(int(max(dur, length)) + 1):
            dr.text((40 + s * sc - 4, y0 + 24), f"{s}s", fill=(90, 90, 90), font=f)
        dr.text((8, y0 + 4), f"{name} — ท่ายาว {length:g} วิ (แถบเขียว) / เสียงยาว {dur:.2f} วิ / เส้นแดง = จังหวะในท่า", fill=(20, 20, 20), font=f)
    img.save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cache, rows = {}, []
    for name, (length, events, layers) in SKILLS.items():
        mix = np.zeros((int(length * SR), 2))
        for t, fn, db, ln, fade in layers:
            if fn not in cache:
                x = load(fn)
                mode, near = HIT_MODE.get(fn, ("first", None))
                cache[fn] = (x, hit_time(x, near, mode))
            x, h = cache[fn]
            mix = place(mix, x, t, h, ln, fade, db)
        mix = mix / (np.abs(mix).max() + 1e-9) * 0.7
        raw = OUT / f"_{name}.wav"
        p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-",
                            "-c:a", "pcm_s16le", str(raw)], input=mix.astype(np.float64).tobytes(), capture_output=True)
        if p.returncode:
            raise SystemExit(p.stderr.decode()[-400:])
        dst = OUT / f"{name}.ogg"
        bass(raw, dst)
        raw.unlink()
        rows.append((name, length, events, mix))
        print(f"{name}: {len(layers)} เสียง / ยาว {len(mix) / SR:.2f} วิ -> {dst.name}")
    for fn, (_x, h) in sorted(cache.items()):
        print(f"   จุดกระแทก {h:5.2f} วิ  {fn}")
    timeline(rows, OUT / "เส้นเวลา - เสียงตรงจังหวะสกิล.png")
    # ของผู้ใช้ s1.ogg: เลื่อนให้กระแทกแรก (~0.17 ในไฟล์) ตรงฟาด 0.7
    s1 = load("สกิลหนึ่ง/ตัดเสร็จแล้ว/s1.ogg")
    h = hit_time(s1, None, "first")
    pad = np.zeros((int((0.7 - h) * SR), 2))
    mix = np.vstack([pad, s1]) * 0.7
    raw = OUT / "_s1.wav"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s16le", str(raw)], input=mix.tobytes(), capture_output=True, check=True)
    bass(raw, OUT / "สกิล1 (s1 ของผู้ใช้ เลื่อนให้ฟาดตรง 0.7).ogg")
    raw.unlink()
    print(f"s1 ของผู้ใช้: กระแทกที่ {h:.2f} -> เลื่อน +{0.7 - h:.2f} วิ")
    print("->", OUT)


if __name__ == "__main__":
    main()
