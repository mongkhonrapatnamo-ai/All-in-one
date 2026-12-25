"""
public_server.py — เว็บสาธารณะ: ให้คนอื่นสมัครบัญชีแล้วใช้ AddonWeb ผ่านลิงก์ (Cloudflare Tunnel)
================================================================
รัน: ดับเบิลคลิก START_PUBLIC.bat  (หรือ python app/public_server.py --tunnel)
  [1] ด่านหน้า (พอร์ต 8790 เฉพาะในเครื่อง): สมัคร / เข้าสู่ระบบ / ลืมรหัส (ลิงก์ทาง Gmail) / แก้บัญชี
  [2] แต่ละบัญชีได้ "พื้นที่ของตัวเอง" data/public/users/<id>/ (โมเดล "Moonveil Bunny"/ แอดออน output/ ไม่ปนกัน)
      -> เปิดโปรแกรม AddonWeb แยกให้ทีละบัญชี (โหมด sandbox: เปิดเกม/โฟลเดอร์/VS Code ในเครื่องเจ้าของไม่ได้)
      ไม่ได้ใช้นาน -> ปิดเองคืนแรม / คนใช้พร้อมกันเกินกำหนด -> ปิดของคนที่ว่างนานสุด
  [3] Cloudflare quick tunnel (--tunnel): ได้ลิงก์ https://xxxx.trycloudflare.com ส่งให้คนอื่น (เครื่องต้องเปิดอยู่)
เว็บของเจ้าของเอง (START.bat พอร์ต 8780) ยังทำงานแยกกันตามเดิม
"""
import http.client
import json
import mimetypes
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
import accounts as AC                                  # noqa: E402
import mailer                                          # noqa: E402

MODELS_DIRNAME = "Moonveil Bunny"                      # ต้องตรงกับ common.MODELS_DIRNAME (ไม่ import common: จะตั้ง log/โฟลเดอร์ของเจ้าของ)

ROOT = APP.parent
PUB = ROOT / "data" / "public"
USERS = PUB / "users"
WEB = APP / "web"
CONF_FILE = PUB / "public.json"
URL_FILE = PUB / "public_url.txt"
DEFAULTS = {"port": 8790, "max_workers": 6, "idle_minutes": 20, "quota_mb": 300, "public_url": "",
            "owners": [],              # ชื่อบัญชีเจ้าของเว็บ -> เปิดหน้าผู้ดูแลจากเว็บจริงได้ที่ /owner (เช่น จากมือถือ)
            "proxy": "cloudflare",     # "cloudflare" = เปิดจากคอมด้วย tunnel / "caddy" = เซิร์ฟเวอร์ Oracle (deploy/oracle)
            "tunnel_token": ""}        # ลิงก์ถาวรชื่อร้าน: token ของ Cloudflare Tunnel (ต้องมีโดเมน) + ใส่ public_url ให้ตรง
COOKIE = "aw_sess"
MAX_BODY = 60 * 1024 * 1024

WORKER_KEY = secrets.token_urlsafe(24)       # รหัสลับระหว่างด่านหน้ากับโปรแกรมของบัญชี (โปรแกรมอื่นในเครื่องยิงตรงไม่ได้)

LOGIN_LIMIT = AC.RateLimit(10, 600)          # เดารหัส: 10 ครั้ง / 10 นาที ต่อ IP
ACCOUNT_LIMIT = AC.RateLimit(8, 900)         # เดารหัสของบัญชีเดียวจากหลาย IP: 8 ครั้ง / 15 นาที
SIGNUP_LIMIT = AC.RateLimit(5, 3600)         # สมัคร: 5 บัญชี / ชม. ต่อ IP
MAIL_LIMIT = AC.RateLimit(3, 900)            # ขอเมลรีเซ็ต: 3 ครั้ง / 15 นาที ต่อ IP และต่ออีเมล


def log(msg, *a):
    print(time.strftime("%H:%M:%S"), msg % a if a else msg, flush=True)


def load_conf():
    PUB.mkdir(parents=True, exist_ok=True)
    c = dict(DEFAULTS)
    if CONF_FILE.exists():
        try:
            c.update(json.loads(CONF_FILE.read_text("utf-8-sig")))
        except ValueError:
            pass
    else:
        CONF_FILE.write_text(json.dumps(DEFAULTS, indent=2), "utf-8")
    return c


CONF = load_conf()


# ─────────────────────────────────────────────────────────────
# [1.5] หน้าเข้าสู่ระบบ (ตกแต่งได้เฉพาะเจ้าของ ผ่านหน้าผู้ดูแล) + สวิตช์ เปิด/ปิดเว็บ
# ─────────────────────────────────────────────────────────────
SITE_FILE = PUB / "site.json"
SITE_DIR = PUB / "site"                      # รูปพื้นหลังหน้าเข้าสู่ระบบ
SITE_DEFAULT = {"open": True, "closed_msg": "ปิดปรับปรุงชั่วคราว เดี๋ยวกลับมานะ 🙏",
                "title": "Moonveil Bunny", "subtitle": "สร้างแอดออน Minecraft จากโมเดล Blockbench",
                "announce": "", "accent": "#b3122e", "dim": 55, "embers": True, "bg": "", "logo": ""}
