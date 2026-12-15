# Deployment diagram – monitoring system

```mermaid
flowchart TD
    subgraph Client["Client computer (Windows or Linux)"]
        PLAN["Task Scheduler / systemd timer"]
        subgraph Python["Python runtime"]
            A["mowato.py (agent)"]
            C["alarm.py"]
        end
        D["Operating system (psutil)"]
        E["Data folder: config.json, logs/, buffer/"]

        PLAN -->|every minute| A
        A -->|collect measurements| D
        A --> C
        A -->|buffer, logs| E
        C -->|store alarm| E
    end

    A -->|HTTP POST /measurements| B["Backend"]
    C -.->|optional email| F["SMTP server"]
    F -.-> G["Customer"]
```
