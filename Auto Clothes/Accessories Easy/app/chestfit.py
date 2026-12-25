r"""
chestfit.py — 🍒 ช่องโมเดลอก (แยกไว้ใส่โมเดลอก) + ทำให้ accessories / เกราะ / สกิน "ฟิกกับอก" ทั้งหมด
================================================================
ผู้ใช้ขอ (17 พ.ย. 2026): accessories ชอบทับกับอก / เกราะบางทีไม่ฟิกกับอก / อยากมีพื้นที่แยกไว้ใส่โมเดลอก
  ใส่โมเดลอกที่เดียว แล้วทุกอย่างฟิกตามอกเอง / สกินใส่ได้มากกว่า 128 ถึง 4096 และฟิกตามอกด้วย

  [1] ช่องโมเดลอก: <โฟลเดอร์โมเดล>/chest_model/ = ไฟล์โมเดล 1 ไฟล์ (.bbmodel หรือ .geo.json) + chest_model.json (ตั้งค่า)
        - ทุกชิ้นใช้ "สกินผู้เล่น" เสมอ (รูปที่ฝังในไฟล์ไม่ใช้ — UV ในไฟล์ = ตำแหน่งบนสกิน)
          โปรเจกต์ Blockbench ขนาด UV เท่าไหร่ก็ได้ (64 / 128 / ... / 4096) -> แปลงเป็นหน่วย 64 ให้เอง
          เกมอ่าน UV เป็นสัดส่วนของรูป -> สกินจริง 64/128 และสกิน HD ในตู้ 256-4096 ใช้ UV ชุดเดียวกันได้หมด
        - ตัวผู้เล่นเป็นคนวาด (ไม่ใช่ attachable) -> ไม่ติดปัญหา "attachable ตาม bone ของ geometry อื่นไม่ได้"
        - ลาย: สกินจริง / สกิน HD ในตู้ / ชุดแบบสกิน / เกราะของเกม (พองออกเท่าแผ่นเกราะ) — ใช้ระบบเดิมของ armorfollow.py
  [2] Field: แผนที่ "อกนูนพ้นหน้าลำตัว (z = -2) กี่หน่วย" ที่ตำแหน่ง (x, y) บนหน้าลำตัว
  [3] wrap(): ชิ้นที่มีรูปของไอเทม / ชุดในตู้ ที่อยู่ตรงหน้าอก -> ดันออกไปอยู่บนผิวอก (ระยะห่างจากตัวเท่าเดิม + gap)
        - ลูกบาศก์ที่โดน -> แปลงเป็น mesh แบ่งตาราง (งอตามอกได้) ลาย UV ตามกติกาของ Blockbench/Bedrock
          (ตรวจจากโค้ด Blockbench เอง: mapAutoUV / compileCube / box UV — 17 พ.ย. 2026)
        - mesh -> แบ่งหน้าในเขตอกให้ละเอียดขึ้นเท่ากันทั้งชิ้น (ขอบที่ติดกันแบ่งเท่ากัน ไม่มีรอยแยก) แล้วดันทีละจุด
        - ข้าม: แขน/ขา (ขยับแยกจากตัว)
        - ผม (ชิ้นที่ติดหัว + โซ่ผมฟิสิกส์ V1/V2/V3 + ผมเทมเพลต + ผมสไลซ์): ใช้ rest_push() แทน = จุดที่จมในอกยกขึ้นมาวางบนผิวอก
          (คงความหนาของแผ่น/ปล้อง) จุดที่อยู่หน้าอกอยู่แล้วไม่ขยับ — ผมห้อยพาดอกพอดี ไม่ลอยห่างตัวเหมือนดันทั้งเส้น
          จุดหมุนของปล้องไม่ย้าย (อนิเมชั่นผมเดิมใช้ได้ตามเดิม) — ผู้ใช้ขอ 17 พ.ย. 2026
พิกัดทั้งไฟล์ = พิกัด Bedrock (x ตามไฟล์ geometry, หน้าตัวละคร = -z, หน้าลำตัวอยู่ที่ z = -2, ลำตัว y 12-24)
"""
import copy
import json
import math
from pathlib import Path

import armorfollow as AF
from bbmodel import skin_part_of
from common import load_jsonc, write_text

FOLDER = "chest_model"                      # <โฟลเดอร์โมเดล>/chest_model/
SETTINGS_FILE = "chest_model.json"
DEFAULTS = {"enabled": True, "follow_armor": True, "armor_puff": 1.0, "wrap": True, "gap": 0.1,
            "fit_body": True, "hide_with_own_chest": True, "skin_follow_items": [],
            "texture": "skin",     # "skin" = ลายของสกินที่ใส่อยู่ / "own" = รูปที่ฝังในไฟล์ .bbmodel
            "force_file": "",      # ชื่อไฟล์ที่ผู้ใช้ยืนยันว่าเป็นโมเดลอก (ตัวตรวจบอกว่าไม่เหมือนก็ใช้อยู่ดี)
            "fit_width": True,     # อกกว้างเกินลำตัว -> ย่อแนวกว้างให้พอดีตัว ไม่ทับแขน (ผู้ใช้ขอ 18 พ.ย. 2026)
            # อกที่ใส่ให้ตอนเข้าเกม — "off"/"" = ไม่ใส่ (ค่าเริ่มต้น: ใส่เองจากตู้เสื้อผ้า หมวด "อก" หรือใส่ไอเทม "อก ...")
            #   / ชื่อไฟล์ = ใส่อกนั้นตั้งแต่เข้าเกม (ผู้ใช้ 19 พ.ย. 2026: "ไม่อยากให้ฟิกแบบโชว์เลย")
            "default_chest": "off",
            # สกิน Character Creator (Persona) / สกิน Marketplace: เกมไม่ส่งลายสกินให้โมเดลของแอดออน (อก/ชิ้นที่ใช้สกินล่องหน)
            #   -> ใช้ "สกินของฉัน" ที่อัปโหลดในเว็บ (🧍) ถ้ามี ไม่งั้นใช้สีนี้ — ผู้ใช้ 19 พ.ย. 2026 (อกไม่ขึ้นในเกม)
            "persona_fallback": True, "persona_color": "#c99d84"}
MAX_CHESTS = 8              # ช่องโมเดลอกใส่ได้หลายไฟล์ (ผู้ใช้ 19 พ.ย. 2026: "ไม่มีให้ปิดหรือเปลี่ยนอก") — ในเกมเลือกที่ตู้เสื้อผ้า
FIT_MODES = ("auto", "wrap", "rigid", "own", "off")  # ค่า "chest_fit" ของไอเทม/ชุดในตู้
# ชิ้นเล็กกะทัดรัด (โบว์ เข็มกลัด จี้) = ดันทั้งชิ้น ไม่งอ — ผู้ใช้ 18 พ.ย. 2026: ปลายโบว์ถูกงอตามใต้อกแล้วยืด "ไม่ให้ยืดแบบนั้น"
COMPACT_SIZE = 7.0          # กว้างและสูงไม่เกินนี้ (หน่วย = พิกเซลสกิน 64)
COMPACT_DEPTH = 2.5         # หนา (หน้า-หลัง) ไม่เกินนี้ — สร้อยที่อ้อมคอไปข้างหลัง / เสื้อ = งอตามอกเหมือนเดิม
# ดันทั้งชิ้นแล้ว "วางระนาบกับอก" — ผู้ใช้ 19 พ.ย. 2026:
#   (1) โบว์ที่อกด้านบนลอยห่างอก (ดันตรง ๆ จนปลายโบว์พ้นปลายอก ด้านบนเลยห่างผิวอกที่ลาดเข้าหาคอ ~2 หน่วย)
#   (2) เอียงรอบแกน x แบบแรก (22.5°) ยัง "ไม่ระนาบกับอก" -> หมุนให้หน้าชิ้นขนานกับระนาบผิวอกใต้ชิ้น (ตำแหน่งสูงเดิม)
#       แล้วปรับรอบ ๆ มุมนั้นเล็กน้อย เลือกมุมที่ "ด้านหลังของชิ้นห่างผิวอกเฉลี่ยน้อยสุด" แล้วดันจนแตะพอดี
TILT_MAX = 60.0             # เอียงได้ไม่เกินนี้ (องศา)
TILT_STEP = 2.5             # ปรับรอบมุมระนาบอก ทีละเท่านี้ (±TILT_TRIM)
TILT_TRIM = 15.0
TILT_MIN_GAIN = 0.15        # เอียงเฉพาะตอนช่องว่างเฉลี่ยลดลงอย่างน้อยเท่านี้ (หน่วย) — ไม่งั้นดันตรงแบบเดิม
SAMPLE = 0.25               # ระยะจุดตรวจบนผิวชิ้น (= ความละเอียดของแผนที่อก)
DRAPE_R = 1                 # ผ้าคลุมอก: ขยายความนูนกี่ช่อง (ช่องละ 0.25)
# ของห้อย (สร้อย / จี้ / ผ้าพันคอ / โซ่) "ห้อยตามแรงโน้มถ่วง" ไม่แนบอก — ผู้ใช้ 19 พ.ย. 2026 (รอบ 6):
#   "สร้อยโดนยืดติดชิดกับอก ... ถึงครึ่งอกหรือพ้นแล้ว มันจะห้อยลงตามฟิสิกส์" (อกทุกแบบเป็น: จี้โดนยุบ/ยืดตามอก)
#   เหนือยอดอก = วางบนอกด้านบนได้ · ใต้ยอดอก = ตกตรงลง (ไม่ม้วนเข้าใต้อก) · ร่องอก = เส้นตึงพาดข้าม
#   จุดที่อยู่หน้าผิวอกอยู่แล้วไม่ขยับ (ไม่ดึงเข้าหาอก) · ชิ้นเล็ก (จี้/อัญมณี) เลื่อนทั้งก้อน รูปทรงเดิม ไม่งอ ไม่ยืด
SOLID_MAX = 2.5             # ลูกบาศก์ในของห้อยที่ทุกด้านไม่เกินนี้ = ชิ้นแข็ง (จี้ ตัวห้อย อัญมณี) -> เลื่อนทั้งก้อน
COVER_X, COVER_Y = 6.8, 6.0  # ก้อนที่กว้าง ≥ 6.8 และสูง ≥ 6 ตรงหน้าลำตัว = เสื้อ/ชุด -> งอแนบอกแบบเดิม (ไม่ใช่ของห้อย)
TORSO_Z = -2.0
TORSO_TOP = 24.0                            # ไหล่/คอ — เหนือนี้คือหัว ไม่ดัน (อกที่ขึ้นไปถึงคอค่อย ๆ หมดแรงดันช่วง 0.75 สุดท้าย)
TOP_FADE = 0.75
Z_FULL = TORSO_Z + 0.1                      # จุดที่อยู่หน้าลำตัว (หรือฝังเข้าไปนิดเดียว) = ดันเต็ม
Z_NONE = TORSO_Z + 0.6                      # ลึกเข้าไปในตัวเกินนี้ = ไม่ดันไปข้างหน้า (ด้านหลังเสื้อ ฯลฯ)
Z_SIDE = TORSO_Z + 1.6                      # ดันออกข้าง (อกกว้างเกินลำตัว) ได้ลึกถึงนี้ แล้วค่อย ๆ หมด
TORSO_HALF = 4.0                            # ลำตัวกว้าง x -4 ถึง 4 — อกที่กว้างเกินนี้ ต้องดันชิ้นที่อยู่ข้าง ๆ ออกด้านข้างด้วย
SIDE_X0, SIDE_X1 = 3.0, 4.0                 # จุดที่ |x| เกิน SIDE_X0 เริ่มถูกดันออกข้าง เต็มแรงที่ SIDE_X1
STEP = 0.5                                  # ความละเอียดตอนแบ่งหน้า (หน่วยโมเดล = 1 พิกเซลของสกิน 64)
MAX_DIV = 24
LIMBS = {"rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem", "leftItem"}


