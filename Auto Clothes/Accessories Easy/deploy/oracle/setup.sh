#!/usr/bin/env bash
# =====================================================================
#  setup.sh — ติดตั้ง/อัปเดต AddonWeb (Moonveil Bunny) บนเซิร์ฟเวอร์ Oracle Cloud (Ubuntu 24.04)
#  ไม่ต้องรันเอง: upload_to_oracle.ps1 (บนคอม) ส่งไฟล์ขึ้นไปแล้วสั่งรันให้
#  ใช้: bash setup.sh <โดเมน เช่น moonveil.duckdns.org> [DuckDNS token] [ชื่อบัญชีเจ้าของเว็บ]
#  ทำอะไรบ้าง:
#    [1] ลง Python + Caddy (ทำ HTTPS ให้เอง ฟรี)
#    [2] เปิดพอร์ต 80/443 ในไฟร์วอลล์ของเครื่อง (Ubuntu ของ Oracle ปิดไว้)
#    [3] ตั้งค่าเว็บ: ลิงก์ถาวร https://<โดเมน> + บัญชีเจ้าของ (เปิดหน้าผู้ดูแลได้ที่ /owner)
#    [4] ให้เว็บเปิดเองตอนเครื่องบูต + ล่มแล้วเปิดใหม่เอง (systemd)
#    [5] DuckDNS: อัปเดต IP ให้ทุก 5 นาที (ถ้าใส่ token)
# =====================================================================
set -euo pipefail
DOMAIN="${1:?ใส่โดเมน เช่น moonveil.duckdns.org}"
DUCK_TOKEN="${2:-}"
OWNER="${3:-}"
APPDIR="$(cd "$(dirname "$0")/../.." && pwd)"
RUN_USER="$(id -un)"
echo "== AddonWeb: ติดตั้งที่ $APPDIR (ผู้ใช้ $RUN_USER) โดเมน $DOMAIN =="

# [1] โปรแกรมที่ต้องใช้
sudo DEBIAN_FRONTEND=noninteractive apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv python3-pip caddy curl netfilter-persistent iptables-persistent
if [ ! -x "$APPDIR/.venv/bin/python" ]; then
  python3 -m venv "$APPDIR/.venv"
fi
"$APPDIR/.venv/bin/pip" install --upgrade pip >/dev/null
"$APPDIR/.venv/bin/pip" install numpy opencv-python-headless

# เครื่องแรมน้อย (VM.Standard.E2.1.Micro = 1 GB): เพิ่ม swap กันเว็บล่มตอนคนใช้พร้อมกัน
if [ "$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)" -lt 3000 ] && [ ! -f /swapfile ]; then
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

# [2] ไฟร์วอลล์ในเครื่อง: เปิด 80 (ขอใบรับรอง HTTPS) + 443 (เว็บ)
for P in 80 443; do
  sudo iptables -C INPUT -p tcp --dport "$P" -m state --state NEW -j ACCEPT 2>/dev/null \
    || sudo iptables -I INPUT 1 -p tcp --dport "$P" -m state --state NEW -j ACCEPT
done
sudo netfilter-persistent save >/dev/null

# [3] ตั้งค่าเว็บสาธารณะ
mkdir -p "$APPDIR/data/public"
"$APPDIR/.venv/bin/python" - "$APPDIR/data/public/public.json" "$DOMAIN" "$OWNER" <<'PY'
import json, sys
p, domain, owner = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    c = json.load(open(p, encoding="utf-8-sig"))
except (OSError, ValueError):
    c = {}
c.update({"public_url": f"https://{domain}", "proxy": "caddy"})
c.setdefault("port", 8790)
if owner:
    owners = [o for o in c.get("owners", []) if o.lower() != owner.lower()]
    c["owners"] = owners + [owner]
json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("public.json:", c)
PY
PORT="$("$APPDIR/.venv/bin/python" -c "import json;print(json.load(open('$APPDIR/data/public/public.json'))['port'])")"

sudo tee /etc/caddy/Caddyfile >/dev/null <<EOF
$DOMAIN {
    encode gzip
    reverse_proxy 127.0.0.1:$PORT
}
EOF

# [4] บริการ systemd: เปิดเองตอนบูต / ล่มแล้วเปิดใหม่ใน 3 วิ
sudo tee /etc/systemd/system/addonweb.service >/dev/null <<EOF
[Unit]
Description=AddonWeb (Moonveil Bunny) public site
After=network-online.target
Wants=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$APPDIR
Environment=PYTHONUTF8=1
ExecStart=$APPDIR/.venv/bin/python -B app/public_server.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable addonweb caddy >/dev/null 2>&1
sudo systemctl restart addonweb
sudo systemctl restart caddy

# [5] DuckDNS: ชี้โดเมนมาที่ IP ของเครื่องนี้ (ทำทันที + ทุก 5 นาที)
if [ -n "$DUCK_TOKEN" ] && [[ "$DOMAIN" == *.duckdns.org ]]; then
  SUB="${DOMAIN%.duckdns.org}"
  URL="https://www.duckdns.org/update?domains=$SUB&token=$DUCK_TOKEN&ip="
  echo "DuckDNS: $(curl -s "$URL")"
  { crontab -l 2>/dev/null | grep -v duckdns.org || true; echo "*/5 * * * * curl -s '$URL' >/dev/null 2>&1"; } | crontab -
fi

sleep 3
if systemctl is-active --quiet addonweb; then
  echo "== เสร็จแล้ว: เปิด https://$DOMAIN (ครั้งแรกรอ 1-2 นาทีให้ Caddy ขอใบรับรอง HTTPS) =="
else
  echo "!! เว็บยังไม่ทำงาน — ดูสาเหตุ: sudo journalctl -u addonweb -n 50"
  exit 1
fi
