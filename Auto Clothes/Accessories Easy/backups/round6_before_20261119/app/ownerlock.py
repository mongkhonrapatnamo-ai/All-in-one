"""
ownerlock.py — 🎮 ล็อกเจ้าของ (ชื่อผู้เล่น Xbox / gamertag)
================================================================
ใส่ชื่อ Xbox ของเจ้าของไว้ -> ในเกมคนอื่นที่ไม่ใช่เจ้าของ "ใส่ไม่ได้"
  - เกราะ/หมวก/ชุด/ชุดช่องโล่: ใส่ปุ๊บ สคริปต์ถอดออกคืนเข้ากระเป๋า (กระเป๋าเต็ม = ทิ้งไว้ที่พื้น) + ขึ้นข้อความ
  - ตู้เสื้อผ้า: คนอื่นเปิดเมนูไม่ได้ และชุดในตู้ที่ใส่อยู่ถูกถอด
ตั้งได้ 2 ที่:
  [1] ⚙ ตั้งค่าแอดออน > "ล็อกเจ้าของ (Xbox)" = ทุกไอเทม + ตู้เสื้อผ้า  (config: owner_lock, owner_names)
  [2] แท็บ ค่าไอเทม > ล็อกเจ้าของ = เฉพาะชิ้นนั้น  ("owner_lock": {"enabled": true, "owners": ["ชื่อ"]})
      ชิ้นที่ติ๊กแต่ไม่ใส่ชื่อ -> ใช้ชื่อจาก [1]
เทียบชื่อแบบไม่สนตัวพิมพ์เล็ก/ใหญ่ ช่องว่าง และ # (ชื่อ Xbox แบบใหม่ Name#1234 ในเกมขึ้นเป็น Name1234)
"""
import re

DEFAULT = {"enabled": False, "owners": []}
MAX_NAMES = 20
NAME_RE = re.compile(r"^[^\"\\<>]{1,24}$")


def clean_names(raw, warns=None, where="owner_lock.owners"):
    """"a, b" หรือ ["a","b"] -> ["a","b"] (ตัดซ้ำ/ว่าง)"""
    if isinstance(raw, str):
        raw = re.split(r"[,\n;]", raw)
    if not isinstance(raw, list):
        if warns is not None:
            warns.append(f"{where} ต้องเป็นรายชื่อ เช่น [\"ชื่อXbox\"] — ข้ามไป")
        return []
    out, seen = [], set()
    for n in raw:
        n = str(n).strip()
        if not n:
            continue
        if not NAME_RE.match(n):
            if warns is not None:
                warns.append(f"{where}: ชื่อ '{n[:30]}' ยาวเกิน 24 ตัวหรือมีตัวอักษรต้องห้าม — ข้ามไป")
            continue
        k = norm(n)
        if k and k not in seen:
            seen.add(k)
            out.append(n)
    return out[:MAX_NAMES]


def norm(name):
    return re.sub(r"[\s#]", "", str(name)).lower()


def clean(raw, warns=None, where="owner_lock"):
    out = dict(DEFAULT, owners=[])
    if isinstance(raw, bool):
        out["enabled"] = raw
        return out
    if not isinstance(raw, dict):
        if warns is not None:
            warns.append(f"{where} ต้องเป็น {{\"enabled\": true, \"owners\": [\"ชื่อXbox\"]}} — ข้ามไป")
        return out
    out["enabled"] = bool(raw.get("enabled", False))
    out["owners"] = clean_names(raw.get("owners", []), warns, where + ".owners")
    return out


def addon_owners(conf):
    """ชื่อเจ้าของของทั้งแอดออน (⚙ ตั้งค่า) — None = ไม่ได้ล็อกทั้งแอดออน"""
    names = clean_names(conf.get("owner_names") or [])
    return names if conf.get("owner_lock") and names else None


def item_owners(cfg, conf):
    """รายชื่อเจ้าของของไอเทมนี้ / None = ไม่ล็อก"""
    ol = cfg.get("owner_lock") or DEFAULT
    if ol.get("enabled"):
        names = ol.get("owners") or clean_names(conf.get("owner_names") or [])
        if names:
            return names
    return addon_owners(conf)