# ─────────────────────────────────────────────────────────────
# [2] แผนที่ความนูนของอก
# ─────────────────────────────────────────────────────────────
class Field:
    X0, X1, Y0, Y1, D = -6.0, 6.0, 10.0, 26.0, 0.25

    def __init__(self):
        self.nx = int(round((self.X1 - self.X0) / self.D)) + 1
        self.ny = int(round((self.Y1 - self.Y0) / self.D)) + 1
        self.d = [[0.0] * self.nx for _ in range(self.ny)]
        self.box = None

    def depth(self, x, y):
        """อกนูนพ้นหน้าลำตัวกี่หน่วยที่ (x, y) — เฉลี่ยจาก 4 จุดรอบ ๆ (ต่อเนื่อง ไม่กระโดด)"""
        fx, fy = (x - self.X0) / self.D, (y - self.Y0) / self.D
        if fx < 0 or fy < 0 or fx > self.nx - 1 or fy > self.ny - 1:
            return 0.0
        i, j = min(int(fx), self.nx - 2), min(int(fy), self.ny - 2)
        tx, ty = fx - i, fy - j
        r0, r1 = self.d[j], self.d[j + 1]
        return (r0[i] * (1 - tx) + r0[i + 1] * tx) * (1 - ty) + (r1[i] * (1 - tx) + r1[i + 1] * tx) * ty

    def finish(self):
        xs, ys = [], []
        # อกกว้างเกินลำตัวกี่หน่วย แต่ละแถว (ด้าน x บวก / ด้าน x ลบ) — เสื้อที่กว้างเท่าตัวต้องถูกดันออกข้างเท่านี้
        self.side_p = [0.0] * self.ny
        self.side_n = [0.0] * self.ny
        for j, row in enumerate(self.d):
            for i, v in enumerate(row):
                if v > 0.05:
                    xs.append(self.X0 + i * self.D)
                    ys.append(self.Y0 + j * self.D)
                if v > 0.005:                      # ขอบนอกสุดของอก (+ 1 ช่องตาราง เผื่อขอบที่อยู่ระหว่างจุด)
                    x = self.X0 + i * self.D
                    if x > 0:
                        self.side_p[j] = max(self.side_p[j], x + self.D - TORSO_HALF)
                    else:
                        self.side_n[j] = max(self.side_n[j], -x + self.D - TORSO_HALF)
        self.box = (min(xs) - self.D, max(xs) + self.D, min(ys) - self.D, max(ys) + self.D) if xs else None
        return self

    def drape(self, r):
        """ผ้าคลุมอก: ความนูนที่แต่ละจุด = ที่นูนสุดในระยะ r ช่องรอบ ๆ (ผ้าพาดข้ามใต้อก/ร่องอก ไม่ตัดทะลุส่วนโค้งใต้อก
        ที่จุดของชิ้นอยู่ห่างกัน 0.5 — เห็นในพรีวิวมุมล่าง 17 พ.ย.) — ความกว้างเกินตัว (side) ใช้ของเดิม"""
        self.raw_box = self.box                   # กรอบของอกจริง (ไว้บอกผู้ใช้) ก่อนขยายแบบผ้าคลุม
        self.raw_d = self.d                       # ความนูนจริง (ไว้ดูว่าชิ้นไหนมีอกของตัวเองคลุมอยู่แล้ว)
        src = self.d
        rows = []
        for j in range(self.ny):
            rows.append([max(src[j][max(0, i - r):i + r + 1]) for i in range(self.nx)])
        self.d = [[max(rows[k][i] for k in range(max(0, j - r), min(self.ny, j + r + 1))) for i in range(self.nx)]
                  for j in range(self.ny)]
        xs, ys = [], []
        for j, row in enumerate(self.d):
            for i, v in enumerate(row):
                if v > 0.05:
                    xs.append(self.X0 + i * self.D)
                    ys.append(self.Y0 + j * self.D)
        self.box = (min(xs) - self.D, max(xs) + self.D, min(ys) - self.D, max(ys) + self.D) if xs else None
        return self

    def hang_depth(self, x, y):
        """ผมห้อย: นูนสุดเท่าไหร่ "ที่ระดับนี้หรือสูงกว่า" ในแนวตั้งเดียวกัน — ผมตกตรงลงมาจากปลายอก ไม่ม้วนกลับเข้าใต้อก"""
        if getattr(self, "hang", None) is None:
            h = [row[:] for row in self.d]
            top = min(self.ny - 1, int((TORSO_TOP - self.Y0) / self.D))
            for j in range(top - 1, -1, -1):
                h[j] = [max(a, b) for a, b in zip(h[j], h[j + 1])]
            self.hang = h
        fx, fy = (x - self.X0) / self.D, (y - self.Y0) / self.D
        if fx < 0 or fy < 0 or fx > self.nx - 1 or fy > self.ny - 1:
            return 0.0
        i, j = min(int(fx), self.nx - 2), min(int(fy), self.ny - 2)
        tx, ty = fx - i, fy - j
        r0, r1 = self.hang[j], self.hang[j + 1]
        return (r0[i] * (1 - tx) + r0[i + 1] * tx) * (1 - ty) + (r1[i] * (1 - tx) + r1[i + 1] * tx) * ty

    def curtain(self):
        """ของห้อย (สร้อย/จี้/ผ้าพันคอ): แผนที่ "ม่าน" -> Field ใหม่ที่ depth/surface/hang_depth อ่านจากม่านนี้
        แนวตั้ง: นูนสุดที่ระดับนี้หรือสูงกว่า (ใต้ยอดอก = ตกตรงลงจากยอดอก ไม่ม้วนกลับเข้าใต้อก)
        แนวนอน: ระหว่างยอดอกซ้าย-ขวา = เส้นตึงพาดข้ามร่องอก (สร้อยไม่จมลงร่องอก)"""
        if getattr(self, "_curtain", None) is not None:
            return self._curtain
        top = min(self.ny - 1, int((TORSO_TOP - self.Y0) / self.D))
        h = [row[:] for row in self.d]

        def fall():
            for j in range(top - 1, -1, -1):
                h[j] = [max(a, b) for a, b in zip(h[j], h[j + 1])]
        fall()
        mid = int(round(-self.X0 / self.D))
        for row in h:
            li = max(range(0, mid + 1), key=lambda i: (row[i], i))           # ยอดซ้าย (ใกล้กลางสุดถ้าเท่ากัน)
            ri = max(range(mid, self.nx), key=lambda i: (row[i], -i))        # ยอดขวา
            if ri - li > 1 and row[li] > 0.05 and row[ri] > 0.05:
                for i in range(li + 1, ri):
                    t = (i - li) / (ri - li)
                    row[i] = max(row[i], row[li] * (1 - t) + row[ri] * t)
        fall()                                    # (พาดร่องอกแล้ว แถวล่างต้องไม่น้อยกว่าแถวบน)
        c = copy.copy(self)
        c.d = c.raw_d = c.hang = h
        c._curtain = c
        self._curtain = c
        return c

    @property
    def apex_y(self):
        """ความสูงของยอดอก (แถวที่นูนสุด) — ของที่อยู่ใต้นี้ทั้งก้อนไม่ได้ห้อยผ่านอก"""
        d = getattr(self, "raw_d", None) or self.d
        j = max(range(self.ny), key=lambda j: max(d[j]))
        return self.Y0 + j * self.D

    def surface(self, x, y):
        """ความนูนจริงของอกที่ (x, y) (ไม่ขยายแบบผ้าคลุม) — ใช้วางชิ้นแข็งให้แตะผิวอกพอดี"""
        d = getattr(self, "raw_d", None) or self.d
        fx, fy = (x - self.X0) / self.D, (y - self.Y0) / self.D
        if fx < 0 or fy < 0 or fx > self.nx - 1 or fy > self.ny - 1:
            return 0.0
        i, j = min(int(fx), self.nx - 2), min(int(fy), self.ny - 2)
        tx, ty = fx - i, fy - j
        r0, r1 = d[j], d[j + 1]
        return (r0[i] * (1 - tx) + r0[i + 1] * tx) * (1 - ty) + (r1[i] * (1 - tx) + r1[i + 1] * tx) * ty

    def side(self, sign, y):
        """อกกว้างเกินลำตัว (x ±4) กี่หน่วยที่ความสูง y ด้านนั้น (เฉลี่ยระหว่างแถว ไม่กระโดด)"""
        arr = self.side_p if sign > 0 else self.side_n
        fy = (y - self.Y0) / self.D
        if fy < 0 or fy > self.ny - 1:
            return 0.0
        j = min(int(fy), self.ny - 2)
        t = fy - j
        return arr[j] * (1 - t) + arr[j + 1] * t

    @property
    def max_depth(self):
        return max(max(r) for r in self.d)

    def hits(self, pts, hang=False):
        """จุดชุดนี้ (พิกัดจริง) แตะเขตอกไหม (กรอบ xy ซ้อนกัน + ไม่ได้อยู่ลึกในตัวทั้งหมด + ไม่ได้อยู่เหนือไหล่ทั้งหมด)
        hang = ผม: ใต้อกลงไปก็นับ (ผมตกตรงลงมาจากปลายอก ปล้องล่าง ๆ ต้องขยับตามด้วย ไม่งั้นขาดเป็นช่วง)"""
        if not self.box or not pts:
            return False
        x0, x1, y0, y1 = self.box
        if min(p[2] for p in pts) >= Z_SIDE or min(p[1] for p in pts) >= TORSO_TOP - 0.05:
            return False
        return not (max(p[0] for p in pts) < x0 or min(p[0] for p in pts) > x1
                    or (max(p[1] for p in pts) < y0 and not hang) or min(p[1] for p in pts) > y1)

    def summary(self):
        box = getattr(self, "raw_box", None) or self.box
        if not box:
            return None
        x0, x1, y0, y1 = box
        return {"max_depth": round(self.max_depth, 2), "x": [round(x0, 2), round(x1, 2)], "y": [round(y0, 2), round(y1, 2)]}