BG_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}


def load_site():
    s = dict(SITE_DEFAULT)
    try:
        s.update({k: v for k, v in json.loads(SITE_FILE.read_text("utf-8")).items() if k in SITE_DEFAULT})
    except (OSError, ValueError):
        pass
    return s


def save_site(changes):
    """ตรวจค่าก่อนบันทึก (กันใส่อะไรแปลก ๆ ลงหน้าเว็บ)"""
    s = load_site()
    for k, v in (changes or {}).items():
        if k in ("open", "embers"):
            s[k] = bool(v)
        elif k in ("title", "subtitle", "announce", "closed_msg"):
            limit = {"title": 40, "subtitle": 120, "announce": 300, "closed_msg": 300}[k]
            s[k] = re.sub(r"[\x00-\x1f]", " ", str(v or ""))[:limit].strip()
        elif k == "accent":
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)):
                raise ValueError("สีต้องเป็นแบบ #rrggbb")
            s[k] = str(v).lower()
        elif k == "dim":
            s[k] = max(0, min(90, int(v)))
    s["title"] = s["title"] or SITE_DEFAULT["title"]
    PUB.mkdir(parents=True, exist_ok=True)
    SITE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), "utf-8")
    return s


def save_site_bg(data_url, kind="bg"):
    """รูปพื้นหลัง / โลโก้ (data URL) -> data/public/site/<bg|logo>.<ext> / ว่าง = ลบรูป"""
    s = load_site()
    for old in SITE_DIR.glob(f"{kind}.*") if SITE_DIR.exists() else []:
        old.unlink()
    s[kind] = ""
    if data_url:
        import base64
        m = re.match(r"data:image/(png|jpeg|jpg|webp|gif);base64,(.+)$", str(data_url), re.S)
        if not m:
            raise ValueError("ใช้ได้เฉพาะรูป png / jpg / webp / gif")
        raw = base64.b64decode(m.group(2))
        limit = 8 if kind == "bg" else 2
        if len(raw) > limit * 1024 * 1024:
            raise ValueError(f"รูปใหญ่เกิน {limit} MB")
        ext = ".jpg" if m.group(1) in ("jpeg", "jpg") else "." + m.group(1)
        SITE_DIR.mkdir(parents=True, exist_ok=True)
        (SITE_DIR / f"{kind}{ext}").write_bytes(raw)
        s[kind] = f"{kind}{ext}"
    SITE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), "utf-8")
    return s


def _site_file_url(s, kind):
    f = SITE_DIR / s[kind] if s.get(kind) else None
    return f"/auth/site_{kind}?v={int(f.stat().st_mtime)}" if f and f.exists() else ""


def site_admin(s):
    return {**s, "bg_url": _site_file_url(s, "bg"), "logo_url": _site_file_url(s, "logo")}


def site_public():
    """ค่าที่หน้าเข้าสู่ระบบอ่านได้ (ไม่มีอะไรลับ)"""
    s = load_site()
    out = {k: s[k] for k in ("open", "title", "subtitle", "announce", "accent", "dim", "embers")}
    out["closed_msg"] = s["closed_msg"] if not s["open"] else ""
    out["bg_url"] = _site_file_url(s, "bg")
    out["logo_url"] = _site_file_url(s, "logo")
    return out


