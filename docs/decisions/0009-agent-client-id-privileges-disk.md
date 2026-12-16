# 0009: Agent: client ID, privileges on Windows and disk value

- **Status:** accepted
- **Date:** 2026-12-15
- **Involved:** Konrad

## Context

The agent was rewritten (`src/client/agent.py`) and now sends to the
backend. For that, three questions from the
[client open questions](../Client-Open-Questions.md) had to be answered:
how does the backend recognise a client? Does the Windows task run with
administrator rights? Which value goes into `disk_percent` when a computer
has several drives?

## Options considered

**Client ID**

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Hostname, can be overridden in `config.json` | Readable in the frontend at once (`pc-lab-01`); no file needed | If a computer is renamed, it shows up as a new client |
| B: Random UUID, saved at the first run | Stays the same when renamed; certainly unique | Not readable in the frontend; lost if the data folder is deleted |

**Privileges of the Windows task**

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Without administrator rights | Safer: a bug in the agent cannot damage the system; no UAC prompt | CPU temperature on Windows mostly `null` |
| B: With administrator rights (`/RL HIGHEST`) | CPU temperature readable | The program runs with full rights every minute; UAC during setup |

**Disk value**

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Fullest drive | A full data drive raises an alarm too | You cannot see directly in the frontend which drive is full |
| B: Only the system drive (`C:\` or `/`) | Unambiguous, always the same drive | Full data drives go unnoticed |

## Decision

- **Client ID:** We take **A, the hostname**, because it is readable in the
  frontend. Whoever needs another name sets `client_id` in `config.json`.
- **Privileges:** We take **A, without administrator rights**, because
  safety matters more than the temperature. The backend allows
  `temperature_celsius: null`.
- **Disk:** We take **A, the fullest drive**, so that no full drive is
  overlooked. All drives are additionally under `details.disks` in the
  message.

## Consequences

- On Windows the CPU temperature is mostly missing. Whoever needs it can
  start the agent by hand as administrator.
- Snap packages (`squashfs`) and CDs (`iso9660`, `udf`) do not count as
  disks. They are always 100 % full and would otherwise raise alarms all the
  time.
- If a computer is renamed, a new history starts in the frontend.
- Still open: time zone and schema version in the data format.