def _cube_quads():
    """มุมของลูกบาศก์ (ลำดับ dx*4 + dy*2 + dz แบบ AF._cube_corners) -> 6 หน้า"""
    return [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def _poly_points(pm, poly, pts):
    idx = []
    for q in poly:
        if q[0] not in idx:
            idx.append(q[0])
    return [pts[i] for i in idx]


def triangles(bones):
    """ทุกหน้าของ bones (พิกัดจริงบนตัว หมุนตาม bone แล้ว) -> [(a, b, c)]"""
    by = {b["name"]: b for b in bones}
    out = []
    for b in bones:
        pm = b.get("poly_mesh")
        if pm and pm.get("positions"):
            W = [AF._world(p, b, by) for p in pm["positions"]]
            for poly in pm.get("polys") or []:
                ps = _poly_points(pm, poly, W)
                for k in range(1, len(ps) - 1):
                    out.append((ps[0], ps[k], ps[k + 1]))
        for c in b.get("cubes") or []:
            cs = [AF._world(p, b, by) for p in AF._cube_corners(c)]
            if not cs:
                continue
            for q in _cube_quads():
                out.append((cs[q[0]], cs[q[1]], cs[q[2]]))
                out.append((cs[q[0]], cs[q[2]], cs[q[3]]))
    return out


def build_field(bones):
    """bones ของโมเดลอก -> Field (อกนูนพ้นหน้าลำตัวเท่าไหร่ที่แต่ละจุด) หรือ None ถ้าไม่มีส่วนที่นูน"""
    f = _raster(bones)
    if not (f.box and f.max_depth >= 0.2):
        return None
    # ผ้าคลุมอก (ขยายความนูน) 0.25 หน่วย — เดิม 0.5 (ผู้ใช้ 19 พ.ย. 2026: "มีช่องว่างระหว่างอกกับ accessories")
    #   วัดสร้อยทดสอบกับอก 4 แบบ: ช่องว่างเฉลี่ยลด ~0.2 จุดที่ทะลุไม่เพิ่ม (0.0 = ทะลุเพิ่ม เลยไม่ลดจนสุด)
    return f.drape(DRAPE_R)


def _raster(bones):
    """ทุกหน้าของ bones -> Field ดิบ (ส่วนที่อยู่หน้าลำตัวสุดของแต่ละจุด)"""
    f = Field()
    D, X0, Y0 = f.D, f.X0, f.Y0
    for a, b, c in triangles(bones):
        if min(a[2], b[2], c[2]) >= TORSO_Z - 0.01:
            continue
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        i0 = max(0, int(math.floor((min(a[0], b[0], c[0]) - X0) / D)))
        i1 = min(f.nx - 1, int(math.ceil((max(a[0], b[0], c[0]) - X0) / D)))
        j0 = max(0, int(math.floor((min(a[1], b[1], c[1]) - Y0) / D)))
        j1 = min(f.ny - 1, int(math.ceil((max(a[1], b[1], c[1]) - Y0) / D)))
        for j in range(j0, j1 + 1):
            y = Y0 + j * D
            row = f.d[j]
            for i in range(i0, i1 + 1):
                x = X0 + i * D
                l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / den
                l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / den
                l3 = 1 - l1 - l2
                if l1 < -1e-6 or l2 < -1e-6 or l3 < -1e-6:
                    continue
                dep = TORSO_Z - (l1 * a[2] + l2 * b[2] + l3 * c[2])
                if dep > row[i]:
                    row[i] = dep
    return f.finish()


def push(field, p, gap):
    """จุด (พิกัดจริง) -> จุดหลังดันออกไปอยู่บนผิวอก (ระยะจากตัวเท่าเดิม + gap)
    ไปข้างหน้าตามความนูนของอก + ออกข้างตรงที่อกกว้างเกินลำตัว (ไม่งั้นด้านข้างของอกโผล่พ้นเสื้อ — เห็นในพรีวิว 17 พ.ย.)"""
    if p[1] >= TORSO_TOP or p[2] >= Z_SIDE:
        return p
    top = min(1.0, (TORSO_TOP - p[1]) / TOP_FADE)
    w = 0.0 if p[2] >= Z_NONE else 1.0 if p[2] <= Z_FULL else (Z_NONE - p[2]) / (Z_NONE - Z_FULL)
    x, z = p[0], p[2]
    d = field.depth(p[0], p[1]) * top
    if d > 1e-4 and w > 0:
        z = p[2] - (d + gap * min(1.0, d / 0.5)) * w
    ax = abs(p[0])
    if ax > SIDE_X0:
        e = field.side(1 if p[0] > 0 else -1, p[1]) * top
        if e > 1e-4:
            # ขอบนอกของอกโค้งกลับเข้าตัวตรงรักแร้ (หลังแนวหน้าลำตัวนิดหน่อย) -> ดันออกข้างลึกกว่าดันไปข้างหน้า
            ws = 1.0 if p[2] <= Z_NONE else (Z_SIDE - p[2]) / (Z_SIDE - Z_NONE)
            wx = min(1.0, (ax - SIDE_X0) / (SIDE_X1 - SIDE_X0))
            x = p[0] + math.copysign((e + gap * min(1.0, e / 0.25)) * wx * ws, p[0])
    if x == p[0] and z == p[2]:
        return p
    return [x, p[1], z]


def rest_push(field, p, gap, zb):
    """ผม: จุด (พิกัดจริง) ที่จมอยู่ในอก -> ยกขึ้นมาวางบนผิวอก / จุดที่อยู่หน้าผิวอกอยู่แล้ว = ไม่ขยับ
    ใต้อก: ผมตกตรงลงมาจากปลายอก (hang_depth) ไม่ม้วนกลับเข้าตัว — เหมือนผมยาวที่พาดอกจริง
    zb = ด้านหลังสุดของปล้องผมนี้ (z มากสุด) -> ด้านหน้าของปล้องอยู่ห่างผิวอกเท่าความหนาเดิม (แผ่นหน้า-หลังไม่ทับกันจนกระพริบ)"""
    if p[1] >= TORSO_TOP or p[2] >= Z_NONE:
        return p
    d = field.hang_depth(p[0], p[1]) * min(1.0, (TORSO_TOP - p[1]) / TOP_FADE)
    if d <= 1e-4:
        return p
    lim = TORSO_Z - d - gap * min(1.0, d / 0.5) - max(0.0, zb - p[2])
    return p if p[2] <= lim else [p[0], p[1], lim]


# ─────────────────────────────────────────────────────────────
# ลูกบาศก์ -> mesh (ลาย UV ตามกติกาของ Blockbench/Bedrock)
# ─────────────────────────────────────────────────────────────
# หน้า: (มุมเริ่ม, แกน u (แกน, ทิศ), แกน v (แกน, ทิศ), normal) — uv เริ่มที่มุมเริ่ม แล้ววิ่งตามแกน u / v
#   north = หน้า (z น้อย) · south = หลัง · east = ด้าน x น้อย (ขวามือของตัวละคร) · west = ด้าน x มาก
#   ตรวจจาก Blockbench: mapAutoUV (east u: z มาก->น้อย / west u: z น้อย->มาก / north u: x(Bedrock) น้อย->มาก)
#   + compileCube (up/down กลับมุม) + box UV (east ที่ [0, d])
FACE_DEF = {
    "north": ((0, 1, 0), (0, 1), (1, -1), (0, 0, -1)),
    "south": ((1, 1, 1), (0, -1), (1, -1), (0, 0, 1)),
    "east": ((0, 1, 1), (2, -1), (1, -1), (-1, 0, 0)),
    "west": ((1, 1, 0), (2, 1), (1, -1), (1, 0, 0)),
    "up": ((0, 1, 1), (0, 1), (2, -1), (0, 1, 0)),
    "down": ((0, 0, 0), (0, 1), (2, 1), (0, -1, 0)),
}


def box_face_uv(face, u, v, w, h, d):
    """uv แบบกล่อง [u, v] -> (uv เริ่ม, ขนาด) ของหน้านั้น — ผังเดียวกับ Blockbench (export เป็นรายหน้าได้ค่านี้)"""
    return {"east": ([u, v + d], [d, h]), "north": ([u + d, v + d], [w, h]), "west": ([u + d + w, v + d], [d, h]),
            "south": ([u + 2 * d + w, v + d], [w, h]), "up": ([u + d, v], [w, d]),
            "down": ([u + d + w, v + d], [w, -d])}[face]


def face_uvs(c):
    """{หน้า: (uv เริ่ม, ขนาด)} ของลูกบาศก์ — None = แปลงไม่ได้ (หมุน UV) ใช้วิธีเลื่อนทั้งก้อนแทน"""
    uv = c.get("uv")
    if isinstance(uv, list) and len(uv) == 2:
        w, h, d = [abs(float(x)) for x in c.get("size") or (0, 0, 0)]
        out = {f: box_face_uv(f, float(uv[0]), float(uv[1]), w, h, d) for f in FACE_DEF}
        if c.get("mirror"):
            # mirror ของ Blockbench (mirror_uv): สลับลาย east/west แล้วกลับซ้าย-ขวาทุกหน้า (u เริ่ม + กว้าง, กว้างติดลบ)
            out["east"], out["west"] = out["west"], out["east"]
            out = {f: ([a[0] + s[0], a[1]], [-s[0], s[1]]) for f, (a, s) in out.items()}
        return out
    if isinstance(uv, dict):
        out = {}
        for f in FACE_DEF:
            fd = uv.get(f)
            if not isinstance(fd, dict) or "uv" not in fd:
                continue
            if fd.get("uv_rotation"):
                return None
            out[f] = (list(fd["uv"]), list(fd.get("uv_size") or [0, 0]))
        return out
    return {}


def cube_to_mesh(c, tw, th, counts, divide=None):
    """ลูกบาศก์ -> poly mesh (พิกัดโมเดล หมุนตามลูกบาศก์แล้ว, uv แบบ normalized) แบ่งแต่ละแกนตาม counts[แกน]
    divide(มุมทั้ง 4 ของหน้า) = หน้านี้ต้องแบ่งไหม (หน้าที่อยู่ไกลอก เช่นด้านหลัง/ด้านบน = 1 แผ่นพอ)
    -> {"positions", "uvs", "polys": [[จุด x4]]} หรือ None"""
    uvs_of = face_uvs(c)
    o, s = c.get("origin"), c.get("size")
    if uvs_of is None or not (o and s):
        return None
    inf = float(c.get("inflate") or 0)
    lo = [o[k] - inf for k in range(3)]
    hi = [o[k] + s[k] + inf for k in range(3)]
    out = {"positions": [], "uvs": [], "polys": [], "normals": []}
    for face, (start, (ua, us), (va, vs), normal) in FACE_DEF.items():
        if face not in uvs_of:
            continue
        (u0, v0), (uw, vh) = uvs_of[face]
        if abs(uw) < 1e-9 and abs(vh) < 1e-9:
            continue
        size_u, size_v = hi[ua] - lo[ua], hi[va] - lo[va]
        if size_u <= 1e-9 or size_v <= 1e-9:          # หน้าที่เป็นเส้น (ความกว้าง 0) ไม่มีพื้นที่
            continue
        base = [hi[k] if start[k] else lo[k] for k in range(3)]
        nu, nv = max(1, counts[ua]), max(1, counts[va])
        if divide is not None:
            corners = []
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = list(base)
                q[ua] += us * size_u * a
                q[va] += vs * size_v * b
                corners.append(AF._turn(q, c.get("rotation"), c.get("pivot")))
            if not divide(corners):
                nu = nv = 1
        grid = []
        for b in range(nv + 1):
            row = []
            for a in range(nu + 1):
                p = list(base)
                p[ua] += us * size_u * a / nu
                p[va] += vs * size_v * b / nv
                p = AF._turn(p, c.get("rotation"), c.get("pivot"))
                out["positions"].append([round(x, 5) for x in p])
                out["uvs"].append([round((u0 + uw * a / nu) / tw, 6), round(1 - (v0 + vh * b / nv) / th, 6)])
                row.append(len(out["positions"]) - 1)
            grid.append(row)
        for b in range(nv):
            for a in range(nu):
                # มุมเรียงทวนเข็มเมื่อมองจากด้านนอก (กฎมือขวา = normal ชี้ออก) แบบเดียวกับ mesh ที่แปลงจาก .bbmodel
                out["polys"].append([grid[b][a], grid[b][a + 1], grid[b + 1][a + 1], grid[b + 1][a]])
    return out if out["polys"] else None


def _normal(a, b, c):
    u = [b[k] - a[k] for k in range(3)]
    v = [c[k] - a[k] for k in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    ln = math.sqrt(sum(x * x for x in n)) or 1.0
    return [round(x / ln, 5) for x in n]


# ─────────────────────────────────────────────────────────────
# [3] ดันชิ้นที่อยู่หน้าอกออกไปอยู่บนผิวอก
# ─────────────────────────────────────────────────────────────
def descendants(bones, roots):
    """ชื่อ bone ใน roots + ลูกหลานทั้งหมด"""
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    out, stack = set(), list(roots)
    while stack:
        n = stack.pop()
        if n in out:
            continue
        out.add(n)
        stack.extend(kids.get(n, []))
    return out


def _on_limb(b, by):
    n = 0
    while b is not None and n < 64:
        if b["name"] in LIMBS:
            return True
        b, n = by.get(b.get("parent")), n + 1
    return False


def _counts(span, steps=(STEP, STEP, STEP)):
    """ขนาดแต่ละแกน -> จำนวนช่องที่แบ่ง (ช่องละไม่เกิน steps[แกน])"""
    return [min(MAX_DIV, max(1, int(math.ceil(s / st)))) for s, st in zip(span, steps)]


def _rigid_units(bones, by, rest):
    """ก้อนที่ขยับทั้งก้อน: group ชั้นแรกใต้ส่วนของตัว (body/head/...) + ลูกหลานทั้งหมด / ชิ้นที่ติด bone ของตัวตรง ๆ = ก้อนของมันเอง
    -> [(ชื่อราก, {ชื่อ bone ในก้อน})] — ก้อนที่มีผมอยู่ด้วยไม่นับ (ผมใช้ rest_push ของมันเอง)"""
    import chestbounce as CB
    std = CB.STD
    out = []
    for b in bones:
        n = b["name"]
        if n in std:
            if b.get("cubes") or (b.get("poly_mesh") or {}).get("polys"):
                out.append((n, {n}))
            continue
        if b.get("parent") is None or b.get("parent") in std:
            names = descendants(bones, [n]) - set(std)
            if not names & set(rest):
                out.append((n, names))
    return out


def _unit_points(names, by):
    pts = []
    for n in names:
        b = by[n]
        pts += [AF._world(p, b, by) for p in (b.get("poly_mesh") or {}).get("positions") or []]
        for c in b.get("cubes") or []:
            pts += [AF._world(p, b, by) for p in AF._cube_corners(c)]
    return pts


def _move_unit(names, by, dz):
    """เลื่อนทั้งก้อนไปข้างหน้า dz (พิกัดจริง) — ลูกบาศก์ยังเป็นลูกบาศก์ รูปทรง/ลายเหมือนเดิมทุกอย่าง"""
    for n in names:
        b = by[n]
        pm = b.get("poly_mesh")
        if pm and pm.get("positions"):
            new = []
            for p in pm["positions"]:
                w = AF._world(p, b, by)
                new.append([round(v, 5) for v in AF._unworld([w[0], w[1], w[2] - dz], b, by)])
            pm["positions"] = new
        if b.get("cubes"):
            b["cubes"] = [_shift_cube(c, b, by, dz) for c in b["cubes"]]


def _shift_cube(c, b, by, dz):
    """ลูกบาศก์นี้ (ใน bone b) เลื่อนไปข้างหน้า dz (พิกัดจริง) -> สำเนาใหม่ (รูปทรง/ลายเดิม)"""
    pts = AF._cube_corners(c)
    if not pts:
        return c
    ref = AF._world(AF._center(pts), b, by)
    a = AF._unworld(ref, b, by)
    q = AF._unworld([ref[0], ref[1], ref[2] - dz], b, by)
    dv = [q[k] - a[k] for k in range(3)]
    c = dict(c, origin=[round(c["origin"][k] + dv[k], 5) for k in range(3)])
    if c.get("pivot"):
        c["pivot"] = [round(c["pivot"][k] + dv[k], 5) for k in range(3)]
    return c


def _unit_samples(names, by, step=SAMPLE):
    """จุดตรวจบนผิวของก้อน (ทุกหน้าของลูกบาศก์ + ทุกสามเหลี่ยมของ mesh ห่างกันไม่เกิน step) -> [(ชิ้นที่, จุดจริงบนตัว)]
    (มุมลูกบาศก์อย่างเดียวไม่พอ: อกที่นูนอยู่ใต้กลางหน้าของชิ้นจะไม่ถูกนับ)"""
    out = []
    for n in sorted(names):
        b = by[n]
        for ci, c in enumerate(b.get("cubes") or []):
            out += [((n, ci), p) for p in _cube_samples(c, b, by, step)]
        pm = b.get("poly_mesh")
        if pm and pm.get("positions"):
            W = [AF._world(q, b, by) for q in pm["positions"]]
            for pi, poly in enumerate(pm.get("polys") or []):
                ps = _poly_points(pm, poly, W)
                for k in range(1, len(ps) - 1):
                    a, bb, cc = ps[0], ps[k], ps[k + 1]
                    m = max(1, int(math.ceil(max(math.dist(a, bb), math.dist(a, cc), math.dist(bb, cc)) / step)))
                    for i in range(m + 1):
                        for j in range(m + 1 - i):
                            u, v = i / m, j / m
                            out.append(((n, "m", pi), [a[t] + (bb[t] - a[t]) * u + (cc[t] - a[t]) * v for t in range(3)]))
    return out


def _cube_samples(c, b, by, step=SAMPLE):
    """จุดตรวจบนทุกหน้าของลูกบาศก์ (ห่างกันไม่เกิน step) -> [จุดจริงบนตัว]"""
    o, sz = c.get("origin"), c.get("size")
    if not (o and sz):
        return []
    out = []
    inf = c.get("inflate") or 0
    lo = [o[k] - inf for k in range(3)]
    hi = [o[k] + sz[k] + inf for k in range(3)]
    for ax in range(3):
        a1, a2 = [k for k in range(3) if k != ax]
        n1 = max(1, int(math.ceil((hi[a1] - lo[a1]) / step)))
        n2 = max(1, int(math.ceil((hi[a2] - lo[a2]) / step)))
        for side in (lo[ax], hi[ax]):
            for i in range(n1 + 1):
                for j in range(n2 + 1):
                    q = [0.0, 0.0, 0.0]
                    q[ax] = side
                    q[a1] = lo[a1] + (hi[a1] - lo[a1]) * i / n1
                    q[a2] = lo[a2] + (hi[a2] - lo[a2]) * j / n2
                    out.append(AF._world(AF._turn(q, c.get("rotation"), c.get("pivot")), b, by))
    return out


def _clearance(field, samples, gap):
    """ต้องเลื่อนไปข้างหน้าเท่าไหร่ ทุกจุดที่อยู่หน้าอกถึงอยู่หน้าผิวอกจริง + gap -> (dz, {ชิ้น: ช่องว่างที่ใกล้สุดหลังเลื่อน})"""
    dz, near = 0.0, {}
    for pid, p in samples:
        if p[1] >= TORSO_TOP or p[2] >= Z_SIDE:
            continue
        d = field.surface(p[0], p[1]) * min(1.0, (TORSO_TOP - p[1]) / TOP_FADE)
        if d <= 0.05:
            continue
        need = p[2] - (TORSO_Z - d) + gap
        dz = max(dz, need)
        near.setdefault(pid, []).append((TORSO_Z - d) - p[2])
    return dz, {k: min(v) + dz for k, v in near.items()}


def _tiltable(names, by):
    """เอียงได้ไหม: ทุก bone ของก้อนและแม่ทุกชั้นไม่หมุน (พิกัดในไฟล์ = พิกัดจริง ไม่ต้องแปลงแกน)"""
    for n in names:
        b, k = by.get(n), 0
        while b is not None and k < 64:
            r = b.get("rotation")
            if r and any(abs(a) > 1e-9 for a in r):
                return False
            b, k = by.get(b.get("parent")), k + 1
    return True


def _mat(rot):
    cols = [AF._turn(e, rot, [0, 0, 0]) for e in ([1, 0, 0], [0, 1, 0], [0, 0, 1])]
    return [[cols[c][r] for c in range(3)] for r in range(3)]


def _rot_of(m):
    """เมทริกซ์ -> มุมแบบ Bedrock [x, y, z] (หมุน ZYX แบบเดียวกับ bbmodel._to_bedrock_rot) — ตรวจกลับแล้วต้องได้เมทริกซ์เดิม"""
    b = math.degrees(math.asin(max(-1.0, min(1.0, -m[2][0]))))
    a = math.degrees(math.atan2(m[2][1], m[2][2]))
    c = math.degrees(math.atan2(m[1][0], m[0][0]))
    rot = [round(-a, 5), round(-b, 5), round(c, 5)]
    back = _mat(rot)
    if max(abs(back[i][j] - m[i][j]) for i in range(3) for j in range(3)) > 1e-4:
        return None
    return rot


def _rot_axis(axis, deg):
    """เมทริกซ์หมุนรอบแกน axis (ผ่านจุดศูนย์) deg องศา (แบบมาตรฐาน v' = R v)"""
    n = math.sqrt(sum(a * a for a in axis)) or 1.0
    x, y, z = (a / n for a in axis)
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    t = 1 - c
    return [[t * x * x + c, t * x * y - s_ * z, t * x * z + s_ * y],
            [t * x * y + s_ * z, t * y * y + c, t * y * z - s_ * x],
            [t * x * z - s_ * y, t * y * z + s_ * x, t * z * z + c]]


def _mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _rot_pt(R, C, p):
    v = [p[k] - C[k] for k in range(3)]
    return [sum(R[i][j] * v[j] for j in range(3)) + C[i] for i in range(3)]


def _tilt_unit(names, by, R, C):
    """หมุนทั้งก้อนด้วยเมทริกซ์ R รอบจุด C (ก้อนที่ _tiltable เท่านั้น) — ลูกบาศก์ยังเป็นลูกบาศก์ (คิดมุม ZYX ใหม่ + ตรวจกลับ)
    mesh หมุนจุด/normal ตรง ๆ · คืน False ถ้าลูกบาศก์ไหนแปลงมุมไม่ได้ (ไม่แก้อะไรเลย)"""
    if not _tilt_cubes([c for n in names for c in by[n].get("cubes") or []], R, C):
        return False
    for n in names:
        pm = by[n].get("poly_mesh")
        if pm and pm.get("positions"):
            pm["positions"] = [[round(v, 5) for v in _rot_pt(R, C, q)] for q in pm["positions"]]
            if pm.get("normals"):
                pm["normals"] = [[round(v, 5) for v in _rot_pt(R, [0, 0, 0], q)] for q in pm["normals"]]
    return True


def _tilt_cubes(cubes, R, C):
    """หมุนลูกบาศก์ชุดนี้ (พิกัดในไฟล์ = พิกัดจริง) ด้วย R รอบจุด C — คิดมุม ZYX ใหม่ + ตรวจกลับ
    คืน False ถ้าลูกไหนแปลงมุมไม่ได้ (ไม่แก้อะไรเลย)"""
    I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    plan = []
    for c in cubes:
        r0 = c.get("rotation")
        rotated = bool(r0 and any(r0))
        rot = _rot_of(_mul(R, _mat(r0) if rotated else I))
        if rot is None:
            return False
        p0 = (c.get("pivot") or [0, 0, 0]) if rotated else list(C)
        p1 = _rot_pt(R, C, p0)
        plan.append((c, rot, p1, [p1[k] - p0[k] for k in range(3)]))
    for c, rot, piv, sh in plan:
        c["rotation"] = rot
        c["pivot"] = [round(v, 5) for v in piv]
        c["origin"] = [round(c["origin"][k] + sh[k], 5) for k in range(3)]
    return True


def _hang_tilt(field, samples, gap, dz):
    """จี้ที่ห้อยจากขอบบน แต่ยอดอกอยู่ต่ำกว่าขอบบน: ต้องเลื่อนออกมากกว่าปลายสร้อย -> ลอยหนีสาย
    แทนที่จะเลื่อนทั้งก้อน: หมุนรอบขอบบน (ปลายล่างแกว่งออกพิงอก) ทีละ TILT_STEP จนขอบบนอยู่ที่เดิมของสาย
    -> (R, C, dz ใหม่) หรือ None (ไม่ต้องเอียง / เอียงแล้วไม่ดีขึ้น)"""
    ytop = max(p[1] for _, p in samples)
    top = [(k, p) for k, p in samples if p[1] >= ytop - 0.3]
    dz_top, _ = _clearance(field, top, gap)
    if dz - dz_top < TILT_MIN_GAIN:
        return None
    xs = [p[0] for _, p in samples]
    zs = [p[2] for _, p in top]
    C = [(min(xs) + max(xs)) / 2, ytop, (min(zs) + max(zs)) / 2]
    deg, R, d2 = 0.0, None, dz
    while deg < TILT_MAX:
        deg = min(TILT_MAX, deg + TILT_STEP)
        R = _rot_axis([1, 0, 0], deg)                 # +x: ด้านล่างของจี้แกว่งไปข้างหน้า (-z)
        d2, _ = _clearance(field, [(k, _rot_pt(R, C, p)) for k, p in samples], gap)
        if d2 <= dz_top + 0.05:
            break
    return (R, C, d2) if R is not None and dz - d2 >= TILT_MIN_GAIN else None


def _surface_plane(field, samples):
    """ระนาบผิวอกใต้ชิ้น (ความนูน d = a + b·x + c·y แบบ least squares ในกรอบ xy ของชิ้น) -> (b, c) หรือ None"""
    xs = [p[0] for _, p in samples]
    ys = [p[1] for _, p in samples]
    pts = []
    x0, y0 = min(xs), min(ys)
    for i in range(int((max(xs) - x0) / SAMPLE) + 1):
        for j in range(int((max(ys) - y0) / SAMPLE) + 1):
            x, y = x0 + i * SAMPLE, y0 + j * SAMPLE
            d = field.surface(x, y)
            if d > 0.05 and y < TORSO_TOP:
                pts.append((x, y, d))
    if len(pts) < 8:
        return None
    n = len(pts)
    mx, my, md = (sum(q[k] for q in pts) / n for k in range(3))
    sxx = sum((q[0] - mx) ** 2 for q in pts)
    syy = sum((q[1] - my) ** 2 for q in pts)
    sxy = sum((q[0] - mx) * (q[1] - my) for q in pts)
    sxd = sum((q[0] - mx) * (q[2] - md) for q in pts)
    syd = sum((q[1] - my) * (q[2] - md) for q in pts)
    det = sxx * syy - sxy * sxy
    if abs(det) < 1e-9:
        return None
    return (sxd * syy - syd * sxy) / det, (syd * sxx - sxd * sxy) / det


def _back_gap(field, samples, gap):
    """ด้านหลังของชิ้นห่างผิวอกเฉลี่ยเท่าไหร่ (หลังดันจนแตะพอดี) — ช่องละ 0.25 ในแนว xy ใช้จุดที่อยู่หลังสุดของช่องนั้น"""
    dz, _ = _clearance(field, samples, gap)
    cells = {}
    for _, p in samples:
        if p[1] >= TORSO_TOP or p[2] >= Z_SIDE:
            continue
        d = field.surface(p[0], p[1])
        if d <= 0.05:
            continue
        k = (round(p[0] / SAMPLE), round(p[1] / SAMPLE))
        g = (TORSO_Z - d) - (p[2] - dz)
        cells[k] = min(cells.get(k, 9e9), g)
    return sum(cells.values()) / len(cells) if cells else None


def _best_tilt(field, samples, gap):
    """หมุนให้ชิ้น "ระนาบกับอก": หน้าชิ้น (ทิศ -z) ขนานกับระนาบผิวอกใต้ชิ้น แล้วปรับรอบแกน x ±TILT_TRIM
    เลือกแบบที่ด้านหลังชิ้นห่างผิวอกเฉลี่ยน้อยสุด -> (เมทริกซ์ R, จุดกลาง C) หรือ (None, None) = ดันตรงแบบเดิม"""
    pts = [p for _, p in samples]
    C = [(min(p[k] for p in pts) + max(p[k] for p in pts)) / 2 for k in range(3)]
    base = _back_gap(field, samples, gap)
    plane = _surface_plane(field, samples)
    if base is None or plane is None:
        return None, None
    b, c = plane
    nrm = [-b, -c, -1.0]                                  # ทิศที่ผิวอกหันออก (หน้า = -z)
    L = math.sqrt(sum(v * v for v in nrm))
    nrm = [v / L for v in nrm]
    ang = math.degrees(math.acos(max(-1.0, min(1.0, nrm[2] * -1.0))))
    axis = [0 * nrm[2] - (-1.0) * nrm[1], (-1.0) * nrm[0] - 0 * nrm[2], 0.0]      # (0,0,-1) × n
    R0 = _rot_axis(axis, min(ang, TILT_MAX)) if ang > 0.5 and (axis[0] or axis[1]) else [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    best, best_s = None, base
    k = int(TILT_TRIM / TILT_STEP)
    for i in range(-k, k + 1):
        R = _mul(_rot_axis([1, 0, 0], i * TILT_STEP), R0)
        tot = math.degrees(math.acos(max(-1.0, min(1.0, R[2][2]))))
        if tot > TILT_MAX:
            continue
        sc = _back_gap(field, [(pid, _rot_pt(R, C, p)) for pid, p in samples], gap)
        if sc is not None and sc + tot * 0.002 < best_s + (0 if best is None else best[1] * 0.002):
            best, best_s = (R, tot), sc
    if best and base - best_s >= TILT_MIN_GAIN:
        return best[0], C
    return None, None


def rigid_push(bones, field, gap, rest=(), policy="auto"):
    """ชิ้นที่ "ดันทั้งชิ้น": เลื่อนทั้งก้อนไปข้างหน้าจนทุกจุดพ้นผิวอกจริงพอดี (+ gap) — ไม่งอ ไม่ยืด
    ก้อนที่อยู่บนส่วนลาดของอก (เช่นโบว์ที่อกด้านบน) เอียงตามความลาดก่อน ไม่งั้นด้านหนึ่งลอยห่างอก (ผู้ใช้ 19 พ.ย. 2026)
    policy "auto" = เฉพาะก้อนเล็กกะทัดรัด (COMPACT_*) / "all" = ทุกก้อน
    -> ชื่อ bone ที่จัดการแล้ว (ไม่ต้องงออีก), จำนวนก้อนที่ขยับ, จำนวนก้อนที่เอียง"""
    by = {b["name"]: b for b in bones}
    done, n, tilted = set(), 0, 0
    for root, names in _rigid_units(bones, by, rest):
        if any(_on_limb(by[x], by) for x in names):
            continue
        pts = _unit_points(names, by)
        if not pts or not field.hits(pts):
            continue
        if policy == "auto":
            span = [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]
            if max(span[0], span[1]) > COMPACT_SIZE or span[2] > COMPACT_DEPTH:
                continue
        done |= names
        samples = _unit_samples(names, by)
        if _tiltable(names, by):
            R, C = _best_tilt(field, samples, gap)
            if R is not None and _tilt_unit(names, by, R, C):
                tilted += 1
                samples = _unit_samples(names, by)
        dz, _ = _clearance(field, samples, gap)
        if dz > 1e-3:
            _move_unit(names, by, dz)
            n += 1
    return done, n, tilted


def _hang_units(bones, by, field, gap, skip, rest):
    """ของห้อย = ก้อน (group ชั้นแรกใต้ตัว + ลูกหลาน) ที่ห้อยลงมาผ่านอก แต่ไม่ใช่เสื้อ/ชุดที่คลุมหน้าลำตัว
    (ผมใช้ rest_push ของมันเอง · ก้อนที่ดันทั้งชิ้นไปแล้วไม่นับ · ก้อนที่อยู่ใต้ยอดอกทั้งก้อนไม่นับ)
    ชิ้นแข็งในก้อน (ลูกบาศก์ที่ทุกด้าน ≤ SOLID_MAX ที่แตะกัน = จี้ 1 อัน) เลื่อนทั้งกลุ่มจนพ้นม่าน — ไม่งอ ไม่ยืด
    -> (ชื่อ bone ที่ใช้แบบห้อย, {id ของลูกบาศก์ชิ้นแข็ง — ไม่ต้องงอ}, จำนวนกลุ่มชิ้นแข็งที่เลื่อน)"""
    cur = field.curtain()
    apex = field.apex_y
    names_out, fixed, moved = set(), set(), 0
    for _root, names in _rigid_units(bones, by, rest):
        names = {n for n in names if n not in skip and not _on_limb(by[n], by)}
        pts = [p for p in _unit_points(names, by) if p[2] < Z_NONE and p[1] < TORSO_TOP]
        if not pts or not field.hits(pts, True):
            continue
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        if max(xs) - min(xs) >= COVER_X and max(ys) - min(ys) >= COVER_Y:
            continue                                   # เสื้อ/ชุดที่คลุมหน้าลำตัว = งอแนบอกแบบเดิม
        if max(ys) <= apex:
            continue                                   # อยู่ใต้ยอดอกทั้งก้อน (เข็มขัด ฯลฯ) ไม่ได้ห้อยผ่านอก
        names_out |= names
        solids = []
        for n in sorted(names):
            b = by[n]
            for ci, c in enumerate(b.get("cubes") or []):
                s = c.get("size") or [0, 0, 0]
                inf = float(c.get("inflate") or 0)
                if max(abs(s[k]) + 2 * inf for k in range(3)) > SOLID_MAX:
                    continue
                wc = [AF._world(p, b, by) for p in AF._cube_corners(c)]
                if wc:
                    solids.append((n, ci, [min(p[k] for p in wc) for k in range(3)],
                                   [max(p[k] for p in wc) for k in range(3)]))
        # ชิ้นแข็งที่แตะกัน (กรอบซ้อนหรือห่างไม่เกิน 0.15) = กลุ่มเดียว เลื่อนเท่ากัน (จี้กับห่วงไม่แยกจากกัน)
        grp = list(range(len(solids)))

        def top(i):
            while grp[i] != i:
                grp[i] = grp[grp[i]]
                i = grp[i]
            return i
        for i in range(len(solids)):
            for j in range(i + 1, len(solids)):
                a, o = solids[i], solids[j]
                if all(a[2][k] <= o[3][k] + 0.15 and o[2][k] <= a[3][k] + 0.15 for k in range(3)):
                    grp[top(i)] = top(j)
        clusters = {}
        for i, s in enumerate(solids):
            clusters.setdefault(top(i), []).append(s)
        for cl in clusters.values():
            samples = []
            for n, ci, _, _ in cl:
                samples += [((n, ci), p) for p in _cube_samples(by[n]["cubes"][ci], by[n], by)]
            if not samples:
                continue
            dz, _ = _clearance(cur, samples, gap)
            tilt = _hang_tilt(cur, samples, gap, dz) if _tiltable({n for n, _, _, _ in cl}, by) else None
            if tilt and _tilt_cubes([by[n]["cubes"][ci] for n, ci, _, _ in cl], tilt[0], tilt[1]):
                dz = tilt[2]
            for n, ci, _, _ in cl:
                b = by[n]
                if dz > 1e-3:
                    b["cubes"][ci] = _shift_cube(b["cubes"][ci], b, by, dz)
                fixed.add(id(b["cubes"][ci]))
            moved += dz > 1e-3
    return names_out, fixed, moved


def wrap(bones, field, gap=0.1, tw=64, th=64, skip=(), rest=(), rigid="auto"):
    """ดันชิ้นที่มีรูปซึ่งอยู่ตรงหน้าอกออกไปอยู่บนผิวอก (แก้ bones ในที่ — ไม่เพิ่ม/ลบ bone โครงเหมือนเดิม)
    rest = ชื่อ bone ที่เป็นผม -> ใช้ rest_push (วางบนผิวอก) แทน push (ดันทั้งชิ้นเท่าความนูน)
    rigid = "auto" (ก้อนเล็กกะทัดรัดดันทั้งก้อน ที่เหลืองอตามอก) / "all" (ดันทั้งก้อนทุกชิ้น) / "none" (งอตามอกทุกชิ้น)
    -> {"cubes": จำนวนลูกบาศก์ที่แปลงเป็น mesh, "moved": ลูกบาศก์ที่เลื่อนทั้งก้อน, "points": จุด mesh ที่ดัน,
        "hair": จำนวน bone ผมที่ถูกยกขึ้นมาวางบนอก, "rigid": จำนวนชิ้นที่ดันทั้งชิ้น (ไม่ยืด)}"""
    stat = {"cubes": 0, "moved": 0, "points": 0, "hair": 0, "rigid": 0, "tilt": 0, "hang": 0, "solid": 0}
    if field is None or not field.box:
        return stat
    skip, rest = set(skip), set(rest)
    if rigid in ("auto", "all"):                      # ดันทั้งก้อนก่อน (ชิ้นพวกนี้ไม่ต้องงอแล้ว)
        done, stat["rigid"], stat["tilt"] = rigid_push(bones, field, gap, rest, rigid)
        skip |= done
    by = {b["name"]: b for b in bones}
    # ของห้อย (สร้อย/จี้/ผ้าพันคอ): ม่าน = วางบนอกด้านบน ตกตรงใต้ยอดอก · ชิ้นแข็งเลื่อนทั้งก้อน (รอบ 6)
    hang_names, fixed, stat["solid"] = _hang_units(bones, by, field, gap, skip, rest) if rigid != "none" else (set(), set(), 0)
    cur = field.curtain()
    for b in list(bones):
        if b["name"] in skip or _on_limb(b, by):
            continue
        hair = b["name"] in rest
        hang = not hair and b["name"] in hang_names
        src = cur if hang else field                  # ผม = แผนที่ห้อยของมันเอง (hang_depth) · ของห้อย = ม่าน
        if hair or hang:                              # mesh: ด้านหลังของทั้ง mesh / ลูกบาศก์: ด้านหลังของลูกนั้นเอง
            zb = _back_z(b, by)
            f = (lambda w, zb=zb, src=src: rest_push(src, w, gap, zb)) if zb is not None else (lambda w: w)
        else:
            f = lambda w: push(field, w, gap)  # noqa: E731
        before = (stat["cubes"], stat["moved"], stat["points"])
        # --- mesh ที่มีอยู่แล้ว (ก่อน: mesh จากลูกบาศก์ด้านล่างดันมาแล้ว ห้ามดันซ้ำ) ---
        pm = b.get("poly_mesh")
        if pm and pm.get("positions") and pm.get("polys"):
            stat["points"] += _wrap_mesh(pm, b, by, field, f, hair or hang)
        # --- ลูกบาศก์ ---
        keep, meshes = [], []
        for c in b.get("cubes") or []:
            if id(c) in fixed:                        # จี้/ชิ้นแข็งของของห้อย (เลื่อนทั้งก้อนแล้ว)
                keep.append(c)
                continue
            corners = AF._cube_corners(c)
            wc = [AF._world(p, b, by) for p in corners]
            if (c.get("_aw_slice") and not hair) or not wc or not field.hits(wc, hair or hang):
                keep.append(c)
                continue
            fc = f
            if hair or hang:
                zs = [p[2] for p in wc if p[2] < Z_NONE and p[1] < TORSO_TOP]
                if not zs:
                    keep.append(c)
                    continue
                fc = lambda w, zb=max(zs), src=src: rest_push(src, w, gap, zb)  # noqa: E731
            s = c.get("size") or [0, 0, 0]
            inf = float(c.get("inflate") or 0)
            span = [abs(s[k]) + 2 * inf for k in range(3)]
            # ผม: แผ่นบาง ห้อยลงตามแนวตั้ง -> แบ่งถี่แนวตั้ง แนวนอนห่าง (ไฟล์ไม่ใหญ่เกิน)
            m = cube_to_mesh(c, tw, th, _counts(span, (1.0, STEP, 1.0) if hair else (STEP, STEP, STEP)),
                             lambda pts, b=b, h=hair or hang: field.hits([AF._world(q, b, by) for q in pts], h))
            if m is None:                             # หมุน UV / mirror -> เลื่อนทั้งก้อนไปข้างหน้าแทน
                delta = max((p[2] - fc(p)[2] for p in _samples(wc)), default=0.0)
                if delta > 1e-3:
                    ctr = AF._center(wc)
                    a = AF._unworld(ctr, b, by)
                    q = AF._unworld([ctr[0], ctr[1], ctr[2] - delta], b, by)
                    dv = [q[k] - a[k] for k in range(3)]
                    c = dict(c, origin=[round(c["origin"][k] + dv[k], 5) for k in range(3)])
                    if c.get("pivot"):
                        c["pivot"] = [round(c["pivot"][k] + dv[k], 5) for k in range(3)]
                    stat["moved"] += 1
                keep.append(c)
                continue
            moved = [_displace(p, b, by, fc) for p in m["positions"]]
            if all(q is p for q, p in zip(moved, m["positions"])):     # ไม่มีจุดไหนต้องขยับ -> เก็บเป็นลูกบาศก์เดิม
                keep.append(c)
                continue
            m["positions"] = moved
            meshes.append(m)
        if meshes:
            # รวมเข้า mesh ของ bone เดิม (ไม่สร้าง bone ใหม่: โครง bone เหมือนเดิมทุกอย่าง อนิเมชั่น/โซ่ผมไม่เปลี่ยน)
            pm = b.get("poly_mesh")
            if not pm:
                pm = b["poly_mesh"] = {"normalized_uvs": True, "positions": [], "normals": [], "uvs": [], "polys": []}
            norm = bool(pm.get("normalized_uvs"))
            for k in ("positions", "normals", "uvs", "polys"):
                pm.setdefault(k, [])
            for m in meshes:
                off, uoff = len(pm["positions"]), len(pm["uvs"])
                pm["positions"].extend(m["positions"])
                # mesh เดิมแบบ uv พิกเซล (ไม่ normalized: v นับจากบน) -> แปลง uv ของเราให้เป็นแบบเดียวกัน
                pm["uvs"].extend(m["uvs"] if norm else [[round(u * tw, 4), round((1 - v) * th, 4)] for u, v in m["uvs"]])
                for poly in m["polys"]:
                    pts = [pm["positions"][i + off] for i in poly]
                    pm["normals"].append(_normal(pts[0], pts[1], pts[2]))
                    ni = len(pm["normals"]) - 1
                    pm["polys"].append([[i + off, ni, i + uoff] for i in poly])
            stat["cubes"] += len(meshes)
            if keep:
                b["cubes"] = keep
            else:
                b.pop("cubes", None)
        elif "cubes" in b:
            b["cubes"] = keep                         # (ลูกบาศก์ที่เลื่อนทั้งก้อน เป็นสำเนาใหม่)
        if (stat["cubes"], stat["moved"], stat["points"]) != before:
            if hair:
                stat["hair"] += 1
            elif hang:
                stat["hang"] += 1
    return stat


def _samples(wc):
    """จุดตัวอย่างบนกรอบของลูกบาศก์ (ไว้หาว่าต้องเลื่อนไปข้างหน้าเท่าไหร่ถึงพ้นอก)"""
    xs, ys, zs = [p[0] for p in wc], [p[1] for p in wc], [p[2] for p in wc]
    out = list(wc)
    z = min(zs)
    for i in range(9):
        for j in range(9):
            out.append([min(xs) + (max(xs) - min(xs)) * i / 8, min(ys) + (max(ys) - min(ys)) * j / 8, z])
    return out


def _back_z(b, by):
    """ด้านหลังสุด (z มากสุด) ของ mesh ใน bone นี้ ที่อยู่หน้าลำตัว — None = ไม่มีส่วนที่อยู่หน้าลำตัว"""
    pts = [AF._world(p, b, by) for p in (b.get("poly_mesh") or {}).get("positions") or []]
    zs = [p[2] for p in pts if p[2] < Z_NONE and p[1] < TORSO_TOP]
    return max(zs) if zs else None


def _displace(p, b, by, f):
    """จุดในโมเดล -> จุดหลังขยับ (f รับ/คืนพิกัดจริง) — ไม่ขยับ = คืนตัวเดิม (เช็กด้วย is)"""
    w = AF._world(p, b, by)
    q = f(w)
    if q is w:
        return p
    return [round(x, 5) for x in AF._unworld(q, b, by)]


def _wrap_mesh(pm, b, by, field, f, hang=False):
    """mesh ที่มีอยู่แล้ว: แบ่งหน้าในเขตอก (จำนวนเท่ากันทั้งชิ้น — ขอบที่ติดกันได้จุดตรงกัน) แล้วดันทุกจุด -> จำนวนจุดที่ขยับ"""
    W = [AF._world(p, b, by) for p in pm["positions"]]
    zone, longest = [], 0.0
    for k, poly in enumerate(pm["polys"]):
        ids = []
        for q in poly:
            if q[0] not in ids:
                ids.append(q[0])
        pts = [W[i] for i in ids]
        if len(ids) in (3, 4) and field.hits(pts, hang):
            zone.append(k)
            for a in range(len(pts)):
                e1, e2 = pts[a], pts[(a + 1) % len(pts)]
                longest = max(longest, math.sqrt(sum((e1[t] - e2[t]) ** 2 for t in range(3))))
    if not zone:
        return 0
    n = min(12, max(1, int(math.ceil(longest / STEP))))
    if n > 1:
        _subdivide(pm, zone, n)
    moved = 0
    for i, p in enumerate(pm["positions"]):
        q = _displace(p, b, by, f)
        if q is not p:
            pm["positions"][i] = q
            moved += 1
    if moved:                                     # normal ของหน้าที่ถูกงอ คิดใหม่จากรูปทรงใหม่
        for k, poly in enumerate(pm["polys"]):
            ids = []
            for q in poly:
                if q[0] not in ids:
                    ids.append(q[0])
            if len(ids) >= 3:
                pts = [pm["positions"][i] for i in ids]
                pm["normals"] = pm.get("normals") or []
                pm["normals"].append(_normal(pts[0], pts[1], pts[2]))
                ni = len(pm["normals"]) - 1
                for q in poly:
                    if len(q) > 1:
                        q[1] = ni
    return moved


def _lerp(a, b, t):
    return [a[k] + (b[k] - a[k]) * t for k in range(len(a))]


def _subdivide(pm, zone, n):
    """แบ่งหน้าในรายการ zone เป็น n x n (สี่เหลี่ยม) หรือ n^2 สามเหลี่ยม (สามเหลี่ยม) — ตำแหน่งและ uv เฉลี่ยเส้นตรง"""
    P, U = pm["positions"], pm["uvs"]
    new_polys = []
    zone = set(zone)
    for k, poly in enumerate(pm["polys"]):
        if k not in zone:
            new_polys.append(poly)
            continue
        verts = []
        for q in poly:
            if not verts or verts[-1][0] != q[0]:
                verts.append(q)
        if len(verts) > 1 and verts[0][0] == verts[-1][0]:
            verts.pop()
        ni = verts[0][1] if len(verts[0]) > 1 else 0

        def point(pos, uv):
            P.append([round(x, 5) for x in pos])
            U.append([round(x, 6) for x in uv])
            return len(P) - 1
        if len(verts) == 4:
            c = [(P[q[0]], U[q[2]]) for q in verts]
            grid = []
            for j in range(n + 1):
                row = []
                for i in range(n + 1):
                    t, s = i / n, j / n
                    pos = _lerp(_lerp(c[0][0], c[1][0], t), _lerp(c[3][0], c[2][0], t), s)
                    uv = _lerp(_lerp(c[0][1], c[1][1], t), _lerp(c[3][1], c[2][1], t), s)
                    row.append(point(pos, uv))
                grid.append(row)
            for j in range(n):
                for i in range(n):
                    ids = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
                    new_polys.append([[x, ni, x] for x in ids])
        elif len(verts) == 3:
            c = [(P[q[0]], U[q[2]]) for q in verts]
            idx = {}
            for j in range(n + 1):
                for i in range(n + 1 - j):
                    a, bb = i / n, j / n
                    w0 = 1 - a - bb
                    pos = [c[0][0][k] * w0 + c[1][0][k] * a + c[2][0][k] * bb for k in range(3)]
                    uv = [c[0][1][k] * w0 + c[1][1][k] * a + c[2][1][k] * bb for k in range(2)]
                    idx[(i, j)] = point(pos, uv)
            for j in range(n):
                for i in range(n - j):
                    t1 = [idx[(i, j)], idx[(i + 1, j)], idx[(i, j + 1)]]
                    new_polys.append([[x, ni, x] for x in t1 + [t1[2]]])
                    if i + j < n - 1:
                        t2 = [idx[(i + 1, j)], idx[(i + 1, j + 1)], idx[(i, j + 1)]]
                        new_polys.append([[x, ni, x] for x in t2 + [t2[2]]])
        else:
            new_polys.append(poly)
    pm["polys"] = new_polys


# ─────────────────────────────────────────────────────────────
# อกของชิ้นนั้นเอง (ชิ้นที่มีอกในตัวอยู่แล้ว -> ไม่ดัน + ซ่อนโมเดลอกตอนใส่ ไม่งั้นอกซ้อนสองชั้น)
# ─────────────────────────────────────────────────────────────
def own_chest(bones, skin_bones, orig_of, figura_names=(), field=None):
    """-> (มีอกของตัวเองไหม, เหตุผล) — ดูจาก: squapi.bewb ใน .lua / group ชื่อ bewb/boob/breast/bust
    / ชิ้นที่ใช้สกินผู้เล่นและนูนหน้าอก (หน้าอก mesh แบบเดิม) / ชิ้นที่มีรูปซึ่งนูนคลุมอกของช่องโมเดลอกอยู่แล้ว
    (เช่นชุด V3 ที่มีหน้าอก mesh ของตัวเอง) — ของชิ้นเล็กที่นูนนิดหน่อย (สร้อย/โบว์) ไม่นับ = ดันตามอก"""
    import chestbounce as CB
    names, why = CB.find([bones or [], skin_bones or []], orig_of, figura_names)
    if names and not why.startswith("อัตโนมัติ"):
        return True, why
    if skin_bones:
        names, why = CB.find([skin_bones], orig_of, ())
        if names:
            return True, "ชิ้นที่ใช้สกินผู้เล่นนูนหน้าอก"
    if field is not None and field.box:
        k = covers(list(bones or []) + list(skin_bones or []), field)
        if k >= 0.75:
            return True, f"ชิ้นนี้นูนคลุมอกอยู่แล้ว {round(k * 100)}%"
    return False, ""


def covers(bones, field):
    """ชิ้นนี้ (ไม่นับแขน/ขา) นูนคลุมอกของช่องโมเดลอกอยู่แล้วกี่ส่วน (0-1): นับจุดที่อกนูนเกิน 0.5
    แล้วดูว่าผิวของชิ้นนี้อยู่หน้าผิวอก (เผื่อ 0.4) ไหม"""
    by = {b["name"]: b for b in bones}
    body = [b for b in bones if not _on_limb(b, by)]
    if not body:
        return 0.0
    own = _raster(body)
    ref = getattr(field, "raw_d", None) or field.d          # อกจริง (ไม่ใช่แบบขยายผ้าคลุม)
    n = hit = 0
    for j in range(field.ny):
        y = field.Y0 + j * field.D
        if y >= TORSO_TOP:
            continue
        for i in range(field.nx):
            d = ref[j][i]
            if d > 0.5:
                n += 1
                if own.d[j][i] >= d - 0.4:
                    hit += 1
    return hit / n if n else 0.0


# ─────────────────────────────────────────────────────────────
# [1] ช่องโมเดลอก
# ─────────────────────────────────────────────────────────────
def folder_of(models):
    return Path(models) / FOLDER


def model_files(models):
    """ไฟล์โมเดลในช่องโมเดลอก (ใหม่สุดก่อน)"""
    from items import classify_json
    d = folder_of(models)
    if not d.is_dir():
        return []
    out = []
    for p in d.iterdir():
        low = p.name.lower()
        if not p.is_file() or low == SETTINGS_FILE or low.endswith((".item.json", ".animation.json", ".wardrobe.json")):
            continue
        if low.endswith(".bbmodel") or (low.endswith(".json") and classify_json(p) == "geo"):
            out.append(p)
    return sorted(out, key=lambda p: (-p.stat().st_mtime, p.name.lower()))


def clean_settings(raw, warns=None):
    out = copy.deepcopy(DEFAULTS)
    raw = raw if isinstance(raw, dict) else {}
    for k in ("enabled", "follow_armor", "wrap", "fit_body", "hide_with_own_chest", "fit_width", "persona_fallback"):
        if k in raw:
            if isinstance(raw[k], bool):
                out[k] = raw[k]
            elif warns is not None:
                warns.append(f"{k} ต้องเป็น true/false")
    for k, lo, hi in (("gap", 0.0, 2.0), ("armor_puff", 0.0, 2.0)):
        v = raw.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
            out[k] = float(v)
        elif v is not None and warns is not None:
            warns.append(f"{k} ต้องเป็นเลข {lo:g}-{hi:g}")
    if "texture" in raw:
        if raw["texture"] in ("skin", "own"):
            out["texture"] = raw["texture"]
        elif warns is not None:
            warns.append('texture ต้องเป็น "skin" หรือ "own"')
    if isinstance(raw.get("force_file"), str):
        out["force_file"] = raw["force_file"].strip()[:400]
    if isinstance(raw.get("default_chest"), str):
        out["default_chest"] = raw["default_chest"].strip()[:200] or "off"
    pc = raw.get("persona_color")
    if isinstance(pc, str) and len(pc.strip()) == 7 and pc.strip().startswith("#"):
        try:
            int(pc.strip()[1:], 16)
            out["persona_color"] = pc.strip().lower()
        except ValueError:
            if warns is not None:
                warns.append("persona_color ต้องเป็นสีแบบ #rrggbb")
    elif pc is not None and warns is not None:
        warns.append("persona_color ต้องเป็นสีแบบ #rrggbb")
    if "skin_follow_items" in raw:
        from items import _follow_items
        out["skin_follow_items"] = _follow_items(raw["skin_follow_items"],
                                                 (lambda m: warns.append(m)) if warns is not None else (lambda m: None))
    return out


def load_settings(models):
    p = folder_of(models) / SETTINGS_FILE
    warns = []
    raw = {}
    if p.is_file():
        try:
            raw = load_jsonc(p)
        except (OSError, ValueError) as e:
            warns.append(f"อ่าน {SETTINGS_FILE} ไม่ได้ ({e}) — ใช้ค่าเริ่มต้น")
    return clean_settings(raw, warns), warns


def settings_text(cfg):
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    return "\n".join([
        "// ===== 🍒 ช่องโมเดลอก — ตั้งค่า (แก้ในเว็บได้: ปุ่ม 🍒 โมเดลอก ด้านบนซ้าย) =====",
        "// ใส่โมเดลอกไว้ในโฟลเดอร์นี้ (.bbmodel หรือ .geo.json ได้หลายไฟล์ = หลายแบบ) -> ทุกไอเทม/ชุดในตู้ ฟิกตามอกเอง",
        "// ในเกม: ตู้เสื้อผ้า > หมวด \"อก\" เลือกแบบอก หรือ \"ไม่ใส่\" ได้",
        "{",
        f'  "enabled": {j(cfg["enabled"])},            // false = ปิดช่องโมเดลอก (ไม่วาดอก ไม่ดันอะไร)',
        f'  "follow_armor": {j(cfg["follow_armor"])},       // ใส่เกราะของเกม/ชุดแบบสกินทับ -> อกเปลี่ยนเป็นลายเกราะ/ชุดนั้น',
        f'  "armor_puff": {j(cfg["armor_puff"])},          // ตอนเป็นลายเกราะ: ดันอกออกเท่าแผ่นเกราะ (เกราะของเกมพองออก 1)',
        f'  "wrap": {j(cfg["wrap"])},               // accessories/ชุด/เกราะในแอดออนนี้ที่อยู่หน้าอก -> ดันออกไปอยู่บนผิวอก',
        f'  "gap": {j(cfg["gap"])},                 // ระยะเว้นจากผิวอก (กันภาพกระพริบ)',
        f'  "fit_body": {j(cfg["fit_body"])},           // 🧩 ดึงส่วนที่ทะลุไหล่/หลังกลับเข้าตัว + ลายต่อกับตัวเนียน',
        f'  "fit_width": {j(cfg["fit_width"])},          // 📏 อกกว้างเกินลำตัว -> ย่อแนวกว้างให้พอดีตัว (ไม่ทับแขน) รูปทรงเดิมแค่แคบลง',
        f'  "hide_with_own_chest": {j(cfg["hide_with_own_chest"])}, // ใส่ชิ้นที่มีอกของตัวเองอยู่ -> ซ่อนโมเดลอกนี้ (ไม่ซ้อนสองชั้น)',
        f'  "texture": {j(cfg["texture"])},          // ลายของอก: "skin" = สกินที่ใส่อยู่ (แนะนำ) / "own" = รูปที่ฝังในไฟล์ .bbmodel',
        f'  "force_file": {j(cfg["force_file"])},        // ชื่อไฟล์ที่ยืนยันว่าเป็นโมเดลอก (หลายไฟล์คั่นด้วย |) — ตัวตรวจว่า "ไม่เหมือนอก" ก็ใช้อยู่ดี',
        f'  "default_chest": {j(cfg["default_chest"])},     // อกตอนเข้าเกม: "off" = ไม่ใส่ (ใส่เองที่ตู้เสื้อผ้า หมวด อก / ไอเทม "อก ...") / ชื่อไฟล์ = ใส่อกนั้นเลย',
        f'  "persona_fallback": {j(cfg["persona_fallback"])},  // สกิน Character Creator / Marketplace: เกมไม่ส่งลายสกินให้แอดออน -> อก/ชิ้นที่ใช้สกินใช้ 🧍 สกินของฉัน (ถ้าอัปโหลดไว้) หรือสีด้านล่าง',
        f'  "persona_color": {j(cfg["persona_color"])},   // สีอกตอนใช้สกิน Character Creator (ถ้าไม่ได้อัปโหลดสกินของฉัน)',
        "  // เกราะ/ชุดจากแอดออนอื่น: [{ \"item\": \"ns:id\", \"slot\": \"chest\", \"tex\": \"textures/...\", \"layout\": \"armor\" }]",
        f'  "skin_follow_items": {j(cfg["skin_follow_items"])}',
        "}",
        ""])


def save_settings(models, changes):
    cur, _ = load_settings(models)
    merged = {**cur, **(changes or {})}
    warns = []
    cfg = clean_settings(merged, warns)
    if warns:
        raise ValueError("; ".join(warns))
    folder_of(models).mkdir(parents=True, exist_ok=True)
    write_text(folder_of(models) / SETTINGS_FILE, settings_text(cfg))
    return cfg


def _skinize_bbmodel(j):
    """สำเนา .bbmodel ที่ทุกหน้า "ไม่มีรูป" (= ใช้สกินผู้เล่น) และ UV เป็นหน่วย 64 (โปรเจกต์ 128/512/4096 ก็ได้)"""
    j = copy.deepcopy(j)
    res = j.get("resolution") or {}
    rw, rh = float(res.get("width") or 16), float(res.get("height") or 16)
    texs = j.get("textures") or []

    def k_of(f):
        t = f.get("texture")
        if isinstance(t, int) and 0 <= t < len(texs):
            w = float(texs[t].get("uv_width") or rw)
            h = float(texs[t].get("uv_height") or rh)
        else:
            w, h = rw, rh
        return 64.0 / (w or 64), 64.0 / (h or 64)
    for e in j.get("elements") or []:
        if not isinstance(e, dict):
            continue
        for f in (e.get("faces") or {}).values():
            if not isinstance(f, dict):
                continue
            kx, ky = k_of(f)
            uv = f.get("uv")
            if isinstance(uv, list) and len(uv) == 4:
                f["uv"] = [uv[0] * kx, uv[1] * ky, uv[2] * kx, uv[3] * ky]
            elif isinstance(uv, dict):
                f["uv"] = {k: [p[0] * kx, p[1] * ky] for k, p in uv.items() if isinstance(p, list) and len(p) >= 2}
            f["texture"] = None
        if e.get("type", "cube") == "cube":
            e["box_uv"] = False                       # ใช้ uv รายหน้าที่ Blockbench คำนวณเก็บไว้ให้ (รวม mirror แล้ว)
    j["resolution"] = {"width": 64, "height": 64}
    j["textures"] = []
    return j


def _scale_json_uvs(bones, tw, th):
    """โมเดล .geo.json: uv ของลูกบาศก์ -> หน่วย 64 / mesh -> normalized (ใช้กับรูปสกินขนาดไหนก็ได้)"""
    kx, ky = 64.0 / (tw or 64), 64.0 / (th or 64)
    for b in bones:
        for c in b.get("cubes") or []:
            uv = c.get("uv")
            if isinstance(uv, list) and len(uv) == 2:
                if abs(kx - 1) > 1e-9 or abs(ky - 1) > 1e-9:      # กล่องในหน่วยอื่น -> รายหน้าในหน่วย 64 (รวม mirror)
                    c["uv"] = {f: {"uv": [a[0] * kx, a[1] * ky], "uv_size": [s[0] * kx, s[1] * ky]}
                               for f, (a, s) in face_uvs(c).items()}
                    c.pop("mirror", None)
            elif isinstance(uv, dict):
                for fd in uv.values():
                    if isinstance(fd, dict) and "uv" in fd:
                        fd["uv"] = [fd["uv"][0] * kx, fd["uv"][1] * ky]
                        if "uv_size" in fd:
                            fd["uv_size"] = [fd["uv_size"][0] * kx, fd["uv_size"][1] * ky]
        pm = b.get("poly_mesh")
        if pm and pm.get("uvs") and not pm.get("normalized_uvs"):
            pm["uvs"] = [[u / (tw or 64), 1 - v / (th or 64)] for u, v in pm["uvs"]]
            pm["normalized_uvs"] = True


def _drop_body_cubes(bones):
    """เอาลูกบาศก์ที่ขนาด/ตำแหน่งเท่าส่วนของตัวผู้เล่นพอดีออก (ตัว/หัว/แขน/ขาของโครง Blockbench + ชั้นนอกที่พองออก)"""
    from bbmodel import SKIN_PARTS
    by = {b["name"]: b for b in bones}
    n = 0
    for b in bones:
        keep = []
        for c in b.get("cubes") or []:
            o, s = c.get("origin"), c.get("size")
            pts = AF._cube_corners(c)
            if not (o and s and pts) or c.get("rotation") and any(c["rotation"]):
                keep.append(c)
                continue
            ctr = AF._world(AF._center(pts), b, by)
            part = skin_part_of(ctr)
            box = SKIN_PARTS[part][:3]
            dims = [hi - lo for lo, hi in box]
            same = all(abs(abs(s[k]) - dims[k]) < 0.1 for k in (1, 2)) and (abs(abs(s[0]) - dims[0]) < 0.1 or abs(abs(s[0]) - 3) < 0.1)
            near = all(abs(ctr[k] - (box[k][0] + box[k][1]) / 2) < 0.6 for k in range(3))
            if same and near:
                n += 1
            else:
                keep.append(c)
        if b.get("cubes") is not None:
            if keep:
                b["cubes"] = keep
            else:
                b.pop("cubes")
    return n


def _puff_armor(doc, amount):
    """โมเดลอกแบบลายเกราะ: ดันส่วนที่นูนออกไปเท่าแผ่นเกราะ (เกราะของเกมพองออก 1) — ขอบที่ติดตัวไม่ขยับ (ไม่มีรอยแยก)"""
    if amount <= 0:
        return
    bones = doc["bones"]
    by = {b["name"]: b for b in bones}
    for b in bones:
        pm = b.get("poly_mesh")
        if pm and pm.get("positions"):
            for i, p in enumerate(pm["positions"]):
                w = AF._world(p, b, by)
                out = TORSO_Z - w[2]
                if out > 0.02:
                    k = min(1.0, out / 0.3)
                    pm["positions"][i] = [round(x, 5) for x in AF._unworld([w[0], w[1], w[2] - amount * k], b, by)]
        for c in b.get("cubes") or []:
            pts = [AF._world(p, b, by) for p in AF._cube_corners(c)]
            if pts and min(p[2] for p in pts) < TORSO_Z - 0.3:
                c["inflate"] = round(float(c.get("inflate") or 0) + amount, 4)


def preview_mesh(bones, tw=64, th=64):
    """bones ของโมเดลอก -> mesh เดียว พิกัดจริงบนตัว (ให้เว็บวาดบนหุ่น ติดกับ body) — uv แบบ normalized"""
    by = {b["name"]: b for b in bones}
    pm = {"normalized_uvs": True, "positions": [], "normals": [], "uvs": [], "polys": []}
    for b in bones:
        src = b.get("poly_mesh")
        if src and src.get("positions"):
            off = len(pm["positions"])
            pm["positions"] += [[round(x, 4) for x in AF._world(p, b, by)] for p in src["positions"]]
            uvs = src.get("uvs") or []
            uoff = len(pm["uvs"])
            pm["uvs"] += [list(u) for u in uvs]
            for poly in src.get("polys") or []:
                pm["polys"].append([[q[0] + off, 0, q[2] + uoff] for q in poly])
        for c in b.get("cubes") or []:
            m = cube_to_mesh(c, tw, th, [1, 1, 1])
            if not m:
                continue
            off = len(pm["positions"])
            pm["positions"] += [[round(x, 4) for x in AF._world(p, b, by)] for p in m["positions"]]
            pm["uvs"] += m["uvs"]
            for poly in m["polys"]:
                pm["polys"].append([[i + off, 0, i + off] for i in poly])
    pm["normals"] = [[0, 0, -1]]
    return pm if pm["polys"] else None


CHEST_MIN_DEPTH = 1.0      # โมเดลอกต้องนูนพ้นหน้าลำตัวอย่างน้อยเท่านี้ (อกทั่วไป 1.5-4)
CHEST_MIN_AREA = 6.0       # พื้นที่ส่วนที่นูนเกิน 0.5 หน่วย (ตารางหน่วย) — โบว์/จี้/เข็มกลัดเล็กกว่านี้มาก


def _all_points(bones):
    by = {b["name"]: b for b in bones}
    pts = []
    for b in bones:
        pts += [AF._world(p, b, by) for p in (b.get("poly_mesh") or {}).get("positions") or []]
        for c in b.get("cubes") or []:
            pts += [AF._world(p, b, by) for p in AF._cube_corners(c)]
    return pts


TORSO_FIT_X = 3.98         # ย่ออกให้กว้างไม่เกินนี้ (ลำตัว ±4 เว้นนิดเดียวกันภาพกระพริบกับขอบแขน)


def _x_only(c, b, by):
    """ลูกบาศก์นี้ (และ bone ทุกชั้นที่ครอบ) หมุนแค่แกน x ไหม — ใช่ = แกน x ในโมเดลตรงกับในโลก ย่อ x ตรง ๆ ได้"""
    def ok(r):
        return not r or (abs(r[1]) < 1e-9 and abs(r[2]) < 1e-9)
    if not ok(c.get("rotation")):
        return False
    n = 0
    while b is not None and n < 64:
        if not ok(b.get("rotation")):
            return False
        b, n = by.get(b.get("parent")), n + 1
    return True


def _narrow(bones, limit=TORSO_FIT_X):
    """อกกว้างเกินลำตัว -> ย่อแนวกว้าง (x) ทั้งชิ้นเท่ากันให้ไม่เกิน ±limit (รูปทรงเดิม แค่แคบลง)
    -> (กว้างเดิม, ตัวคูณ, ลูกบาศก์ที่ย่อไม่ได้) หรือ None (พอดีตัวอยู่แล้ว)
    ผู้ใช้ 18 พ.ย. 2026: chestV2 ชั้นนอกกว้าง ±5 (ลำตัว ±4) ทับขอบแขนด้านใน ดูเหมือนบัค"""
    by = {b["name"]: b for b in bones}
    pts = _all_points(bones)
    if not pts:
        return None
    wide = max(abs(p[0]) for p in pts)
    if wide <= TORSO_HALF + 0.05:
        return None
    k = limit / wide
    skipped = 0
    for b in bones:
        pm = b.get("poly_mesh")
        if pm and pm.get("positions"):
            new = []
            for p in pm["positions"]:
                w = AF._world(p, b, by)
                new.append([round(v, 5) for v in AF._unworld([w[0] * k, w[1], w[2]], b, by)])
            pm["positions"] = new
        for c in b.get("cubes") or []:
            if _x_only(c, b, by) and c.get("origin") and c.get("size"):
                o, sz = c["origin"], c["size"]
                c["origin"] = [round(o[0] * k, 5), o[1], o[2]]
                c["size"] = [round(sz[0] * k, 5), sz[1], sz[2]]
                if c.get("pivot"):
                    c["pivot"] = [round(c["pivot"][0] * k, 5), c["pivot"][1], c["pivot"][2]]
            else:
                skipped += 1
    return wide, k, skipped


def looks_like_chest(bones, orig_of=lambda n: n):
    """โมเดลนี้ (ไอเทม/ชุดในตู้) หน้าตาเป็น "โมเดลอก" ไหม — ไว้แนะนำให้ย้ายไปช่อง 🍒 (ใช้ได้ทั้งตู้เสื้อผ้าและไอเทมอก)"""
    try:
        field = build_field(bones)
        return bool(field) and chest_check(bones, field, orig_of)[0]
    except Exception:                                      # noqa: BLE001 — แค่คำแนะนำ ห้ามทำให้สร้างแอดออนพัง
        return False


def chest_check(bones, field, orig_of=lambda n: n):
    """ไฟล์นี้เหมือนโมเดลอกไหม -> (ใช่/ไม่, [เหตุผลที่ไม่เหมือน])
    ผู้ใช้เคยลากโบว์/สร้อย/ริบบิ้นใส่ช่องโมเดลอก (18 พ.ย. 2026) -> เกมวาดของพวกนั้นเป็น "อก" สีผิว งงว่าทำไมลายไม่มา
    group ชื่อ breast/boob/bust/bewb... = ใช่แน่ ๆ / นอกนั้นดู: นูนพ้นตัวพอไหม, ส่วนที่นูนใหญ่พอไหม, มีชิ้นที่หัว/ขาไหม"""
    import chestbounce as CB
    if any(b["name"] not in CB.STD and CB.BEWB_RE.match(orig_of(b["name"]) or b["name"]) for b in bones):
        return True, []
    why = []
    if field is None:
        why.append("ไม่นูนพ้นหน้าลำตัวเลย")
    else:
        raw = getattr(field, "raw_d", None) or field.d
        md = max(max(r) for r in raw)
        area = sum(1 for r in raw for v in r if v > 0.5) * field.D ** 2
        if md < CHEST_MIN_DEPTH:
            why.append(f"นูนพ้นตัวแค่ {md:.2f} หน่วย (อกทั่วไป 1.5-4)")
        if area < CHEST_MIN_AREA:
            why.append(f"ส่วนที่นูนเล็กมาก ({area:.1f} ตารางหน่วย) เหมือนของประดับชิ้นเล็ก")
    pts = _all_points(bones)
    if pts:
        if max(p[1] for p in pts) > TORSO_TOP + 2:
            why.append("มีชิ้นส่วนอยู่ที่หัว (สูงกว่าไหล่)")
        if min(p[1] for p in pts) < 10:
            why.append("มีชิ้นส่วนห้อยลงไปถึงขา")
    return not why, why


def _uv_skin_layout(bones, tw, th):
    """UV ของโมเดล (ที่มีรูปของตัวเอง) วางตามตำแหน่งลำตัวของสกินไหม — ใช่ = เปลี่ยนเป็นลายเกราะ/ชุดแบบสกินได้ถูกตำแหน่ง"""
    from bbmodel import SKIN_UV_RECTS
    rects = SKIN_UV_RECTS["body"]

    def inside(u, v):
        return any(x0 <= u <= x1 and y0 <= v <= y1 for x0, y0, x1, y1 in rects)
    n = ok = 0
    for b in bones:
        pm = b.get("poly_mesh")
        if pm and pm.get("uvs"):
            U = pm["uvs"]
            norm = pm.get("normalized_uvs")
            for poly in pm.get("polys") or []:
                us = [U[q[2]] for q in poly if q[2] < len(U)]
                if not us:
                    continue
                cu, cv = sum(x[0] for x in us) / len(us), sum(x[1] for x in us) / len(us)
                u, v = (cu * 64, (1 - cv) * 64) if norm else (cu * 64 / tw, cv * 64 / th)
                n += 1
                ok += inside(u, v)
        for c in b.get("cubes") or []:
            uv = c.get("uv")
            if isinstance(uv, list) and len(uv) == 2:
                n += 1
                ok += (round(uv[0] * 64 / tw), round(uv[1] * 64 / th)) in AF.SKIN_UV
            elif isinstance(uv, dict) and isinstance(uv.get("north"), dict):
                a, s = uv["north"]["uv"], uv["north"].get("uv_size") or [0, 0]
                n += 1
                ok += inside((a[0] + s[0] / 2) * 64 / tw, (a[1] + s[1] / 2) * 64 / th)
    return n > 0 and ok >= 0.7 * n


def merge_fields(fields):
    """หลายอก -> แผนที่ความนูนที่ "นูนสุดของทุกอก" ทีละจุด (ชิ้นที่ดันตามอกไม่ทะลุอกแบบไหนเลย)"""
    fields = [f for f in fields if f is not None]
    if len(fields) <= 1:
        return fields[0] if fields else None
    out = Field()
    for name in ("d", "raw_d"):
        grids = [getattr(f, name, None) or f.d for f in fields]
        setattr(out, name, [[max(g[j][i] for g in grids) for i in range(out.nx)] for j in range(out.ny)])
    out.side_p = [max(f.side_p[j] for f in fields) for j in range(out.ny)]
    out.side_n = [max(f.side_n[j] for f in fields) for j in range(out.ny)]

    def union(boxes):
        boxes = [b for b in boxes if b]
        return (min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)) if boxes else None
    out.box = union([f.box for f in fields])
    out.raw_box = union([getattr(f, "raw_box", None) or f.box for f in fields])
    return out


def analyze_all(models, conf):
    """ทุกไฟล์ในช่องโมเดลอก -> ผลของ "อกหลัก" (อกเริ่มต้น/ไฟล์ล่าสุด — หน้าเว็บ/พรีวิวใช้อันนี้) + รายการอกทุกแบบ
    res["all"] = ผลเต็มของทุกไฟล์ (เลขในเกม = value) · res["chests"] = รายการย่อ (ไว้โชว์ในเว็บ)
    res["field"] = นูนสุดของทุกอกที่ใช้ได้ (ชิ้นที่ดันตามอกไม่ทะลุอกแบบไหนเลย) · res["default_value"] = อกตอนเข้าเกม (0 = ไม่ใส่)"""
    cfg, _ = load_settings(models)
    files = model_files(models)
    if not files:
        res = analyze(models, conf)
        res.update(all=[], chests=[], default_value=0)
        return res
    by_name = sorted(files, key=lambda p: p.name.lower())[:MAX_CHESTS]   # ลำดับไฟล์คงที่ -> ชื่อในแพ็กคงที่
    results = []
    for i, fp in enumerate(by_name):
        r = analyze(models, conf, fp, i)
        r["path_mtime"] = fp.stat().st_mtime
        results.append(r)
    good = [r for r in results if r["status"] in ("ok", "warn") and r.get("part")]
    want = cfg["default_chest"]
    if want in ("off", ""):
        main = (good or results)[0]
        default = None
    else:
        default = next((r for r in good if r["file"] == want), None) or (
            max(good, key=lambda r: r["path_mtime"]) if good else None)
        main = default or max(results, key=lambda r: r["path_mtime"])
    res = dict(main)
    res["all"] = results
    res["default_file"] = default["file"] if default else ""
    res["chests"] = [{"file": r["file"], "status": r["status"], "summary": r.get("summary"), "not_chest": r.get("not_chest") or [],
                      "default": bool(default) and r["file"] == default["file"]} for r in results]
    if len(files) > MAX_CHESTS:
        res["report"] = list(res["report"]) + [{"level": "warn", "msg": f"ช่องโมเดลอกใส่ได้ {MAX_CHESTS} แบบ — "
                                                                       f"ใช้ {MAX_CHESTS} ไฟล์แรกตามชื่อ"}]
    if len(good) > 1:
        res["field"] = merge_fields([r.get("field") for r in good])
        res["report"] = list(res["report"]) + [{"level": "info", "msg": f"มีอก {len(good)} แบบ — ในเกมเลือก/ปิดได้ที่ตู้เสื้อผ้า หมวด \"อก\" · "
                                                                       "ชิ้นที่ดันตามอกใช้ทรงที่นูนสุดของทุกแบบ (ไม่ทะลุอกแบบไหน)"}]
    return res


def analyze(models, conf, path=None, idx=0):
    """อ่านช่องโมเดลอก 1 ไฟล์ (path ไม่ใส่ = ไฟล์ล่าสุด) -> ผล (status/report/settings) + field + ชิ้นอก + ไฟล์ geometry
    idx = อกแบบที่เท่าไหร่ (0 = ชื่อไฟล์ในแพ็กแบบเดิม · 1, 2, ... = ต่อท้ายชื่อ ให้หลายแบบอยู่ด้วยกันได้)
    status: "none" (ยังไม่ใส่) / "disabled" / "rejected" (ไม่เหมือนโมเดลอก — ยังไม่ใช้) / "ok" / "warn" / "error"
    "texture": "skin" (ค่าเริ่มต้น) = ใช้ลายของสกินที่ใส่อยู่ / "own" = ใช้รูปที่ฝังในไฟล์ .bbmodel"""
    import base64
    import bbmodel
    import geometry as G
    from common import png_size
    ns = conf["namespace"]
    cfg, warns = load_settings(models)
    res = {"status": "none", "report": [], "settings": cfg, "file": None, "field": None, "skin_bones": None,
           "files": {}, "part": None, "preview": None, "preview_tex": None, "summary": None,
           "ext": cfg["skin_follow_items"], "not_chest": []}
    rep = res["report"]
    for w in warns:
        rep.append({"level": "warn", "msg": "ไฟล์ตั้งค่า: " + w})
    files = model_files(models)
    if not files:
        rep.append({"level": "info", "msg": "ยังไม่ได้ใส่โมเดลอก — ลากไฟล์ .bbmodel / .geo.json ของ \"อก\" มาวางที่ช่อง 🍒 โมเดลอก "
                                            "(โบว์/สร้อย/ชุด/ผม ใส่ที่ \"เพิ่มโมเดลใหม่\" ด้านล่าง)"})
        return res
    path = path or files[0]
    res["file"] = path.name
    own = cfg["texture"] == "own"
    tex_bytes, tw, th = None, 64, 64
    try:
        if path.suffix.lower() == ".bbmodel":
            raw = json.loads(path.read_text("utf-8-sig"))
            r0 = raw.get("resolution") or {}
            bb = None
            if own:
                bb = bbmodel.convert(path, False, ())
                if bb["texture"] and png_size(bb["texture"]):
                    tex_bytes, tw, th = bb["texture"], bb["texture_width"], bb["texture_height"]
                    rep.append({"level": "fix", "msg": "ลายอก = รูปที่ฝังในไฟล์โมเดล (ตั้งไว้ \"texture\": \"own\")"})
                else:
                    own = False
                    rep.append({"level": "warn", "msg": "ตั้งให้ใช้รูปของโมเดล แต่ในไฟล์ไม่มีรูปฝังอยู่ -> ใช้ลายสกินแทน"})
            if not own:
                bb = bbmodel.convert(path, False, (), data=_skinize_bbmodel(raw))
                if raw.get("textures"):
                    rep.append({"level": "info", "msg": "รูปที่ฝังในไฟล์ไม่ได้ใช้ — อกใช้ลายของสกินที่ใส่อยู่ "
                                                        "(อยากใช้รูปของโมเดล: ⚙ ตั้งค่า > ลายของอก)"})
                if (r0.get("width") or 16) != 64:
                    rep.append({"level": "fix", "msg": f"โปรเจกต์ Blockbench ขนาด UV {r0.get('width')}x{r0.get('height')} "
                                                       "-> แปลง UV เป็นสัดส่วนของสกินให้เอง (ใช้กับสกิน 64 ถึง 4096 ได้หมด)"})
            geo = {"bones": bb["bones"], "texture_width": tw, "texture_height": th, "extra_count": 0}
        else:
            if own:
                own = False
                rep.append({"level": "warn", "msg": "ใช้รูปของโมเดลได้เฉพาะไฟล์ .bbmodel (รูปฝังในไฟล์) — .geo.json ใช้ลายสกิน"})
            geo = G.load_geometry(path)
            gw, gh = geo["texture_width"], geo["texture_height"]
            _scale_json_uvs(geo["bones"], gw, gh)
            if gw != 64:
                rep.append({"level": "fix", "msg": f"โมเดลตั้งขนาดรูป {gw}x{gh} -> แปลง UV เป็นสัดส่วนของสกินให้เอง"})
            geo["texture_width"] = geo["texture_height"] = 64
        bones, name_map, grep = G.fix_geometry(geo, "body", "cm_", False, png_size(tex_bytes) if own else None)
        rep.extend(r for r in grep if r["level"] in ("warn", "error"))
        bones, skin = G.split_skin_parts(bones)
        if own:
            skin = bones                                  # ชิ้นที่มีรูป = ตัวอก (ชิ้นที่ไม่มีรูปในไฟล์ไม่ใช้)
        elif not skin and G.has_content(bones):
            bones, skin = G.all_to_skin(bones)
    except (ValueError, OSError, KeyError, TypeError, IndexError) as e:
        rep.append({"level": "error", "msg": f"อ่านโมเดลอกไม่ได้: {e}"})
        res["status"] = "error"
        return res
    rev = {v: k for k, v in name_map.items()}
    dropped = _drop_body_cubes(skin or [])
    if dropped:
        rep.append({"level": "fix", "msg": f"ลูกบาศก์ขนาดเท่าตัวผู้เล่นพอดี {dropped} ชิ้น (โครงตัวละครที่ติดมา) ไม่วาด "
                                           "— ซ้อนกับตัวจริงแล้วภาพกระพริบ"})
    skin = [b for b in skin or [] if b.get("cubes") or (b.get("poly_mesh") or {}).get("polys")
            or any(c.get("parent") == b["name"] for c in skin)]
    if not skin or not any(b.get("cubes") or (b.get("poly_mesh") or {}).get("polys") for b in skin):
        if dropped:                                   # มีแต่ลูกบาศก์เท่าตัวผู้เล่น = ชุด/สกิน (เช่นชุด V1) ไม่ใช่อก -> ให้ย้ายออกได้
            res["not_chest"] = ["มีแต่ลูกบาศก์ขนาดเท่าตัวผู้เล่น เหมือนชุด/สกิน ไม่ใช่อก"]
            rep.insert(0, {"level": "error", "msg": "ไฟล์นี้ไม่ใช่โมเดลอก (มีแต่ลูกบาศก์ขนาดเท่าตัวผู้เล่น เหมือนชุด/สกิน) -> ยังไม่ใช้ · "
                                                    "ชุดให้ใส่ที่ \"เพิ่มโมเดลใหม่\" ด้านล่าง (กด ➡ ย้ายไปเป็นชิ้นปกติ)"})
            res["status"] = "rejected"
            return res
        rep.append({"level": "error", "msg": "ไม่พบชิ้นส่วนในโมเดลอก (ไฟล์ว่าง)"})
        res["status"] = "error"
        return res
    if cfg["fit_width"]:                                  # 📏 ก่อน fit_body: ลายของอกคิดจากตำแหน่งหลังย่อแล้ว
        nr = _narrow(skin)
        if nr:
            wide, k, skipped = nr
            rep.append({"level": "fix", "msg": f"📏 อกกว้างเกินตัว (±{wide:.2f} — ลำตัว ±4) -> ย่อแนวกว้างให้พอดีตัว ±{TORSO_FIT_X:g} "
                                               f"(x{k:.2f}) ไม่ทับแขน รูปทรงเดิม — ปิดได้ที่ ⚙ ตั้งค่า"
                                               + (f" · ลูกบาศก์ที่หมุนหลายแกน {skipped} ชิ้นย่อไม่ได้" if skipped else "")})
    if cfg["fit_body"] and not own:                       # (fit_body เขียน UV ใหม่ตามสกิน — ใช้กับรูปของโมเดลไม่ได้)
        pieces, moved = AF.fit_body(skin)
        if pieces:
            rep.append({"level": "fix", "msg": f"🧩 อกพอดีตัว: {pieces} ชิ้น · ดึงจุดที่โผล่ทะลุไหล่/หลังกลับเข้าตัว {moved} จุด"})
    field = build_field(skin)
    res["skin_bones"] = skin
    res["preview"] = preview_mesh(skin, tw, th)
    if own and tex_bytes:
        res["preview_tex"] = "data:image/png;base64," + base64.b64encode(tex_bytes).decode()
    if field is not None:
        res["summary"] = field.summary()
    # ── ไฟล์นี้เหมือนโมเดลอกไหม (กันลากโบว์/สร้อย/ผมมาใส่ผิดช่อง) ──
    looks, why = chest_check(skin, field, lambda n: rev.get(n, n))
    res["not_chest"] = why
    if not looks and path.name not in [x.strip() for x in cfg["force_file"].split("|")]:
        rep.insert(0, {"level": "error", "msg": "ไฟล์นี้ไม่เหมือนโมเดลอก (" + " · ".join(why) + ") -> ยังไม่ใช้ · "
                                                "ช่อง 🍒 ใส่ได้เฉพาะโมเดลอก — โบว์/สร้อย/ชุด/ผม ให้ใส่ที่ \"เพิ่มโมเดลใหม่\" ด้านล่าง "
                                                "(กด ➡ ย้ายไปเป็นชิ้นปกติ) · ถ้าเป็นอกจริง กด \"ใช้เป็นโมเดลอกอยู่ดี\""})
        res["status"] = "rejected"
        return res
    if not looks:
        rep.append({"level": "warn", "msg": "ไฟล์นี้ไม่ค่อยเหมือนโมเดลอก (" + " · ".join(why) + ") แต่ตั้งให้ใช้อยู่ดี"})
    if field is None:
        rep.append({"level": "warn", "msg": "โมเดลนี้ไม่นูนพ้นหน้าลำตัว (z -2) — ไม่มีอะไรต้องดัน (ยังวาดโมเดลให้ตามปกติ)"})
    else:
        res["field"] = field
        sm = res["summary"]
        rep.append({"level": "info", "msg": f"อกนูนพ้นตัวสูงสุด {sm['max_depth']:g} หน่วย · กว้าง x {sm['x'][0]:g} ถึง "
                                            f"{sm['x'][1]:g} · สูง y {sm['y'][0]:g} ถึง {sm['y'][1]:g}"})
    if not cfg["enabled"]:
        res["status"] = "disabled"
        rep.append({"level": "fix", "msg": "ปิดช่องโมเดลอกไว้ (enabled = false) — ไม่วาดอก ไม่ดันอะไร"})
        res["field"] = None
        return res
    sfx = str(idx) if idx else ""
    sid = f"geometry.{ns}.chest_model{sfx}"
    rel = f"RP/models/entity/{ns}/chest_model{sfx}.geo.json"

    def geo_file(i, b, w, h):
        return {"format_version": "1.16.0", "minecraft:geometry": [
            {"description": {"identifier": i, "texture_width": w, "texture_height": h, "visible_bounds_width": 3,
                             "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1.5, 0]}, "bones": b}]}
    puff = (f" · ตอนเป็นเกราะดันออก {cfg['armor_puff']:g} ให้อยู่บนแผ่นเกราะ" if cfg["armor_puff"] else "")
    if own:
        tex_path = f"textures/{ns}/chest_model{sfx}"
        res["files"][f"RP/{tex_path}.png"] = tex_bytes
        layout = _uv_skin_layout(skin, tw, th)
        if cfg["follow_armor"] and layout:
            # UV วางตามสกิน -> เปลี่ยนเป็นลายเกราะ/ชุดแบบสกินได้ (โมเดลลายเกราะ = UV แปลงไปรูปเกราะ 64x32)
            plain, armor = f"{sid}.chest", f"{sid}.chest.armor"
            adoc = geo_file(armor, AF.armor_copy(skin, tw, th), 64, 32)["minecraft:geometry"][0]
            _puff_armor(adoc, cfg["armor_puff"])
            res["files"][rel] = {"format_version": "1.16.0", "minecraft:geometry": [
                geo_file(plain, skin, tw, th)["minecraft:geometry"][0], adoc]}
            res["part"] = {"key": "aw_chest" + sfx, "geo": sid, "groups": {"chest": {"plain": plain, "armor": armor}},
                           "own": tex_path, "layer": ["chest"] if cfg["armor_puff"] > 0 else []}
            rep.append({"level": "fix", "msg": "🛡 ใส่เกราะของเกม/ชุดแบบสกินทับ -> อกเปลี่ยนเป็นลายเกราะ/ชุดนั้น" + puff})
        else:
            res["files"][rel] = geo_file(sid, skin, tw, th)
            res["part"] = {"key": "aw_chest" + sfx, "geo": sid, "groups": None, "own": tex_path}
            if cfg["follow_armor"]:
                rep.append({"level": "info", "msg": "UV ของโมเดลไม่ได้วางตามตำแหน่งสกิน -> ใส่เกราะทับ อกยังเป็นลายของโมเดล "
                                                    "(อยากให้เปลี่ยนตามเกราะ: ใช้ลายสกิน หรือวาง UV ตามสกิน)"})
    elif cfg["follow_armor"]:
        docs, groups = AF.make(sid, skin, geo_file)
        for d in docs:
            if groups.get("chest") and d["description"]["identifier"] == groups["chest"]["armor"]:
                _puff_armor(d, cfg["armor_puff"])
        res["files"][rel] = {"format_version": "1.16.0", "minecraft:geometry": docs}
        # ชั้นเกราะ (รอบ 6): อกสกินวาดอยู่ข้างใต้เสมอ + อกลายเกราะ (พองออก armor_puff) ทับอีกชั้นตอนใส่เกราะ
        #   ผู้ใช้ 19 พ.ย. 2026: "โมเดลอกข้างในหายเวลาใส่เกราะโซ่" — เกราะโซ่มีรูโปร่ง เดิมเปลี่ยนทั้งอกเป็นลายเกราะ
        #   (พอง 0 = ชั้นซ้อนที่เดียวกันจะกระพริบ -> เปลี่ยนทั้งอกแบบเดิม)
        res["part"] = {"key": "aw_chest" + sfx, "geo": sid, "groups": groups,
                       "layer": ["chest"] if cfg["armor_puff"] > 0 and "chest" in groups else []}
        rep.append({"level": "fix", "msg": "🛡 ใส่เกราะของเกม/ชุดแบบสกินทับ -> อกเปลี่ยนเป็นลายเกราะ/ชุดนั้น "
                                           f"({', '.join(groups)})" + puff})
    else:
        res["files"][rel] = geo_file(sid, skin, 64, 64)
        res["part"] = {"key": "aw_chest" + sfx, "geo": sid, "groups": None}
    if not own:
        rep.append({"level": "fix", "msg": "ลายอก = สกินที่ใส่อยู่: สกินจริง (64/128) · สกิน HD ในตู้ (ถึง 4096) · "
                                           "ชุดในตู้ที่วาดแค่ชุด — UV เป็นสัดส่วน ใช้ได้ทุกขนาด"})
    if not cfg["wrap"]:
        res["field"] = None
        rep.append({"level": "info", "msg": "ปิดการดัน accessories ไว้ (wrap = false) — ชิ้นอื่นจะไม่ถูกดันตามอก"})
    res["status"] = "warn" if any(r["level"] in ("warn", "error") for r in rep) else "ok"
    return res
