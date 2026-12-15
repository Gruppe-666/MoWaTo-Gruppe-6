"""Module alarm: two-level alarm system (soft limit and hard limit)."""

import smtplib
import socket
from datetime import datetime
from email.message import EmailMessage

OK = "ok"
SOFT = "soft"
HARD = "hard"


def check_value(value, soft_limit, hard_limit):
    """Compares a value with the limits and returns the level."""
    if soft_limit >= hard_limit:
        raise ValueError("The soft limit must be lower than the hard limit.")
    if value > hard_limit:
        return HARD
    if value > soft_limit:
        return SOFT
    return OK


def build_message(info_text, value):
    """Builds the message: date/time | hostname | info text | value."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    hostname = socket.gethostname()
    return f"{timestamp} | {hostname} | {info_text} | {value}"


def write_log(message, log_file="alarm.log"):
    """Appends the message to the end of the log file."""
    with open(log_file, "a", encoding="utf-8") as file:
        file.write(message + "\n")


def send_email(message, settings):
    """Sends the message to the recipient via SMTP."""
    email = EmailMessage()
    email["Subject"] = "Monitoring alarm: hard limit exceeded"
    email["From"] = settings["sender"]
    email["To"] = settings["recipient"]
    email.set_content(message)

    with smtplib.SMTP(settings["server"], settings["port"]) as server:
        if settings.get("tls", True):
            server.starttls()
        if settings.get("user"):
            server.login(settings["user"], settings["password"])
        server.send_message(email)


def check_alarm(value, soft_limit, hard_limit, message_text,
                log_file="alarm.log", mail_settings=None,
                mail_sender=send_email):
    """Checks the value and, depending on the level, warns, logs and sends mail."""
    level = check_value(value, soft_limit, hard_limit)
    if level == OK:
        return level

    prefix = "WARNING (soft limit)" if level == SOFT else "ALARM (hard limit)"
    message = build_message(f"{prefix}: {message_text}", value)
    print(message)
    write_log(message, log_file)

    if level == HARD and mail_settings is not None:
        try:
            mail_sender(message, mail_settings)
        except OSError as error:
            error_message = build_message(
                f"Email could not be sent: {error}", value)
            print(error_message)
            write_log(error_message, log_file)
    return level
