import psutil
import logging
import os

# Speicherort
log_ordner = r"C:\Logs"
log_datei = os.path.join(log_ordner, "kerne.log")

# Ordner erstellen
os.makedirs(log_ordner, exist_ok=True)

# Logger konfigurieren
logger = logging.getLogger("ProzessorLogger")
logger.setLevel(logging.INFO)
logger.handlers.clear()

# Format festlegen
formatter = logging.Formatter("%(asctime)s - %(message)s")

# Logdatei
file_handler = logging.FileHandler(
    log_datei, mode="a", encoding="utf-8"
)
file_handler.setFormatter(formatter)

logger.addHandler(file_handler)


def prozessoranzahl_ermitteln():
    # Prozessorinformationen ermitteln
    physische_kerne = psutil.cpu_count(logical=False)
    logische_prozessoren = psutil.cpu_count(logical=True)

    # Informationen im Terminal anzeigen
    print("----- Prozessorinformationen -----")
    print(f"Physische CPU-Kerne: {physische_kerne}")
    print(f"Logische Prozessoren: {logische_prozessoren}")
    print("----------------------------------")

    # Informationen zusätzlich in die Logdatei schreiben
    logger.info("----- Prozessorinformationen -----")
    logger.info(f"Physische CPU-Kerne: {physische_kerne}")
    logger.info(f"Logische Prozessoren: {logische_prozessoren}")
    logger.info("----------------------------------")

    print(f"\nLogdatei gespeichert unter: {log_datei}")


if __name__ == "__main__":
    prozessoranzahl_ermitteln()

    # Logger schließen
    logger.handlers.clear()
    file_handler.close()