# ─────────────────────────────────────────────────────────────
# [2] โปรแกรมของแต่ละบัญชี (worker)
# ─────────────────────────────────────────────────────────────
class Workers:
    def __init__(self):
        self.lock = threading.Lock()
        self.live = {}                               # user_id -> {"proc", "port", "last"}

    @staticmethod
    def _free_port():
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    @staticmethod
    def workspace(user):
        ws = USERS / str(user["id"])
        if (ws / "venom").is_dir() and not (ws / MODELS_DIRNAME).exists():     # ชื่อเดิมก่อนเปลี่ยนแบรนด์
            (ws / "venom").rename(ws / MODELS_DIRNAME)
        if not (ws / "config.json").exists():
            ws.mkdir(parents=True, exist_ok=True)
            ns = re.sub(r"[^a-z0-9_]", "_", user["username"].lower()).strip("_") or "user"
            ns = ("u" + ns if ns[0].isdigit() else ns)[:24]
            cfg = {"addon_name": user["username"], "namespace": ns, "author": user["username"],
                   "models_folder": MODELS_DIRNAME, "output_folder": "output", "open_browser": False,
                   "auto_build": True, "install_dev_packs": False, "keep_backups": 10}
            (ws / "config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), "utf-8")
            (ws / MODELS_DIRNAME).mkdir(exist_ok=True)
        return ws

    def get(self, user):
        uid = user["id"]
        with self.lock:
            w = self.live.get(uid)
            if w and w["proc"].poll() is None:
                w["last"] = time.time()
                return w["port"]
            self._trim()
            ws = self.workspace(user)
            port = self._free_port()
            env = {**os.environ, "ADDONWEB_ROOT": str(ws), "ADDONWEB_SANDBOX": "1", "ADDONWEB_PORT": str(port),
                   "ADDONWEB_PARENT_PID": str(os.getpid()),       # ด่านหน้าปิด -> โปรแกรมของบัญชีปิดตาม
                   "ADDONWEB_WORKER_KEY": WORKER_KEY}
            proc = subprocess.Popen([sys.executable, "-B", str(APP / "server.py"), "--no-browser"], cwd=str(ws), env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.live[uid] = {"proc": proc, "port": port, "last": time.time()}
        for _ in range(240):                          # รอ build แรกเสร็จ (โมเดลเยอะอาจนานหน่อย)
            if proc.poll() is not None:
                raise RuntimeError("เปิดพื้นที่ของบัญชีไม่สำเร็จ ลองใหม่อีกครั้ง")
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                c.request("GET", "/api/ping", headers={"X-AddonWeb-Key": WORKER_KEY})
                if c.getresponse().status == 200:
                    log("เปิดพื้นที่ของ %s (พอร์ต %d)", user["username"], port)
                    return port
            except OSError:
                pass
            time.sleep(0.25)
        raise RuntimeError("พื้นที่ของบัญชีเปิดช้าเกินไป ลองใหม่อีกครั้ง")

    def _trim(self):
        """คนใช้พร้อมกันเกินกำหนด -> ปิดของคนที่ว่างนานที่สุด (เรียกตอนถือ lock)"""
        alive = {k: v for k, v in self.live.items() if v["proc"].poll() is None}
        self.live = alive
        while len(self.live) >= int(CONF["max_workers"]):
            uid = min(self.live, key=lambda k: self.live[k]["last"])
            self._stop(uid)

    def _stop(self, uid):
        w = self.live.pop(uid, None)
        if w and w["proc"].poll() is None:
            w["proc"].terminate()
            try:
                w["proc"].wait(5)
            except subprocess.TimeoutExpired:
                w["proc"].kill()

    def reaper(self):
        while True:
            time.sleep(60)
            idle = float(CONF["idle_minutes"]) * 60
            with self.lock:
                for uid in [k for k, v in self.live.items() if time.time() - v["last"] > idle]:
                    log("ปิดพื้นที่ที่ไม่ได้ใช้ (บัญชี %s) คืนแรม", uid)
                    self._stop(uid)

    def stop_all(self):
        with self.lock:
            for uid in list(self.live):
                self._stop(uid)


WORKERS = Workers()


def _dir_size(p):
    total = 0
    for root, _, files in os.walk(p):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


# ─────────────────────────────────────────────────────────────
# [1] ด่านหน้า
# ─────────────────────────────────────────────────────────────
def public_base(handler):
    """ที่อยู่เว็บสำหรับใส่ในเมล: ใช้ลิงก์ tunnel ที่บันทึกไว้ (กันคนปลอม Host ให้ลิงก์ในเมลชี้ไปเว็บอื่น)"""
    u = (CONF.get("public_url") or "").strip()
    if not u and URL_FILE.exists():
        u = URL_FILE.read_text("utf-8").strip()
    if u:
        return u.rstrip("/")
    host = handler.headers.get("Host", "")
    if re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d+)?", host):
        return f"http://{host}"
    return None


# ── กันแฮกเกอร์/บอทสแกน ─────────────────────────────────────────
# บอทสแกนเว็บจะลองที่อยู่ยอดฮิต (/wp-admin, /.env, /.git, *.php ...) — โดนแบบนี้หรือ 404 เยอะ ๆ = แบน IP ชั่วคราว
SCAN_RE = re.compile(r"(\.php|\.asp|\.env|\.git|\.svn|\.ds_store|wp-|wordpress|phpmyadmin|/admin|/cgi-bin|/vendor/phpunit|"
                     r"\.sql|\.bak|\.zip$|/etc/passwd|\.\./|%2e%2e|/actuator|/console|/server-status)", re.I)
BAD_HITS = AC.RateLimit(25, 600)              # 404/ที่อยู่แปลก ๆ ได้ 25 ครั้ง / 10 นาที
BANNED = {}                                   # ip -> หมดแบนเมื่อไร
BAN_SECONDS = 3600
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; font-src 'self' data:; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


class Handler(BaseHTTPRequestHandler):
    server_version = "web"
    sys_version = ""
    protocol_version = "HTTP/1.1"
    timeout = 30                              # คำขอที่ค้างช้า ๆ (slowloris) ตัดทิ้ง

    def log_message(self, fmt, *args):
        pass

    def version_string(self):                 # ไม่บอกว่าเป็นโปรแกรมอะไร/Python รุ่นไหน
        return "web"

    def banned(self):
        until = BANNED.get(self.ip())
        if until and until > time.time():
            return True
        BANNED.pop(self.ip(), None)
        return False

    def suspicious(self, why):
        """นับที่อยู่แปลก ๆ / 404 — เกินกำหนดแบน IP 1 ชม."""
        ip = self.ip()
        if not BAD_HITS.hit(ip):
            BANNED[ip] = time.time() + BAN_SECONDS
            log("แบน IP %s 1 ชั่วโมง (%s)", ip, why)

    def handle_one_request(self):
        try:
            return super().handle_one_request()
        except (socket.timeout, TimeoutError, ConnectionError):
            self.close_connection = True

    # ---- ตัวช่วย ----
    def ip(self):
        if CONF.get("proxy") == "caddy":             # เซิร์ฟเวอร์ Oracle: Caddy (HTTPS) ส่งต่อมา -> IP จริงอยู่ใน X-Forwarded-For
            xff = self.headers.get("X-Forwarded-For", "")
            return xff.split(",")[-1].strip() or self.client_address[0]
        return self.headers.get("CF-Connecting-IP") or self.client_address[0]

    def https(self):
        return self.headers.get("X-Forwarded-Proto", "").lower() == "https" or "trycloudflare.com" in self.headers.get("Host", "")

    def token(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        return c[COOKIE].value if COOKIE in c else None

    def user(self):
        return AC.session_user(self.token())

    def send(self, code, body=b"", ctype="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("X-Robots-Tag", "noindex, nofollow")      # ไม่ให้ Google/เว็บค้นหาเก็บลิงก์
        if self.https():
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        for k, v in (headers or {}).items():
            if isinstance(v, list):
                for x in v:
                    self.send_header(k, x)
            else:
                self.send_header(k, v)
        if "Cache-Control" not in (headers or {}):
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def cookie(self, token, max_age):
        parts = [f"{COOKIE}={token}", "Path=/", "HttpOnly", "SameSite=Lax", f"Max-Age={max_age}"]
        if self.https():
            parts.append("Secure")
        return "; ".join(parts)

    def redirect(self, to):
        self.send(302, b"", "text/plain", {"Location": to})

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("ไฟล์ใหญ่เกินไป")
        return self.rfile.read(n) if n else b""

    def same_origin(self):
        origin = self.headers.get("Origin")
        if origin and urllib.parse.urlparse(origin).netloc != self.headers.get("Host", ""):
            return False
        return self.headers.get("X-AddonWeb") == "1"

    # ---- GET ----
    def do_GET(self):
        if self.banned():
            return self.send(403, {"error": "forbidden"})
        url = urllib.parse.urlparse(self.path)
        path = url.path
        if SCAN_RE.search(self.path):
            self.suspicious("สแกน " + path[:60])
            return self.send(404, "not found", "text/plain; charset=utf-8")
        try:
            if path == "/robots.txt":
                return self.send(200, "User-agent: *\nDisallow: /\n", "text/plain; charset=utf-8")
            if path in ("/auth", "/auth/"):
                return self.static("auth.html")
            if path == "/auth/site":
                return self.send(200, site_public())
            if path in ("/auth/site_bg", "/auth/site_logo"):
                s = load_site()
                kind = path.rsplit("_", 1)[1]
                f = SITE_DIR / s[kind] if s.get(kind) else None
                if not f or not f.is_file() or f.suffix.lower() not in BG_TYPES:
                    return self.send(404, "not found", "text/plain; charset=utf-8")
                return self.send(200, f.read_bytes(), BG_TYPES[f.suffix.lower()], {"Cache-Control": "max-age=86400"})
            if path == "/owner" or path.startswith("/owner/"):   # หน้าผู้ดูแลบนเว็บจริง — เฉพาะบัญชีเจ้าของ (คนอื่นเห็นเป็น 404)
                if not is_owner(self.user()):
                    self.suspicious("owner " + path[:40])
                    return self.send(404, "not found", "text/plain; charset=utf-8")
                if path in ("/owner", "/owner/"):
                    return self.send(200, ADMIN_HTML.read_bytes(), "text/html; charset=utf-8")
                self.owner_mode = True
                return AdminMixin.admin_get(self, "/admin/" + path[len("/owner/"):])
            if not load_site()["open"]:                  # ปิดเว็บอยู่: เหลือแค่หน้าเข้าสู่ระบบ (บอกว่าปิดปรับปรุง)
                if path.startswith("/api/"):
                    return self.send(503, {"error": load_site()["closed_msg"]})
                if path in ("/", "/index.html"):
                    return self.redirect("/auth")
            if path == "/auth/me":
                u = self.user()
                return self.send(200, {"user": {**AC.public_user(u), "owner": is_owner(u)}} if u else {"user": None})
            if path == "/auth/reset_info":
                q = dict(urllib.parse.parse_qsl(url.query))
                row = AC.reset_info(q.get("token"))
                return self.send(200, {"ok": bool(row), "username": row["username"] if row else None})
            if path.startswith("/auth/"):
                return self.static(path[len("/auth/"):]) if path.endswith((".css", ".js", ".png")) else self.send(404, {"error": "not found"})
            u = self.user()
            if path.startswith("/api/"):
                if not u:
                    return self.send(401, {"error": "กรุณาเข้าสู่ระบบ"})
                return self.proxy(u, "GET", self.path, b"")
            if not u and path in ("/", "/index.html"):
                return self.redirect("/auth")
            return self.static("index.html" if path in ("/", "") else urllib.parse.unquote(path.lstrip("/")))
        except Exception as e:                       # noqa: BLE001
            log("GET %s: %s", path, e)
            return self.send(500, {"error": "เกิดข้อผิดพลาด"})

    def static(self, rel):
        f = (WEB / rel).resolve()
        try:
            f.relative_to(WEB.resolve())
        except ValueError:
            return self.send(404, "not found", "text/plain; charset=utf-8")
        if not f.is_file():
            self.suspicious("404 " + rel[:60])
            return self.send(404, "not found", "text/plain; charset=utf-8")
        data = f.read_bytes()
        if f.name == "index.html":                   # บอกหน้าเว็บว่าเป็นเว็บสาธารณะ (ซ่อนปุ่มที่ใช้ได้เฉพาะเครื่องเจ้าของ)
            data = data.replace(b"<head>", b'<head>\n<script>window.AW_PUBLIC = true;</script>', 1)
        if f.name in ("auth.html", "index.html"):
            data = self._share_meta(data)
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        cache = {"Cache-Control": "max-age=3600"} if "vendor" in rel else None
        return self.send(200, data, ctype, cache)

    def _share_meta(self, data):
        """ชื่อร้าน/คำอธิบาย/โลโก้ ในหัวเว็บ -> เวลาแชร์ลิงก์ใน LINE / Discord / Facebook การ์ดตัวอย่างขึ้นชื่อร้าน
        (โปรแกรมพวกนั้นไม่รันสคริปต์ ต้องใส่ไว้ในหน้าเว็บตั้งแต่แรก)"""
        import html
        s = site_public()
        title, sub = html.escape(s["title"]), html.escape(s["subtitle"] or "")
        base = public_base(self) or ""
        tags = [f'<meta property="og:title" content="{title}">', f'<meta property="og:site_name" content="{title}">',
                f'<meta property="og:description" content="{sub}">', f'<meta name="description" content="{sub}">',
                '<meta property="og:type" content="website">', f'<meta name="theme-color" content="{s["accent"]}">']
        if s["logo_url"]:
            tags += [f'<meta property="og:image" content="{html.escape(base + s["logo_url"])}">',
                     f'<link rel="icon" href="{html.escape(s["logo_url"])}">',
                     f'<link rel="apple-touch-icon" href="{html.escape(s["logo_url"])}">']
        data = re.sub(rb"<title>[^<]*</title>", f"<title>{title}</title>".encode("utf-8"), data, count=1)
        return data.replace(b"</head>", ("\n".join(tags) + "\n</head>").encode("utf-8"), 1)

    # ---- POST ----
    def do_POST(self):
        if self.banned():
            return self.send(403, {"error": "forbidden"})
        path = urllib.parse.urlparse(self.path).path
        if not self.same_origin():
            self.suspicious("POST ข้ามเว็บ " + path[:60])
            return self.send(403, {"error": "forbidden"})
        try:
            raw = self.body()
        except ValueError as e:
            return self.send(413, {"error": str(e)})
        try:
            if path.startswith("/owner/"):                   # หน้าผู้ดูแลบนเว็บจริง (บัญชีเจ้าของเท่านั้น ใช้ได้แม้ปิดเว็บอยู่)
                if not is_owner(self.user()):
                    self.suspicious("owner " + path[:40])
                    return self.send(404, {"error": "not found"})
                self.owner_mode = True
                return AdminMixin.admin_post(self, "/admin/" + path[len("/owner/"):], raw)
            site = load_site()
            if not site["open"] and path not in ("/auth/logout", "/auth/login"):   # ปิดเว็บอยู่: ห้ามสมัคร/ใช้งาน
                return self.send(503, {"error": site["closed_msg"]})
            if path.startswith("/auth/"):
                data = json.loads(raw.decode("utf-8")) if raw else {}
                return self.auth(path, data if isinstance(data, dict) else {})
            u = self.user()
            if not u:
                return self.send(401, {"error": "กรุณาเข้าสู่ระบบ"})
            if path.startswith("/api/"):
                if path in ("/api/upload", "/api/bg", "/api/icon", "/api/pack_icon", "/api/unlock",
                            "/api/wardrobe_icon", "/api/new_blank"):
                    limit = float(CONF["quota_mb"]) * 1024 * 1024
                    if _dir_size(Workers.workspace(u)) + len(raw) > limit:
                        return self.send(400, {"error": f"พื้นที่เต็ม (สูงสุด {CONF['quota_mb']} MB) — ลบโมเดลที่ไม่ใช้ก่อน"})
                return self.proxy(u, "POST", self.path, raw)
            return self.send(404, {"error": "not found"})
        except AC.AuthError as e:
            return self.send(400, {"error": str(e)})
        except Exception as e:                       # noqa: BLE001
            log("POST %s: %s", path, e)
            return self.send(500, {"error": str(e) if isinstance(e, RuntimeError) else "เกิดข้อผิดพลาด"})

    def auth(self, path, d):
        ip = self.ip()
        if path == "/auth/signup":
            if not SIGNUP_LIMIT.hit(ip):
                raise AC.AuthError("สมัครบ่อยเกินไป ลองใหม่ภายหลัง")
            uid = AC.signup(d.get("username"), d.get("email"), d.get("password"))
            tok = AC.new_session(uid)
            log("สมัครบัญชีใหม่: %s", d.get("username"))
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.cookie(tok, AC.SESSION_DAYS * 86400)})
        if path == "/auth/login":
            if not LOGIN_LIMIT.hit(ip) or not ACCOUNT_LIMIT.hit("acct:" + str(d.get("login") or "").strip().lower()):
                raise AC.AuthError("ลองรหัสผิดหลายครั้ง รอ 10-15 นาทีแล้วลองใหม่")
            uid = AC.login(d.get("login"), d.get("password"))
            site = load_site()
            owner = is_owner(AC.get_user(uid))
            if not site["open"] and not owner:              # ปิดเว็บอยู่: เข้าได้แค่เจ้าของ (ไปเปิดเว็บที่ /owner)
                raise AC.AuthError(site["closed_msg"])
            tok = AC.new_session(uid)
            return self.send(200, {"ok": True, "owner": owner, "go": "/owner" if not site["open"] else "/"},
                             headers={"Set-Cookie": self.cookie(tok, AC.SESSION_DAYS * 86400)})
        if path == "/auth/logout":
            AC.end_session(self.token())
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.cookie("", 0)})
        if path == "/auth/forgot":
            email = str(d.get("email") or "").strip().lower()
            if not MAIL_LIMIT.hit("ip:" + ip) or not MAIL_LIMIT.hit("mail:" + email):
                raise AC.AuthError("ขอลิงก์บ่อยเกินไป รอ 15 นาทีแล้วลองใหม่")
            if not mailer.ready():
                raise AC.AuthError("เว็บนี้ยังไม่ได้ตั้งค่าการส่งเมล — ติดต่อเจ้าของเว็บ")
            base = public_base(self)
            if not base:
                raise AC.AuthError("ยังส่งลิงก์ไม่ได้ (เจ้าของเว็บยังไม่ได้เปิดลิงก์สาธารณะ)")
            got = AC.start_reset(email)
            if got:
                row, token = got
                link = f"{base}/auth?reset={urllib.parse.quote(token)}"
                threading.Thread(target=self._mail, args=(row["email"], row["username"], link), daemon=True).start()
            # ตอบเหมือนกันเสมอ (ไม่บอกว่ามีอีเมลนี้ในระบบไหม)
            return self.send(200, {"ok": True, "msg": "ถ้ามีบัญชีที่ใช้อีเมลนี้ จะได้รับลิงก์ภายในไม่กี่นาที (ดูในจดหมายขยะด้วย)"})
        if path == "/auth/reset":
            AC.finish_reset(d.get("token"), d.get("password"), d.get("username") or None)
            return self.send(200, {"ok": True}, headers={"Set-Cookie": self.cookie("", 0)})
        if path == "/auth/update":
            u = self.user()
            if not u:
                return self.send(401, {"error": "กรุณาเข้าสู่ระบบ"})
            if not LOGIN_LIMIT.hit(ip):
                raise AC.AuthError("ลองบ่อยเกินไป รอ 10 นาทีแล้วลองใหม่")
            changed = AC.update_account(u["id"], d.get("current_password"), d.get("username") or None,
                                        d.get("email") or None, d.get("new_password") or None, keep_token=self.token())
            return self.send(200, {"ok": True, "changed": changed, "user": AC.public_user(AC.session_user(self.token()))})
        return self.send(404, {"error": "not found"})

    @staticmethod
    def _mail(to, username, link):
        try:
            mailer.send_reset(to, username, link, AC.RESET_MINUTES)
            log("ส่งลิงก์รีเซ็ตให้ %s แล้ว", username)
        except Exception as e:                       # noqa: BLE001
            log("ส่งเมลไม่สำเร็จ: %s", e)

    # ---- ส่งต่อไปโปรแกรมของบัญชีนั้น ----
    def proxy(self, user, method, path, raw):
        hdr = {"X-AddonWeb": "1", "X-AddonWeb-Key": WORKER_KEY,
               "Content-Type": self.headers.get("Content-Type", "application/json")}
        if raw:
            hdr["Content-Length"] = str(len(raw))
        for attempt in range(120):                   # อีกคำขอเพิ่งเปิดพื้นที่ให้ และยังเปิดไม่เสร็จ -> รอสักครู่
            port = WORKERS.get(user)
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=600)
            try:
                c.request(method, path, body=raw or None, headers=hdr)
                r = c.getresponse()
                break
            except ConnectionRefusedError:
                if attempt == 119:
                    raise RuntimeError("พื้นที่ของบัญชียังไม่พร้อม ลองใหม่อีกครั้ง") from None
                time.sleep(0.5)
        data = r.read()
        keep = {k: v for k, v in r.getheaders() if k.lower() in ("content-disposition", "cache-control")}
        return self.send(r.status, data, r.getheader("Content-Type", "application/octet-stream"), keep)


