# Client (agent) open questions

As of: 2026-12-15, after rewriting the agent (`python mowato.py`, code in
`src/client/`).

This list collects what stayed open in the review of the client. Questions
that need a decision are recorded as a decision following
[the template](decisions/0000-template.md). Bugs and clean-up work make good
issues. Please tick off or remove points that are done.

## Done with the new agent

| Question | Answer |
|---|---|
| 1. Which program is "the agent"? | Only one now: `python mowato.py` (`src/client/agent.py`). It measures everything, checks all thresholds and sends to the backend. `monitoring.py`, `BenutzerAuslesen.py`, `KerneAuslesen.py` and the old `mowato.py` went into it and were removed. |
| 2. Measuring interval | One minute through the task scheduler ([decision 0003](decisions/0003-scheduled-measurement.md)). |
| 3. Admin rights of the Windows task | Without admin rights; the CPU temperature on Windows is then mostly `null` ([decision 0009](decisions/0009-agent-client-id-privileges-disk.md)). |
| 4. Autostart on Linux | systemd timer of the user: `python mowato.py autostart setup`. |
| 6. Client ID | Hostname, can be overridden in `config.json` ([decision 0009](decisions/0009-agent-client-id-privileges-disk.md)). |
| Bug: CPU load per process always 0 | Fixed: two calls, with the pause of the CPU measurement in between (`measurement.prepare_processes`). |
| Bug: logs in the working folder (`System32`) | Fixed: all files are in the data folder from `paths.py`. |
| Duplicate code (cores, users) | Removed, everything is in `measurement.py`. |
| Base64 PowerShell in `windows_aufgabe.py` | Gone: without admin rights a simple `schtasks` call is enough (`autostart.py`). |
| Leftovers `script-1.py`, `festplatten_schwellenwerte.py`, `system.py`, `C:/` as default path | Removed. |

## Questions that need a decision

### 5. Thresholds

The agent checks disk, process count, CPU, RAM and temperature. The
thresholds are in `config.json` (defaults in `src/client/system/config.py`, the same
as in the frontend). Only this is still open:

- How high are the thresholds in the end? Especially the temperature
  (preliminary 80 / 90 °C).
- Should agent and frontend use the same source for the thresholds? Today
  they are in two places.

### 6. Data format for the backend (important for M4)

The agent sends in the format from [API.md](API.md) and sends all further
measurements along under `details`. Still open:

- The `timestamp` has no time zone. The backend rejects time zones for now.
- The JSON has no schema version. That is a number for the data format, so
  that the backend can tell old and new clients apart.
- The backend does not store `details` yet.

## Bugs

- [ ] When the hard limit is exceeded, every run sends an email, so up to
      one per minute. A cooldown is missing.

## Clean-up

- [x] `deployment-diagram.md` is in `docs/` now (it was in the main folder).
- [ ] In the Inventory, "The CI only tests on Linux" is outdated. Since
      PR #16 there is a Windows pipeline; the point can be ticked off.
