# 0019: No temperature measurement on Windows

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

On Windows the agent read the CPU temperature with the package
PyLibreHardwareMonitor. That package runs .NET code through `pythonnet`.
`pythonnet` crashes Python when the process exits (access violation in
`Python.Runtime.PyObject.Finalize`, known open bug
[pythonnet#1977](https://github.com/pythonnet/pythonnet/issues/1977)). The
built Windows agent ended with exit code 139 in CI. Also, without
administrator rights ([decision 0009](0009-agent-client-id-privileges-disk.md))
Windows usually reports no CPU temperature at all. So the risk is high and
the benefit is low.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: Close the .NET objects cleanly before Python exits | Keeps the temperature on Windows | Depends on the open `pythonnet` bug; we would have to find and test the fix ourselves; the benefit is small without administrator rights |
| B: Measure the temperature in a child process | A crash only hurts the child, not the agent | More code and more processes for a small value; the crash of the child can still hide problems; hard to explain to beginners |
| C: Remove the package, read no temperature on Windows | No `pythonnet`, no crash, fewer dependencies, simpler code | No temperature on Windows at all; the frontend shows no CPU value for Windows clients |

## Decision

We take **C**, because the risk of a crash in every run is greater than
the value of a temperature that Windows usually does not report anyway.

- On Windows the agent does not read temperatures. `measure_temperature()`
  returns `cpu_celsius` None, an empty list of values and a hint that says
  why.
- Linux stays as it is: `psutil` reads the temperatures.
- `PyLibreHardwareMonitor` is removed from `requirements.txt` and from the
  build of the Windows agent.

## Consequences

- Windows clients send no CPU temperature. Alarms for the temperature
  work only on Linux.
- The CI build for Windows no longer needs `--collect-all`.
- The real measurement on Windows in CI no longer loads .NET.
- If the team wants a Windows temperature again, a new decision is needed.
  Options A and B above are the starting points, and B is the first thing to
  test.
- Details of the sensor rights and the hint text: see
  [temperature.py](../../src/client/collect/temperature.py).
