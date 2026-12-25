"""
accounts.py — บัญชีผู้ใช้ของเว็บสาธารณะ (สมัคร / เข้าสู่ระบบ / เปลี่ยนชื่อ-รหัส / ลืมรหัส -> ลิงก์ทางเมล)
================================================================
เก็บใน data/public/accounts.db (SQLite มากับ Python ไม่ต้องลงเพิ่ม)
  - รหัสผ่านเก็บแบบ scrypt + salt (ไม่เก็บตัวจริง ใครเปิดไฟล์ก็อ่านรหัสไม่ได้)
  - session / ลิงก์รีเซ็ต เก็บแค่ค่า hash (ไฟล์หลุดก็เอาไปใช้แทนไม่ได้)
  - ลิงก์รีเซ็ตใช้ได้ครั้งเดียว หมดอายุใน 30 นาที
"""
import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "public" / "accounts.db"
SESSION_DAYS = 14
RESET_MINUTES = 30
USER_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
_lock = threading.Lock()


class AuthError(ValueError):
    """ข้อความผิดพลาดที่ส่งให้ผู้ใช้เห็นได้"""


def _db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            pw TEXT NOT NULL,
            created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS resets (
            token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0);
    """)
    return c


def _h(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(pw):
    salt = secrets.token_bytes(16)
    d = hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${d.hex()}"


def check_password(pw, stored):
    try:
        _, salt, d = stored.split("$")
        got = hashlib.scrypt(pw.encode("utf-8"), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got.hex(), d)
    except (ValueError, TypeError):
        return False


def _check_username(u):
    u = str(u or "").strip()
    if not USER_RE.match(u):
        raise AuthError("ชื่อผู้ใช้ต้องเป็นภาษาอังกฤษ/ตัวเลข/ขีดล่าง 3-20 ตัว")
    return u


def _check_email(e):
    e = str(e or "").strip()
    if len(e) > 254 or not EMAIL_RE.match(e):
        raise AuthError("อีเมลไม่ถูกต้อง")
    return e


def _check_password(p):
    p = str(p or "")
    if len(p) < 8 or len(p) > 200:
        raise AuthError("รหัสผ่านต้องยาว 8 ตัวขึ้นไป")
    return p


def public_user(row):
    return {"id": row["id"], "username": row["username"], "email": row["email"]}


# ─────────────────────────────────────────────────────────────
# สมัคร / เข้าสู่ระบบ / session
# ─────────────────────────────────────────────────────────────
def signup(username, email, password):
    u, e, p = _check_username(username), _check_email(email), _check_password(password)
    pw = hash_password(p)
    with _lock, _db() as c:
        if c.execute("SELECT 1 FROM users WHERE username=?", (u,)).fetchone():
            raise AuthError("ชื่อผู้ใช้นี้มีคนใช้แล้ว")
        if c.execute("SELECT 1 FROM users WHERE email=?", (e,)).fetchone():
            raise AuthError("อีเมลนี้สมัครไว้แล้ว — ลืมรหัสผ่านกด 'ลืมรหัสผ่าน'")
        cur = c.execute("INSERT INTO users(username,email,pw,created) VALUES(?,?,?,?)", (u, e, pw, time.time()))
        return cur.lastrowid


def login(name_or_email, password):
    key = str(name_or_email or "").strip()
    with _db() as c:
        row = c.execute("SELECT * FROM users WHERE username=? OR email=?", (key, key)).fetchone()
    # เช็กรหัสเสมอ (แม้ไม่มีบัญชี) -> ใช้เวลาเท่ากัน เดาไม่ได้ว่ามีชื่อนี้ไหม
    ok = check_password(str(password or ""), row["pw"] if row else hash_password("x" * 12))
    if not row or not ok:
        raise AuthError("ชื่อผู้ใช้/อีเมล หรือรหัสผ่านไม่ถูกต้อง")
    return row["id"]


def new_session(user_id):
    token = secrets.token_urlsafe(32)
    with _lock, _db() as c:
        c.execute("DELETE FROM sessions WHERE expires < ?", (time.time(),))
        c.execute("INSERT INTO sessions(token,user_id,expires) VALUES(?,?,?)",
                  (_h(token), user_id, time.time() + SESSION_DAYS * 86400))
    return token


def session_user(token):
    if not token:
        return None
    with _db() as c:
        row = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
                        "WHERE s.token=? AND s.expires > ?", (_h(token), time.time())).fetchone()
    return row


def end_session(token):
    if token:
        with _lock, _db() as c:
            c.execute("DELETE FROM sessions WHERE token=?", (_h(token),))


def end_all_sessions(user_id, keep=None):
    with _lock, _db() as c:
        c.execute("DELETE FROM sessions WHERE user_id=? AND token != ?", (user_id, _h(keep) if keep else ""))


# ─────────────────────────────────────────────────────────────
# แก้บัญชี (ต้องใส่รหัสผ่านปัจจุบัน)
# ─────────────────────────────────────────────────────────────
def update_account(user_id, current_password, username=None, email=None, new_password=None, keep_token=None):
    with _db() as c:
        row = c.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    if not row or not check_password(str(current_password or ""), row["pw"]):
        raise AuthError("รหัสผ่านปัจจุบันไม่ถูกต้อง")
    changes = {}
    if username and username != row["username"]:
        changes["username"] = _check_username(username)
    if email and email.lower() != row["email"].lower():
        changes["email"] = _check_email(email)
    if new_password:
        changes["pw"] = hash_password(_check_password(new_password))
    if not changes:
        raise AuthError("ไม่มีอะไรเปลี่ยน")
    with _lock, _db() as c:
        if "username" in changes and c.execute("SELECT 1 FROM users WHERE username=? AND id!=?",
                                               (changes["username"], user_id)).fetchone():
            raise AuthError("ชื่อผู้ใช้นี้มีคนใช้แล้ว")
        if "email" in changes and c.execute("SELECT 1 FROM users WHERE email=? AND id!=?",
                                            (changes["email"], user_id)).fetchone():
            raise AuthError("อีเมลนี้มีบัญชีอื่นใช้แล้ว")
        sets = ", ".join(f"{k}=?" for k in changes)
        c.execute(f"UPDATE users SET {sets} WHERE id=?", (*changes.values(), user_id))
    if "pw" in changes:
        end_all_sessions(user_id, keep=keep_token)            # เปลี่ยนรหัส -> เครื่องอื่นหลุดหมด
    return sorted(k if k != "pw" else "password" for k in changes)


# ─────────────────────────────────────────────────────────────
# ลืมรหัสผ่าน: ลิงก์ทางเมล (ใช้ได้ครั้งเดียว 30 นาที) -> ตั้งรหัสใหม่ / เปลี่ยนชื่อผู้ใช้ได้ด้วย
# ─────────────────────────────────────────────────────────────
def start_reset(email):
    """-> (user row, token) หรือ None ถ้าไม่มีบัญชี (หน้าเว็บตอบเหมือนกันทุกกรณี ไม่บอกว่ามีอีเมลนี้ไหม)"""
    e = str(email or "").strip()
    with _db() as c:
        row = c.execute("SELECT * FROM users WHERE email=?", (e,)).fetchone()
    if not row:
        return None
    token = secrets.token_urlsafe(32)
    with _lock, _db() as c:
        c.execute("DELETE FROM resets WHERE expires < ? OR user_id=?", (time.time(), row["id"]))
        c.execute("INSERT INTO resets(token,user_id,expires) VALUES(?,?,?)",
                  (_h(token), row["id"], time.time() + RESET_MINUTES * 60))
    return row, token


def reset_info(token):
    with _db() as c:
        row = c.execute("SELECT u.* FROM resets r JOIN users u ON u.id = r.user_id "
                        "WHERE r.token=? AND r.expires > ? AND r.used=0", (_h(str(token or "")), time.time())).fetchone()
    return row


def finish_reset(token, new_password, new_username=None):
    row = reset_info(token)
    if not row:
        raise AuthError("ลิงก์นี้หมดอายุหรือใช้ไปแล้ว — ขอลิงก์ใหม่ได้ที่ 'ลืมรหัสผ่าน'")
    pw = hash_password(_check_password(new_password))
    uname = _check_username(new_username) if new_username and new_username != row["username"] else None
    with _lock, _db() as c:
        if uname and c.execute("SELECT 1 FROM users WHERE username=? AND id!=?", (uname, row["id"])).fetchone():
            raise AuthError("ชื่อผู้ใช้นี้มีคนใช้แล้ว")
        c.execute("UPDATE users SET pw=?" + (", username=?" if uname else "") + " WHERE id=?",
                  (pw, uname, row["id"]) if uname else (pw, row["id"]))
        c.execute("UPDATE resets SET used=1 WHERE token=?", (_h(token),))
    end_all_sessions(row["id"])
    return row["id"]


# ─────────────────────────────────────────────────────────────
# หน้าผู้ดูแล (เจ้าของเครื่องเท่านั้น) — รหัสผ่านของทุกคนเก็บแบบ hash อ่านย้อนไม่ได้ (เจ้าของก็ดูไม่ได้)
#   ทำได้: ดูรายชื่อ/อีเมล, ตั้งรหัสใหม่ให้, ลบบัญชี, เข้าดูพื้นที่ของบัญชีนั้น
# ─────────────────────────────────────────────────────────────
def list_users():
    with _db() as c:
        rows = c.execute("SELECT u.id, u.username, u.email, u.created, "
                         "(SELECT COUNT(*) FROM sessions s WHERE s.user_id=u.id AND s.expires > ?) AS sessions "
                         "FROM users u ORDER BY u.id", (time.time(),)).fetchall()
    return [dict(r) for r in rows]


def get_user(user_id):
    with _db() as c:
        return c.execute("SELECT * FROM users WHERE id=?", (int(user_id),)).fetchone()


def admin_set_password(user_id, new_password):
    pw = hash_password(_check_password(new_password))
    with _lock, _db() as c:
        if not c.execute("UPDATE users SET pw=? WHERE id=?", (pw, int(user_id))).rowcount:
            raise AuthError("ไม่พบบัญชีนี้")
    end_all_sessions(int(user_id))


def delete_user(user_id):
    with _lock, _db() as c:
        c.execute("DELETE FROM sessions WHERE user_id=?", (int(user_id),))
        c.execute("DELETE FROM resets WHERE user_id=?", (int(user_id),))
        if not c.execute("DELETE FROM users WHERE id=?", (int(user_id),)).rowcount:
            raise AuthError("ไม่พบบัญชีนี้")


# ─────────────────────────────────────────────────────────────
# กันเดารหัส / กันยิงเมลรัว ๆ (จำในแรม)
# ─────────────────────────────────────────────────────────────
class RateLimit:
    def __init__(self, limit, window):
        self.limit, self.window, self.hits, self.lock = limit, window, {}, threading.Lock()

    def hit(self, key):
        now = time.time()
        with self.lock:
            q = [t for t in self.hits.get(key, []) if now - t < self.window]
            if len(q) >= self.limit:
                self.hits[key] = q
                return False
            q.append(now)
            self.hits[key] = q
            if len(self.hits) > 5000:                      # กันโตไม่จำกัด
                self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < self.window}
            return True
