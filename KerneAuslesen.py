import psutil
import logging
import os

# Speicherort
log_ordner = r"C:\Logs"
log_datei = os.path.join(log_ordner, "kerne.log")

# Ordner erstellen
os.makedirs(log_ordner, exist_ok=True)

# Eigenen Logger erstellen
logger = logging.getLogger("ProzessorLogger")
logger.setLevel(logging.INFO)
logger.handlers.clear()

# Logdatei öffnen
handler = logging.FileHandler(log_datei, mode="a", encoding="utf-8")
handler.setFormatter(logging.Formatter(
    "%(asctime)s - %(message)s"
))

logger.addHandler(handler)

def prozessoranzahl_ermitteln():
    physische_kerne = psutil.cpu_count(logical=False)
    logische_prozessoren = psutil.cpu_count(logical=True)

    logger.info("----- Prozessorinformationen -----")
    logger.info(f"Physische CPU-Kerne: {physische_kerne}")
    logger.info(f"Logische Prozessoren: {logische_prozessoren}")

    print("Prozessorinformationen wurden gespeichert.")
    print(f"Speicherort: {log_datei}")

prozessoranzahl_ermitteln()

handler.close()