# ─────────────────────────────────────────────────────────────
# [2.5] หน้าผู้ดูแล — พอร์ต 8791 เฉพาะเครื่องนี้ (tunnel ไม่ได้ชี้มาที่นี่ คนนอกเข้าไม่ได้)
# ─────────────────────────────────────────────────────────────
ADMIN_HTML = APP / "admin" / "admin.html"


def is_owner(user):
    """บัญชีเจ้าของเว็บ (ตั้งใน data/public/public.json ช่อง "owners": ["ชื่อบัญชี"]) -> เปิด /owner ได้จากมือถือ/ที่ไหนก็ได้"""
    owners = {str(o).strip().lower() for o in CONF.get("owners") or []}
    return bool(user) and user["username"].lower() in owners


class AdminMixin:
    """งานของหน้าผู้ดูแล — ใช้ทั้งหน้าในเครื่อง (พอร์ต 8791) และ /owner บนเว็บจริง (เฉพาะบัญชีเจ้าของ)"""
    owner_mode = False

    def admin_get(self, path):
        if path == "/admin/users":
            users = AC.list_users()
            for u in users:
                ws = USERS / str(u["id"])
                u["size_mb"] = round(_dir_size(ws) / 1048576, 1) if ws.exists() else 0
                md = ws / MODELS_DIRNAME
                u["models"] = sum(1 for p in md.rglob("*") if p.suffix.lower() in (".bbmodel", ".json")
                                  and not p.name.endswith(".item.json")) if md.exists() else 0
                w = WORKERS.live.get(u["id"])
                u["online"] = bool(w and w["proc"].poll() is None)
            url = (CONF.get("public_url") or "").strip() or (URL_FILE.read_text("utf-8").strip() if URL_FILE.exists() else "")
            return self.send(200, {"users": users, "public_url": url, "mail_ready": mailer.ready(),
                                   "banned": [ip for ip, t in BANNED.items() if t > time.time()]})
        if path == "/admin/site":
            return self.send(200, site_admin(load_site()))
        return self.send(404, {"error": "not found"})

    def admin_post(self, path, raw):
        try:
            d = json.loads(raw.decode("utf-8") or "{}")
            uid = int(d.get("id") or 0)
            if path == "/admin/password":
                AC.admin_set_password(uid, d.get("password"))
                return self.send(200, {"ok": True})
            if path == "/admin/delete":
                with WORKERS.lock:
                    WORKERS._stop(uid)
                AC.delete_user(uid)
                shutil.rmtree(USERS / str(uid), ignore_errors=True)
                return self.send(200, {"ok": True})
            if path == "/admin/view":
                # เข้าดูเป็นบัญชีนั้น: สร้าง session ให้ แล้วเปิดเว็บสาธารณะในเครื่อง (คุกกี้ใช้ร่วมกันใน 127.0.0.1)
                if not AC.get_user(uid):
                    raise AC.AuthError("ไม่พบบัญชีนี้")
                tok = AC.new_session(uid)
                if self.owner_mode:                         # บนเว็บจริง: สลับเป็นบัญชีนั้น (กลับมา = ออกจากระบบแล้วเข้าบัญชีตัวเองใหม่)
                    return self.send(200, {"ok": True, "url": "/"},
                                     headers={"Set-Cookie": self.cookie(tok, 3600)})
                return self.send(200, {"ok": True, "url": f"http://127.0.0.1:{int(CONF['port'])}/"},
                                 headers={"Set-Cookie": f"{COOKIE}={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age=3600"})
            if path == "/admin/folder":
                ws = USERS / str(uid)
                if not ws.exists():
                    raise AC.AuthError("บัญชีนี้ยังไม่มีพื้นที่ (ยังไม่เคยเข้าใช้)")
                if self.owner_mode or os.name != "nt":
                    raise AC.AuthError(f"เปิดโฟลเดอร์ได้เฉพาะหน้าผู้ดูแลบนเครื่อง Windows — ไฟล์อยู่ที่ data/public/users/{uid}")
                os.startfile(str(ws))
                return self.send(200, {"ok": True})
            if path == "/admin/unban":
                BANNED.clear()
                return self.send(200, {"ok": True})
            if path == "/admin/site":
                was_open = load_site()["open"]
                s = save_site(d.get("site") or {})
                if was_open and not s["open"]:
                    WORKERS.stop_all()                      # ปิดเว็บ: ปิดพื้นที่ของทุกบัญชี คืนแรม
                    log("ปิดเว็บสาธารณะชั่วคราว (เจ้าของสั่งจากหน้าผู้ดูแล)")
                elif not was_open and s["open"]:
                    log("เปิดเว็บสาธารณะแล้ว")
                return self.send(200, {"ok": True, "site": site_admin(s)})
            if path in ("/admin/site_bg", "/admin/site_logo"):
                s = save_site_bg(d.get("data") or "", path.rsplit("_", 1)[1])
                return self.send(200, {"ok": True, "site": site_admin(s)})
            return self.send(404, {"error": "not found"})
        except (AC.AuthError, ValueError) as e:
            return self.send(400, {"error": str(e)})


