"""Experiment: sends a test email through a local test mail server.

Start a test mail server first, e.g. with
    python -m aiosmtpd -n -l localhost:1025
"""

from src.client.alerting.alarm import send_email

settings = {
    "server": "localhost",
    "port": 1025,
    "tls": False,
    "sender": "monitoring@test.local",
    "recipient": "admin@test.local",
}

send_email("Test message from the alarm module", settings)
print("Email sent")
