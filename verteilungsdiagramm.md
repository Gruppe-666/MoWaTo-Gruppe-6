# Verteilungsdiagramm - Monitoring-System

```mermaid
flowchart TD
    subgraph Client["Client-Rechner (Windows oder Linux)"]
        PLAN["Aufgabenplaner / systemd-Timer"]
        subgraph Python["Python-Laufzeitumgebung"]
            A["mowato.py (Agent)"]
            C["alarm.py"]
        end
        D["Betriebssystem (psutil)"]
        E["Datenordner: config.json, logs/, puffer/"]

        PLAN -->|jede Minute| A
        A -->|Messwerte erfassen| D
        A --> C
        A -->|Puffer, Logs| E
        C -->|Alarm speichern| E
    end

    A -->|HTTP POST /messwerte| B["Backend"]
    C -.->|Optionaler E-Mail-Versand| F["SMTP-Server"]
    F -.-> G["Kunde"]
```