class AdminHandler(AdminMixin, Handler):
    """ใช้ตัวช่วยของด่านหน้า แต่รับเฉพาะคนที่นั่งหน้าเครื่องนี้ (บนเซิร์ฟเวอร์: เข้าผ่าน SSH tunnel)"""

    def local_ok(self):
        host = self.headers.get("Host", "")
        # กัน DNS rebinding / เว็บอื่นในเบราว์เซอร์แอบยิงมา: Host ต้องเป็น 127.0.0.1/localhost และไม่มีหัวของ Cloudflare
        return (re.fullmatch(r"(127\.0\.0\.1|localhost):\d+", host) is not None
                and self.client_address[0] == "127.0.0.1"
                and not self.headers.get("CF-Connecting-IP") and not self.headers.get("X-Forwarded-For"))

    def do_GET(self):
        if not self.local_ok():
            return self.send(403, {"error": "forbidden"})
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/admin"):
            return self.send(200, ADMIN_HTML.read_bytes(), "text/html; charset=utf-8")
        if path in ("/auth/site_bg", "/auth/site_logo"):   # รูปตัวอย่างในหน้าผู้ดูแล
            return Handler.do_GET(self)
        return self.admin_get(path)

    def do_POST(self):
        if not self.local_ok() or not self.same_origin():
            return self.send(403, {"error": "forbidden"})
        return self.admin_post(urllib.parse.urlparse(self.path).path, self.body())


