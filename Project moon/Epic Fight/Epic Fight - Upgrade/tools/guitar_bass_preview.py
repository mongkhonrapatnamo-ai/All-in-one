# เสียงเคียวกีต้า -> เบสหนัก (ตัวอย่างให้ผู้ใช้ฟังก่อน ยังไม่ใส่แอดออน) — 23 ต.ค. 2026
#   ผู้ใช้: "เสียงอยากให้ไปปรับแก้เสียงที่มีได้ไหม อยากได้เสียงเบสหนัก ๆ" + "ทำเสียงมาให้ฟังก่อนนะ แล้วค่อยทำในแอดออน"
#   ต้นทาง (Downloads อ่านอย่างเดียว) -> สำเนาที่ <OUT>/ต้นฉบับ -> 2 แบบ
#   s1-s3 ดังเต็มเพดาน (พีค 0 dB) อยู่แล้ว -> บูสต์เบสเฉย ๆ โดน limiter กดกลับ -> แยกย่าน 200 Hz:
#     ย่านต่ำ: ดัน + ขับให้แตกนุ่ม (tanh) = เพิ่มฮาร์โมนิกเบส (ได้ยินบนลำโพงมือถือ/โน้ตบุ๊กที่เล่นซับไม่ถึง) / ย่านสูง: ลดลงนิด
#     เบสหนักมาก: + ชั้นเบสคู่แปดต่ำ (pitch -12 ครึ่งเสียง ตัด > 150 Hz)
#   ปิดท้าย compressor -> limiter -1 dB (ไม่แตก)
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path(r"C:\Users\Admin\Downloads\เคียวกีต้า\เคียวกีต้า")
OUT = Path(r"E:\Project moon\Epic Fight\Epic Fight - Upgrade\weapons5 + prompt\เสียงเคียวกีต้า เบสหนัก (ตัวอย่าง 23 ต.ค.)")
FILES = {
    "s1 สกิล1": SRC / "สกิลหนึ่ง/ตัดเสร็จแล้ว/s1.ogg",
    "s2 สกิล2": SRC / "สกิลสอง/เสร็จแล้ว/s2.ogg",
    "s3 สกิล3": SRC / "สกิลสาม/เสร็จแล้ว/s3.ogg",
    "zs2 ดีด": SRC / "ดีด/zs2.ogg",
    "zs3 ดีด": SRC / "ดีด/zs3/zs3.mp3",
}
DYN = "acompressor=threshold=-22dB:ratio=3:attack=10:release=180:makeup=1.5,alimiter=limit=0.89:attack=5:release=60:level=disabled"


def chain(low_gain, drive, hi_gain, sub, pre):
    """pre = เกนก่อนเข้า (ให้พีคต้นทาง -6 dB ทุกไฟล์ = ความแรงของการขับเท่ากัน)"""
    s = (f"[0:a]volume={pre:.2f}dB,asplit=2[x][y];[x]acrossover=split=200:order=4th[lo][hi];"
         f"[lo]volume={low_gain}dB,asoftclip=type=tanh:threshold={drive},lowpass=f=700[l2];"
         f"[hi]volume={hi_gain}dB[h2];")
    if sub:
        s += (f"[y]rubberband=pitch=0.5:transients=crisp,lowpass=f=150,lowpass=f=150,volume={sub}dB[s];"
              f"[l2][h2][s]amix=inputs=3:normalize=0,{DYN}[o]")
    else:
        s += f"[y]anullsink;[l2][h2]amix=inputs=2:normalize=0,{DYN}[o]"
    return s


CHAINS = {   # (เกนเบส dB, จุดเริ่มขับ tanh, เกนย่านสูง dB, ชั้นคู่แปดต่ำ dB)
    "เบสหนัก": (6, 0.8, -3, None),
    "เบสหนักมาก": (9, 0.65, -4, 2),
}
PEAK = -1.0      # พีคไฟล์ผล (dBFS) — ดังเท่า ๆ ต้นฉบับ (ต้นฉบับ s1-s3 พีค 0)
BANDS = {"ซับ<80": "lowpass=f=80,lowpass=f=80,", "เบส80-250": "highpass=f=80,lowpass=f=250,lowpass=f=250,",
         "กลาง": "highpass=f=250,lowpass=f=2000,", "สูง>2k": "highpass=f=2000,highpass=f=2000,"}


def run(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(r.stderr[-800:])


def vd(p, af=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", af + "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8")
    g = {k: float(v.split()[0]) for k, v in (ln.split("] ", 1)[1].split(": ") for ln in r.stderr.splitlines() if "_volume:" in ln)}
    return g["mean_volume"], g["max_volume"]


def bands(p):
    return {k: vd(p, af)[0] for k, af in BANDS.items()}


for old in OUT.glob("*.ogg"):
    old.unlink()
(OUT / "ต้นฉบับ").mkdir(parents=True, exist_ok=True)
for name, src in FILES.items():
    orig = OUT / "ต้นฉบับ" / f"{name}{src.suffix}"
    shutil.copy2(src, orig)
    b0 = bands(orig)
    m0, x0 = vd(orig)
    print(f"{name:10s} ต้นฉบับ     ดัง {m0:6.1f} พีค {x0:5.1f} | " + " ".join(f"{k} {v:6.1f}" for k, v in b0.items()))
    for label, prm in CHAINS.items():
        dst = OUT / f"{name} {label}.ogg"
        tmp = OUT / f"_tmp_{name}.wav"
        run(["-i", str(orig), "-filter_complex", chain(*prm, pre=-6 - x0), "-map", "[o]", "-ar", "44100", str(tmp)])
        mt, xt = vd(tmp)
        gain = max(PEAK - xt, min(m0 - mt, PEAK - xt + 4))     # ดังเฉลี่ยไม่น้อยกว่าต้นฉบับ (ให้ limiter กดพีคเพิ่มได้ไม่เกิน 4 dB)
        run(["-i", str(tmp), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:attack=5:release=60:level=disabled",
             "-ar", "44100", "-c:a", "libvorbis", "-q:a", "6", str(dst)])
        tmp.unlink()
        b1 = bands(dst)
        m1, x1 = vd(dst)
        print(f"{name:10s} {label:11s} ดัง {m1:6.1f} พีค {x1:5.1f} | " + " ".join(f"{k} {b1[k] - b0[k]:+5.1f}" for k in b0))
print("->", OUT)
