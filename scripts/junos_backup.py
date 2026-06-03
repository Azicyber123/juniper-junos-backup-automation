from netmiko import ConnectHandler
from datetime import datetime, timedelta
import keyring
import smtplib
import requests
import logging
import os
import yaml
from pathlib import Path

# ─────────────────────────────────────────
# 🔧 CONFIGURATION - USER CUSTOMIZABLE
# ─────────────────────────────────────────

# Base directory
BASE_DIR = Path(__file__).parent.parent
BACKUP_DIR = BASE_DIR / "backups"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "backup_log.txt"
KEEP_DAYS = 30

# Load devices from YAML
try:
    with open(BASE_DIR / "config" / "devices.yaml", "r") as f:
        config = yaml.safe_load(f)
        SWITCHES = config.get("devices", [])
except Exception as e:
    raise Exception(f"❌ Failed to load devices.yaml: {e}")

# Keyring Service Name
KEYRING_SERVICE = "juniper_backup"

# ================== CREDENTIALS FROM KEYRING ==================
USERNAME       = keyring.get_password(KEYRING_SERVICE, "device_username")
PASSWORD       = keyring.get_password(KEYRING_SERVICE, USERNAME)

EMAIL_FROM     = keyring.get_password(KEYRING_SERVICE, "email_user")
EMAIL_PASSWORD = keyring.get_password(KEYRING_SERVICE, "email_password")

# ================== NOTIFICATION SETTINGS ==================
EMAIL_TO = [
    "you@company.com", 
    "team@company.com"
]  # ← CHANGE THIS

SMTP_SERVER = "smtp.office365.com"
SMTP_PORT = 587

TEAMS_WEBHOOK = "https://outlook.office.com/webhook/YOUR_WEBHOOK_URL_HERE"  # ← CHANGE THIS

# Validation
if not USERNAME or not PASSWORD:
    raise Exception("❌ Device credentials not found in keyring! Run setup_credentials.py first.")
if not EMAIL_FROM or not EMAIL_PASSWORD:
    raise Exception("❌ Email credentials not found in keyring! Run setup_credentials.py first.")
if not SWITCHES:
    raise Exception("❌ No devices found in config/devices.yaml")

# ─────────────────────────────────────────
# 📊 LOGGING SETUP
# ─────────────────────────────────────────

os.makedirs(BACKUP_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
log = logging.getLogger()

# ─────────────────────────────────────────
# 📧 EMAIL ALERT
# ─────────────────────────────────────────

def send_email(subject, body):
    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_FROM, EMAIL_PASSWORD)
            message = f"Subject: {subject}\nFrom: {EMAIL_FROM}\nTo: {', '.join(EMAIL_TO)}\n\n{body}"
            smtp.sendmail(EMAIL_FROM, EMAIL_TO, message)
        log.info("📧 Email alert sent successfully.")
    except Exception as e:
        log.error(f"📧 Failed to send email: {e}")

# ─────────────────────────────────────────
# 🔔 TEAMS NOTIFICATION
# ─────────────────────────────────────────

def send_teams(title, message, color="0076D7"):
    payload = {
        "@type": "MessageCard",
        "@context": "http://schema.org/extensions",
        "themeColor": color,
        "summary": title,
        "sections": [{
            "activityTitle": f"**{title}**",
            "activityText": message,
            "markdown": True
        }]
    }
    try:
        r = requests.post(TEAMS_WEBHOOK, json=payload, timeout=10)
        if r.status_code == 200:
            log.info("🔔 Teams notification sent successfully.")
        else:
            log.error(f"🔔 Teams notification failed: {r.status_code}")
    except Exception as e:
        log.error(f"🔔 Teams notification error: {e}")

# ─────────────────────────────────────────
# 🗂️ AUTO-DELETE OLD BACKUPS
# ─────────────────────────────────────────

def cleanup_old_backups():
    cutoff = datetime.now() - timedelta(days=KEEP_DAYS)
    deleted = 0
    for file in os.listdir(BACKUP_DIR):
        filepath = os.path.join(BACKUP_DIR, file)
        if file.endswith(".conf") and os.path.isfile(filepath):
            file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
            if file_time < cutoff:
                os.remove(filepath)
                log.info(f"🗑️  Deleted old backup: {file}")
                deleted += 1
    log.info(f"🗂️  Cleanup completed — {deleted} old backup(s) removed.")

# ─────────────────────────────────────────
# 🚀 BACKUP LOGIC
# ─────────────────────────────────────────

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
summary = []

def backup_switch(host, name):
    device = {
        'device_type': 'juniper_junos',
        'host': host,
        'username': USERNAME,
        'password': PASSWORD,
        'port': 22,
        'timeout': 30,
    }
    filename = BACKUP_DIR / f"{name}_{timestamp}.conf"

    try:
        log.info(f"Connecting to {name} ({host})...")
        conn = ConnectHandler(**device)
        config = conn.send_command("show configuration | display set", read_timeout=60)
        conn.disconnect()

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"! Backup of {name} ({host})\n")
            f.write(f"! Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(config)

        log.info(f"✅ SUCCESS — {name} saved to {filename}")
        summary.append({"name": name, "host": host, "status": "✅ Success", "file": str(filename)})

    except Exception as e:
        log.error(f"❌ FAILED — {name} ({host}): {e}")
        summary.append({"name": name, "host": host, "status": f"❌ Failed: {e}", "file": "-"})

        send_email(
            subject=f"❌ Backup FAILED: {name} ({host})",
            body=f"Switch backup failed!\n\nDevice : {name}\nIP     : {host}\nError  : {e}\nTime   : {datetime.now()}"
        )
        send_teams(
            title=f"❌ Backup Failed: {name}",
            message=f"**Device:** {name}  \n**IP:** {host}  \n**Error:** {e}  \n**Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            color="FF0000"
        )

# ─────────────────────────────────────────
# ── MAIN EXECUTION ──
# ─────────────────────────────────────────

log.info("=" * 60)
log.info("       Juniper Junos Backup Tool — Started")
log.info("=" * 60)

for sw in SWITCHES:
    backup_switch(sw["host"], sw["name"])

cleanup_old_backups()

# Final Summary
success = [s for s in summary if "Success" in s["status"]]
failed = [s for s in summary if "Failed" in s["status"]]

log.info("=" * 60)
log.info("  BACKUP SUMMARY")
log.info("=" * 60)
for s in summary:
    log.info(f"  {s['status']:15} {s['name']} ({s['host']})")
log.info("=" * 60)
log.info(f"  Total Devices : {len(summary)} | ✅ Success: {len(success)} | ❌ Failed: {len(failed)}")
log.info(f"  Backup Folder : {BACKUP_DIR}")
log.info(f"  Completed at  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

teams_rows = "\n".join([f"- {s['status']} **{s['name']}** ({s['host']})" for s in summary])
send_teams(
    title="📦 Juniper Backup Summary",
    message=f"**Total:** {len(summary)}  |  ✅ **Success:** {len(success)}  |  ❌ **Failed:** {len(failed)}\n\n{teams_rows}",
    color="00C176" if not failed else "FF0000"
)

if failed:
    failed_list = "\n".join([f"  - {s['name']} ({s['host']}): {s['status']}" for s in failed])
    send_email(
        subject=f"⚠️ Juniper Backup Report — {len(failed)} Failure(s)",
        body=f"Backup completed with errors.\n\nFailed Devices:\n{failed_list}\n\nCheck log: {LOG_FILE}"
    )

log.info("✅ Juniper Backup Process Completed.")