# ─────────────────────────────────────────────────────────────
# [3] Cloudflare quick tunnel
# ─────────────────────────────────────────────────────────────
def find_cloudflared():
    for p in (ROOT / "tools" / "cloudflared.exe", shutil.which("cloudflared")):
        if p and Path(p).exists():
            return str(p)
    return None


def start_tunnel(port):
    exe = find_cloudflared()
    if not exe:
        log("ไม่พบ cloudflared — วาง cloudflared.exe ไว้ที่ %s", ROOT / "tools")
        return None
    token = str(CONF.get("tunnel_token") or "").strip()
    if token:
        # ลิงก์ถาวรชื่อร้าน (เช่น https://moonveilbunny.com): tunnel แบบมีชื่อ ที่สร้างในหน้า Cloudflare (ต้องมีโดเมนของตัวเอง)
        #   ปลายทางตั้งในหน้า Cloudflare ให้ชี้ http://127.0.0.1:<port> / ลิงก์ที่โชว์ = "public_url" ใน public.json
        proc = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "run", "--token", token],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        url = (CONF.get("public_url") or "").strip()
        log("=" * 60)
        log("ลิงก์ถาวรสำหรับแชร์:  %s", url or "(ใส่ public_url ใน data/public/public.json)")
        log("(ลิงก์นี้ไม่เปลี่ยน — เครื่องนี้ต้องเปิดอยู่ คนอื่นถึงจะเข้าได้)")
        log("=" * 60)
        return proc
    proc = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def read():
        for line in proc.stdout:
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if m:
                URL_FILE.write_text(m.group(0), "utf-8")
                log("=" * 60)
                log("ลิงก์สำหรับแชร์ให้คนอื่น:  %s", m.group(0))
                log("(ลิงก์เปลี่ยนทุกครั้งที่เปิดใหม่ — เครื่องนี้ต้องเปิดอยู่ คนอื่นถึงจะเข้าได้)")
                log("=" * 60)
    threading.Thread(target=read, daemon=True).start()
    return proc


