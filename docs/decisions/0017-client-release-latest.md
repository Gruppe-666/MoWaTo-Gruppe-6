# 0017: Every push to main publishes the client as release "latest"

- **Status:** accepted
- **Date:** 2026-12-16
- **Involved:** Konrad

## Context

The client runs on the computers of the team and is installed from a single
file (decision 0001: Windows and Linux). Nobody should have to build the
client by hand, and the people who test the client need to know which
version they have. The backend and frontend already get a new image at every
push to `main` (decision 0010).

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| A: GitHub Actions builds the client with PyInstaller at every push to `main` and replaces the release `latest` | Always the newest state of `main`; one fixed download link; no version numbers to manage | Only the newest state exists, no old versions; a broken build replaces the release only when the build succeeds |
| B: Release with a version number for each tag | Old versions stay available; clear history | Somebody has to create tags; the team has to know which tag is current |
| C: Build by hand and copy the files | No CI setup | Manual work; easy to forget; not traceable |

## Decision

We take **option A**, because it needs no manual step and the download link
never changes. The workflow `.github/workflows/client-build.yml` builds on
Linux and on Windows, runs a smoke test (`--help` and `measure --json`) and
on `main` replaces the release `latest`. Windows also builds the program
`mowato-agentw.exe` without a console window.

## Consequences

- The release `latest` always describes the last commit on `main`. The
  commit is written into the release notes, so a problem can be traced back.
- The smoke test runs the real program, but on Windows this does not show
  that the temperature works (see the notes in the handover of the
  deployment session). A real measurement on Windows must be checked by hand.
- `contents: write` is needed for the job. An organisation rule can block it;
  then the setting in *Settings → Actions → General → Workflow permissions*
  must allow it.
- If the team later needs old versions, option B can be added without
  changing the build.
