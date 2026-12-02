import psutil
import logging
import os

# Speicherort der Logdatei
log_ordner = r"C:\Logs"
log_datei = os.path.join(log_ordner, "benutzer.log")

# Ordner erstellen, falls er nicht existiert
os.makedirs(log_ordner, exist_ok=True)

# Logging konfigurieren
logging.basicConfig(
    filename=log_datei,
    filemode="a",
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    encoding="utf-8"
)

def eingeloggte_nutzer_ermitteln():
    users = psutil.users()

    if users:
        for user in users:
            logging.info(
                f"Benutzer: {user.name}, "
                f"Terminal: {user.terminal}, "
                f"Host: {user.host}"
            )
    else:
        logging.info("Keine eingeloggten Benutzer gefunden.")

    print(f"Logdatei wurde gespeichert unter: {log_datei}")

eingeloggte_nutzer_ermitteln()