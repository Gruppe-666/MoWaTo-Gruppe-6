# 0001: The agent supports Windows and Linux

- **Status:** accepted
- **Date:** 2026-12-06
- **Involved:** group 6

## Context

The agent is meant to run on several computers later. Some prototype scripts
(`BenutzerAuslesen.py`, `KerneAuslesen.py`) use fixed Windows paths
(`C:\Logs`) and Windows commands (`taskkill`). We have to decide which
operating systems we develop for.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| Windows only | The existing scripts already run | Servers and the K3s environment typically run on Linux; excludes Linux clients |
| Linux only | Fits the server world | The existing scripts would have to be rebuilt; many workstations run Windows |
| Windows and Linux | Covers workstations and servers; good practice for platform-independent code | More testing effort; some values (e.g. temperature) have to be read differently per system |

## Decision

The agent supports **Windows and Linux**.

## Consequences

- Paths are built with `os.path` or `pathlib`, not written in as fixed text.
- System-dependent code (e.g. starting or stopping a process in the
  background) is wrapped in functions of its own and clearly marked.
- The CI should run the tests on Windows and Linux.
- Values that a system does not deliver (e.g. temperature) are reported as
  "not available" instead of the program crashing.
- `BenutzerAuslesen.py` and `KerneAuslesen.py` must be adapted, see
  [Inventory](../Inventory.md#known-construction-sites).
