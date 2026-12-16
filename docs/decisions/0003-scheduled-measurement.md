# 0003: Regular measuring through the task scheduler of the operating system

- **Status:** accepted (2026-12-15)
- **Date:** 2026-12-11
- **Involved:** group 6, Konrad

## Context

The agent is to record its measurements regularly (see
[Goals](../Goals.md)). There were three ways side by side for this in the
project: `mowato.py --install-autostart` (Windows task, one run per minute),
`automatisches_monitoring.py` (an endless loop that starts `monitoring.py`)
and, since PR #22, `monitoring.py --intervall`. Three ways for the same task
are confusing and already led to duplicate entries in `benutzer.log`.
`automatisches_monitoring.py` was therefore removed with PR #22. It is open
which of the two remaining ways applies for continuous operation.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: The task scheduler of the operating system starts a single run every minute (Windows: Task Scheduler through `--install-autostart`; Linux: cron or a systemd timer) | Keeps running after a restart and logout; if one run crashes, the next one starts anyway; no Python process running all the time; already done and tested for Windows | Not implemented on Linux yet; setup differs per operating system; the shortest interval is one minute |
| B: Python loop `monitoring.py --intervall` in continuous operation | One way for Windows and Linux; easy to understand; any interval in seconds | Ends at logout, restart or crash and must then be restarted by hand; you have to keep the process in the background yourself |
| C: `automatisches_monitoring.py` (a loop starts `monitoring.py` as a subprocess) | – | Duplicates B; wrote users twice into the log; already removed |

## Decision

We take **A, the task scheduler of the operating system**, for continuous
operation, because it survives restarts and crashes and there is already a
tested implementation for Windows. `monitoring.py --intervall` stays for
tests by hand and demonstrations.

**Addendum 2026-12-15:** With the new agent the commands are
`python mowato.py autostart setup` (task scheduler) and
`python mowato.py run --interval 60` (by hand). On Linux the task scheduler
is a systemd timer of the user. The task runs without administrator rights
([decision 0009](0009-agent-client-id-privileges-disk.md)). The English
command names come from [decision 0011](0011-project-language-english.md).

## Consequences

- Linux still needs a setup with cron or a systemd timer
  (done: systemd timer, `src/client/autostart.py`).
- A single run must end with an exit code other than 0 on an error, so that
  the task scheduler shows the error. `monitoring.py` already does this
  without `--intervall`.
- The interval of one minute is preliminary; the exact value is an open
  question of its own (see [Decisions](README.md#open-questions-that-need-a-decision)).
