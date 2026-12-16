# 0020: Measure the temperature on Windows again?

- **Status:** proposed
- **Date:** 2026-12-16
- **Involved:** _(to be filled in by the team)_

## Context

Since [decision 0019](0019-no-windows-temperature.md) the agent reads no
temperature on Windows: `temperature_celsius` is always `null` there. In the
frontend, Windows clients therefore have an empty temperature column, and
temperature alarms only work on Linux. The question came up whether running
the agent as administrator would bring the temperature back. It does not:
`measure_temperature()` returns right away on Windows, and `psutil` has no
`sensors_temperatures()` on Windows at all. So if we want the value, we need
a new way to read it, and this decision has to choose one or keep 0019.

Windows itself has no general interface for the CPU temperature. Programs
like LibreHardwareMonitor read it from the CPU through a kernel driver, and
that needs administrator rights.

We tested the two built-in Windows interfaces on a team laptop (Windows 11,
without administrator rights):

| Interface | Result |
|---|---|
| `Win32_PerfFormattedData_Counters_ThermalZoneInformation` (performance counter) | No thermal zone at all |
| `MSAcpi_ThermalZoneTemperature` (WMI, namespace `root/wmi`) | Error "not supported" |

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Keep 0019, no temperature on Windows | Nothing to do; no driver, no admin rights, no new dependency; the code stays simple | Windows clients never show a temperature; temperature alarms only on Linux |
| B: Read the built-in Windows thermal zones (WMI / performance counter, e.g. through a short PowerShell call) | No new Python package; no extra program; works on Windows and does not touch Linux | Returned nothing on our test laptop; `MSAcpi_ThermalZoneTemperature` needs administrator rights and BIOS support; the value is often a motherboard zone, not the CPU, so it would be misleading |
| C: Bring PyLibreHardwareMonitor back, in a child process, and run the Windows task with administrator rights | Real CPU values; a crash of `pythonnet` only hits the child process (option B of 0019) | Reverses [decision 0009](0009-agent-client-id-privileges-disk.md): the agent runs every minute with full rights; needs a kernel driver (PawnIO, before that WinRing0, which Windows Defender flags as a vulnerable driver); the `pythonnet` crash is still there, only hidden; more processes and code, hard to explain to beginners |
| D: Install the LibreHardwareMonitor program on the Windows client and let the agent read its local web server (`http://localhost:8085/data.json`) | The agent itself stays without administrator rights and without `pythonnet`; no new Python package (the standard library can read JSON over HTTP); Linux stays unchanged | Every Windows client needs an extra program, started as administrator, with its driver and its web server switched on; one more thing to install, update and explain; the JSON format has changed between versions; the port must stay on `localhost` only |

## Decision

Not decided yet. The team decides in the pull request.

Proposal of the author: **A**, because none of the other options brings the
temperature without new risk. B delivered nothing on our own hardware, C
undoes the safety decision 0009, and D moves the problem into an extra
program on every client. If the team really needs the temperature on
Windows, **D** is the option to test next, because the agent keeps its
rights and needs no new package.

## Consequences

Depending on the option the team chooses:

- **A:** Nothing changes in the code. The frontend may show "not measured
  on Windows" instead of an empty cell. Decision 0019 stays accepted.
- **B:** A new function for the Windows thermal zones in
  [temperature.py](../../src/client/collect/temperature.py), with tests
  that replace the Windows call by a fake. The hint text must say that the
  value may not be the CPU.
- **C:** Decision 0009 has to be changed by a new decision as well;
  `PyLibreHardwareMonitor` comes back into `requirements.txt` and into the
  Windows build; the child process needs its own tests and timeouts.
- **D:** The installation guide for Windows clients gets a section on
  LibreHardwareMonitor; the agent reads `data.json` and picks the CPU
  value; when the program is not running, `temperature_celsius` stays
  `null` with a hint.
- With B, C or D, 0019 gets the status "superseded by 0020".
