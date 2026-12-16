# Project goals

## Summary

MoWaTo is a training project. In the end there should be a monitoring
solution that is installed on several computers (clients). A client program
(agent) records measurements in the background and sends them to a central
service. The service stores the data and shows it in a web frontend.
Backend, database and frontend run in a K3s cluster. The cluster runs in a
virtual machine (VM) that Vagrant creates from a file in the repo. That way
every team member can rebuild the deployment environment on their own
computer.

Besides the product, the second goal is that the team learns how software
development in a team works (see [Learning goals](#learning-goals)).

## Planned data flow

```mermaid
flowchart LR
    subgraph Clients["Clients (Windows and Linux)"]
        A1[Agent]
        A2[Agent]
    end
    subgraph VM["Vagrant VM (Linux)"]
        subgraph K3s["K3s cluster"]
            B[Backend]
            D[(Database)]
            F[Web frontend]
        end
    end
    A1 -->|measurements| B
    A2 -->|measurements| B
    B --> D
    F -->|queries| B
    N[Human in the browser] --> F
```

1. The agent is installed on one or more computers.
2. It records the agreed measurements every minute.
3. It checks the values against soft and hard limits (see `alarm.py`).
4. It sends the measurements to the backend.
5. The backend stores the data in the database.
6. The frontend shows the data as a monitoring overview.

Backend, database and frontend run as containers in K3s. K3s itself runs in a
Linux VM that Vagrant creates and sets up with `vagrant up`. The planned flow
is shown in [diagram 3 of the sequence diagrams](Sequence-Diagrams.md#diagram-3-deployment-in-k3s-on-vagrant-planned-m6).

## Supported operating systems

The agent runs on **Windows and Linux**. Reasons and consequences:
[decision 0001](decisions/0001-operating-systems.md).

## Measurements

| Measurement | Description | Implemented in |
|---|---|---|
| Disk usage | Used space in % per drive; the fullest one goes to the backend | `src/client/collect/measurement.py` |
| Process count | Number of running processes | `src/client/collect/measurement.py` |
| CPU usage | Usage in %, total and per core, frequency, load average | `src/client/collect/measurement.py` |
| RAM usage | Used memory and swap in % | `src/client/collect/measurement.py` |
| CPU cores | Physical and logical cores (device info) | `src/client/collect/measurement.py` |
| Logged-in users | Who is logged in, since when | `src/client/collect/measurement.py` |
| Resource-heavy processes | The processes with the highest CPU or RAM load | `src/client/collect/measurement.py` |
| Uptime | How long the computer has been running | `src/client/collect/measurement.py` |
| Network | Sent and received data, network cards with IPv4 address | `src/client/collect/measurement.py` |
| Battery | Charge and power supply, if present | `src/client/collect/measurement.py` |
| Temperature | CPU/system temperature, if the computer delivers it | `src/client/collect/temperature.py` |

The agent checks thresholds for disk, process count, CPU, RAM and temperature
(`src/client/alerting/checks.py`). All values go to the backend: the five main values
as fields of their own, everything else under `details`.

Note on the temperature: `psutil` only delivers temperatures reliably on
Linux. On Windows the agent uses PyLibreHardwareMonitor, which mostly needs
administrator rights ([decision 0009](decisions/0009-agent-client-id-privileges-disk.md)).

The thresholds per metric are preliminary defaults in `src/client/system/config.py`
and still have to be agreed.

## Project status

The agent measures, checks and sends to the backend; the backend stores in
PostgreSQL; the frontend shows the data. The Vagrant VM and the full K3s
deployment are still being built. What comes next is in the
[Roadmap](Roadmap.md).

Decisions made so far and still open questions:
[Decisions](decisions/README.md).

## Learning goals

During the project the team is to learn:

- **Python:** functions, modules, command line arguments, error handling.
- **Testing:** writing tests with pytest, using mocks, writing testable code.
- **Git and GitHub:** branches, commits, pull requests, reviews, resolving
  conflicts.
- **Collaboration:** planning tasks with issues, documenting decisions.
- **Client-server:** how programs exchange data through an API.
- **Databases:** storing and querying measurements permanently.
- **Operations:** CI/CD, virtual machines with Vagrant, containers and
  deployment in K3s.

## Guidelines

- The parts have clearly separated tasks: client, backend, database, frontend
  and deployment.
- The client sends measurements reliably and traceably.
- The monitoring overview shows the measurements understandably.
- Decisions are documented as soon as they are made together.
- The implementation happens step by step. This document describes the
  planned final state, not only finished features.
