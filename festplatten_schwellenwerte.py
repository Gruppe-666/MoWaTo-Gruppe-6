from src.client.monitoring import plattenplatz_ermitteln
from src.client.alarm import alarm_pruefen

SOFTLIMIT = 80
HARDLIMIT = 90

speicher = plattenplatz_ermitteln()
status = alarm_pruefen(speicher.percent, SOFTLIMIT, HARDLIMIT, "Festplattenauslastung")

print(f"Alarmstatus: {status}")
