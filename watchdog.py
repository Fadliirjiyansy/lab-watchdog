import os
import time
import threading
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request

BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
HEARTBEAT_TIMEOUT = 180

last_heartbeat = datetime.now(timezone.utc)
alert_sent = False

def send_telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = f"chat_id={CHAT_ID}&text={message}&parse_mode=HTML"
    try:
        req = urllib.request.Request(url, data.encode())
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"Telegram error: {e}")

def watchdog_loop():
    global alert_sent
    while True:
        time.sleep(30)
        now = datetime.now(timezone.utc)
        delta = (now - last_heartbeat).total_seconds()
        if delta > HEARTBEAT_TIMEOUT and not alert_sent:
            send_telegram(
                "🔴 <b>LAB WATCHDOG - biru</b>\n"
                f"Host Proxmox tidak kirim heartbeat selama {int(delta)}s\n"
                f"Time: {now.strftime('%Y-%m-%d %H:%M:%S')} UTC\n"
                "Kemungkinan host DOWN total atau internet putus."
            )
            alert_sent = True

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global last_heartbeat, alert_sent
        if self.path == "/heartbeat":
            last_heartbeat = datetime.now(timezone.utc)
            was_down = alert_sent
            alert_sent = False
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
            if was_down:
                send_telegram(
                    "✅ <b>LAB RECOVERY - biru</b>\n"
                    f"Host kembali online\n"
                    f"Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC"
                )
        elif self.path == "/status":
            delta = (datetime.now(timezone.utc) - last_heartbeat).total_seconds()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(f"last_heartbeat: {int(delta)}s ago".encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    t = threading.Thread(target=watchdog_loop, daemon=True)
    t.start()
    port = int(os.environ.get("PORT", 8080))
    print(f"Watchdog running on port {port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
