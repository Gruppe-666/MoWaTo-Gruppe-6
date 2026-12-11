from src.client.alarm import sende_email

einstellungen = {
    "server": "localhost",
    "port": 1025,
    "tls": False,
    "absender": "monitoring@test.local",
    "empfaenger": "admin@test.local",
}

sende_email("Testmeldung vom Alarm-Modul", einstellungen)
print("Mail gesendet")