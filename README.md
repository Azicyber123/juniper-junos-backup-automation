# Juniper Junos Backup Automation

Automated daily configuration backup solution for Juniper Junos devices with Microsoft Teams and Email notifications.

## Features

- Secure credential storage using **`keyring`** (no plain text passwords)
- Full configuration backup using `show configuration | display set`
- Automatic cleanup of old backups (30 days by default)
- Microsoft Teams and Email notifications (success + failure alerts)
- Detailed logging with timestamps
- Easy to schedule (cron / Task Scheduler)

## Installation

```bash
git clone https://github.com/Azicyber123/juniper-junos-backup-automation.git
cd juniper-junos-backup-automation
pip install -r requirements.txt

##First-Time Setup

1. Setup Secure Credentials (Run Once)
Bash : python setup_credentials.py

This will securely store:
Device username and password
Email address and password (using your system's keyring)

2. Configure Your Devices
Edit the file:config/devices.yaml

(Add or modify your Juniper devices.)

3. Update Notification Settings (Important!)
Open the file scripts/junos_backup.py and update the following sections:

# ================== NOTIFICATION SETTINGS ==================

EMAIL_TO = [
    "you@company.com", 
    "networkteam@company.com"
]   # ← CHANGE THIS: Add your actual email recipients

TEAMS_WEBHOOK = "https://outlook.office.com/webhook/YOUR_WEBHOOK_URL_HERE"  
# ← CHANGE THIS: Paste your actual Microsoft Teams Incoming Webhook URL

Note: These are the only fields you need to manually edit in the script. Everything else is handled automatically.

##Usage

Run the backup manually:python scripts/junos_backup.py

Scheduling Daily Backup

-Linux / macOS (using crontab)

crontab -e
Add this line (runs every day at 2:00 AM):0 2 * * * /usr/bin/python3 /path/to/juniper-junos-backup-automation/scripts/junos_backup.py >> /path/to/juniper-junos-backup-automation/logs/cron.log 2>&1

-Windows

Use Task Scheduler to run the Python script daily.

##Project Structure

textjuniper-junos-backup-automation/
├── backups/                  # Backup files (.conf) are saved here
├── logs/                     # backup_log.txt
├── config/
│   └── devices.yaml          # List of switches
├── scripts/
│   └── junos_backup.py       # Main backup script
├── setup_credentials.py      # One-time credential setup
├── requirements.txt
├── README.md
└── .gitignore

##Security Notes

Passwords are stored securely using Python keyring (never appears in code or files).
Do not commit any passwords, .env files, or personal credentials.
Recommended to run the script under a dedicated service account.

##Troubleshooting

Check logs/backup_log.txt for detailed logs.
Make sure setup_credentials.py has been executed successfully.
Verify your Teams webhook URL is correct.

##Contributing

Feel free to submit improvements via Pull Requests.

##License

MIT License — Free to use in commercial and personal environments.
