# Verteilungsdiagramm - Monitoring-System

```mermaid
flowchart TD
    subgraph Windows["Windows-Rechner"]
        subgraph Python["Python-Laufzeitumgebung"]
            A["festplatten_schwellenwerte.py"]
            B["monitoring.py"]
            C["alarm.py"]
        end
        D["Dateisystem"]
        E["alarm.log"]

        A --> B
        A --> C
        B -->|Messdaten erfassen| D
        C -->|Alarm speichern| E
    end

    C -.->|Optionaler E-Mail-Versand| F["SMTP-Server"]
    F -.-> G["Kunde"]
```