def main():
    port = int(CONF["port"])
    if URL_FILE.exists():
        URL_FILE.unlink()                       # ลิงก์เก่าใช้ไม่ได้แล้ว (quick tunnel ได้ลิงก์ใหม่ทุกครั้ง / ลิงก์ถาวรอยู่ใน public_url)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    threading.Thread(target=WORKERS.reaper, daemon=True).start()
    admin_port = int(CONF.get("admin_port") or port + 1)
    admin = ThreadingHTTPServer(("127.0.0.1", admin_port), AdminHandler)
    admin.daemon_threads = True
    threading.Thread(target=admin.serve_forever, daemon=True, name="admin").start()
    log("เว็บสาธารณะของ AddonWeb ทำงานที่ http://127.0.0.1:%d (เฉพาะในเครื่อง)", port)
    log("หน้าผู้ดูแล (เปิดได้เฉพาะเครื่องนี้): http://127.0.0.1:%d", admin_port)
    if not mailer.ready():
        log("⚠ ยังไม่ได้ตั้ง Gmail สำหรับส่งลิงก์ลืมรหัส -> เปิดไฟล์ %s แล้วใส่ gmail + app_password", mailer.CONF)
    tunnel = start_tunnel(port) if "--tunnel" in sys.argv else None
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        if tunnel:
            tunnel.terminate()
        WORKERS.stop_all()
        httpd.server_close()
        log("ปิดเว็บสาธารณะแล้ว")


if __name__ == "__main__":
    mailer.load()                               # สร้างไฟล์ตั้งค่าเมลเปล่าไว้ให้กรอก
    main()
