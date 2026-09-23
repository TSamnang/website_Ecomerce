import os
import requests
import threading
import time
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Thread-safe in-memory cache to throttle repeated alerts on page refreshes
_alert_lock = threading.Lock()
_recent_alerts = {}  # dedup_key -> {"timestamp": float, "suppressed": int}


def send_security_alert(title: str, details: dict, cooldown_seconds: int = None):
    """
    Sends a formatted security notification to Telegram using the Security Bot.
    Runs asynchronously in a background thread to prevent blocking HTTP requests.
    Throttles duplicate alerts (e.g. repeated page refreshes on 429 or 500 errors).
    """
    load_dotenv(override=True)
    token = os.getenv("SECURITY_BOT_TOKEN")
    chat_id = os.getenv("SECURITY_CHAT_ID")

    if not token or not chat_id:
        print("[Security Bot Skipped] SECURITY_BOT_TOKEN or SECURITY_CHAT_ID not configured in .env")
        return

    # Determine cooldown duration (default: 60s or from .env)
    if cooldown_seconds is None:
        try:
            cooldown_seconds = int(os.getenv("SECURITY_ALERT_COOLDOWN_SECONDS", "60"))
        except ValueError:
            cooldown_seconds = 60

    # Build unique deduplication key based on title, path, IP, and username
    dedup_key = f"{title}:{details.get('Path', '')}:{details.get('IP Address', '')}:{details.get('Username', '')}"
    now_ts = time.time()
    suppressed_count = 0

    if cooldown_seconds > 0:
        with _alert_lock:
            if dedup_key in _recent_alerts:
                record = _recent_alerts[dedup_key]
                elapsed = now_ts - record["timestamp"]
                if elapsed < cooldown_seconds:
                    # Still in cooldown: suppress duplicate alert to prevent spamming Telegram
                    record["suppressed"] += 1
                    remaining = int(cooldown_seconds - elapsed)
                    print(f"[Security Bot Throttled] Suppressed duplicate '{title}' ({remaining}s cooldown remaining)")
                    return
                else:
                    # Cooldown has passed; capture how many duplicate attempts were silenced
                    suppressed_count = record["suppressed"]

            # Set/reset the cooldown window
            _recent_alerts[dedup_key] = {"timestamp": now_ts, "suppressed": 0}

            # Periodic cleanup
            if len(_recent_alerts) > 300:
                _recent_alerts.clear()

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [f"🛡️ <b>{title}</b>", f"⏱️ <i>{now_str}</i>\n"]
    for key, value in details.items():
        if value:
            lines.append(f"• <b>{key}:</b> <code>{value}</code>")

    if suppressed_count > 0:
        lines.append(f"\n⚠️ <i>(Suppressed {suppressed_count} repeated alerts during previous {cooldown_seconds}s cooldown)</i>")

    message_text = "\n".join(lines)

    payload = {
        "chat_id": chat_id,
        "text": message_text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    url = f"https://api.telegram.org/bot{token}/sendMessage"

    def _dispatch():
        try:
            res = requests.post(url, json=payload, timeout=8)
            if not res.ok:
                print(f"[Security Bot Failed] {res.status_code}: {res.text}")
        except Exception as e:
            print(f"[Security Bot Error] {e}")

    threading.Thread(target=_dispatch, daemon=True).start()
