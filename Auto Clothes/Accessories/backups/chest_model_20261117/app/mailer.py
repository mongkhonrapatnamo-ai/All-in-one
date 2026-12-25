"""
mailer.py — ส่งเมลลิงก์รีเซ็ตรหัสผ่าน ด้วย Gmail ของเจ้าของเว็บ
================================================================
ตั้งค่าที่ data/public/mail.json (เปิดใน Notepad / VS Code แล้วพิมพ์เอง):
  {"gmail": "อีเมล Gmail ของคุณ", "app_password": "รหัสแอป 16 ตัวจาก Google", "from_name": "AddonWeb"}
รหัสแอป (App Password): myaccount.google.com > ความปลอดภัย > เปิดยืนยันตัวตน 2 ขั้นตอน > รหัสผ่านของแอป
  (ไม่ใช่รหัส Gmail ตัวจริง — ยกเลิกได้ทุกเมื่อที่หน้าเดียวกัน)
"""
import json
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

CONF = Path(__file__).resolve().parent.parent / "data" / "public" / "mail.json"
TEMPLATE = {"gmail": "", "app_password": "", "from_name": "AddonWeb",
            "_help": "gmail = อีเมล Gmail ของคุณ / app_password = รหัสผ่านของแอป 16 ตัว (Google > ความปลอดภัย > รหัสผ่านของแอป)"}


def load():
    if not CONF.exists():
        CONF.parent.mkdir(parents=True, exist_ok=True)
        CONF.write_text(json.dumps(TEMPLATE, ensure_ascii=False, indent=2), "utf-8")
    try:
        c = json.loads(CONF.read_text("utf-8-sig"))
    except ValueError:
        c = {}
    return {**TEMPLATE, **(c if isinstance(c, dict) else {})}


def ready():
    c = load()
    return bool(c["gmail"].strip() and c["app_password"].replace(" ", ""))


def send(to, subject, text, html=None):
    c = load()
    if not ready():
        raise RuntimeError("ยังไม่ได้ตั้ง Gmail สำหรับส่งเมล (data/public/mail.json)")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((c["from_name"] or "AddonWeb", c["gmail"].strip()))
    msg["To"] = to
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=20) as s:
        s.login(c["gmail"].strip(), c["app_password"].replace(" ", ""))
        s.send_message(msg)


def send_reset(to, username, link, minutes):
    text = (f"สวัสดี {username}\n\nมีคนขอเปลี่ยนรหัสผ่าน/ชื่อผู้ใช้ของบัญชี AddonWeb ที่ใช้อีเมลนี้\n"
            f"กดลิงก์นี้ภายใน {minutes} นาที (ใช้ได้ครั้งเดียว):\n{link}\n\n"
            "ถ้าคุณไม่ได้ขอ ไม่ต้องทำอะไร บัญชียังปลอดภัย")
    html = f"""<div style="font-family:Segoe UI,Tahoma,sans-serif;max-width:480px;margin:auto;padding:20px;
      background:#1a0709;color:#f6e9eb;border-radius:12px;border:1px solid #6e1a26">
      <h2 style="margin:0 0 8px;color:#ff8a9b">AddonWeb</h2>
      <p>สวัสดี <b>{username}</b></p>
      <p>มีคนขอเปลี่ยนรหัสผ่าน/ชื่อผู้ใช้ของบัญชีที่ใช้อีเมลนี้ กดปุ่มข้างล่างภายใน {minutes} นาที (ใช้ได้ครั้งเดียว)</p>
      <p style="text-align:center;margin:22px 0"><a href="{link}" style="background:#b3122e;color:#fff;padding:10px 22px;
        border-radius:8px;text-decoration:none;font-weight:600">ตั้งรหัสผ่านใหม่</a></p>
      <p style="font-size:12px;color:#c09ba1">ถ้าคุณไม่ได้ขอ ไม่ต้องทำอะไร บัญชียังปลอดภัย</p></div>"""
    send(to, "AddonWeb — ลิงก์ตั้งรหัสผ่านใหม่", text, html)
