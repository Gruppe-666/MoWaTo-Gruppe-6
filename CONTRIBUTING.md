# Contributing to MoWaTo

These rules make sure that we do not break each other's work and that
everyone can follow what happened. They are deliberately simple. If a rule
does not fit in everyday work, raise it in the team and change this file
with a pull request.

## How a task runs

```mermaid
flowchart LR
    A[Create or take<br/>an issue] --> B[Create a branch<br/>from main]
    B --> C[Small commits]
    C --> D[Run the tests<br/>locally]
    D --> E[Open a<br/>pull request]
    E --> F[Review by<br/>at least 1 person]
    F --> G[CI green?]
    G --> H[Merge into main]
```

1. **Issue:** Every task starts with an issue on GitHub. Use the templates
   "Task" or "Bug". Add yourself as assignee, so that everyone sees who works
   on what.
2. **Branch:** Get the latest state and create a branch of your own:
   ```bash
   git switch main
   git pull
   git switch -c feature/short-description
   ```
3. **Work:** Rather many small commits than one big one at the end.
4. **Check:** Run `pytest` and `ruff check .` before pushing.
5. **Pull request:** Open a PR against `main` on GitHub. The template fills
   in automatically, please work through all points.
6. **Review:** At least one other person looks over it. Whoever reviews asks
   questions instead of giving orders ("Why did you …?").
7. **Merge:** Only when the CI is green and the review is finished.

Never push directly to `main`.

## Branch names

| Prefix | What for | Example |
|---|---|---|
| `feature/` | New feature | `feature/read-ram` |
| `fix/` | Bug fix | `fix/log-path-linux` |
| `docs/` | Documentation only | `docs/extend-glossary` |
| `test/` | Tests only | `test/alarm-edge-cases` |
| `experiment/` | Trying out, may never be merged | `experiment/flask-api` |

Lower case, words joined with hyphens, no umlauts or spaces.

## Commit messages

Commit messages are English ([decision 0011](docs/decisions/0011-project-language-english.md)).
A good commit message says **what** changes and ideally also **why**.
Messages like "changes", "123" or "fix" help nobody later.

```text
Short summary in the imperative (max. about 60 characters)

Optional: why was the change needed? What was the problem before?
Link to an issue: #12
```

Examples:

- ✅ `Measure swap usage in measurement.py`
- ✅ `Fix log path on Linux (#14)`
- ❌ `changes`
- ❌ `small fix`

## Definition of done

A task is only done when all points are met:

- [ ] The code does what the issue describes.
- [ ] There are tests for the new behaviour, and `pytest` passes.
- [ ] `ruff check .` reports no problems.
- [ ] The CI on GitHub is green.
- [ ] New functions have a docstring (see
      [Coding guidelines](docs/Coding-Guidelines.md)).
- [ ] The documentation is updated (e.g. [Inventory](docs/Inventory.md),
      README or Architecture).
- [ ] No passwords, tokens or personal data in the code or in commits.
- [ ] At least one other person has reviewed the PR.

## Reviews: what to look for?

- Do I understand what the code does without asking?
- Do names and structure fit the [Coding guidelines](docs/Coding-Guidelines.md)?
- Are there tests, also for edge cases (e.g. a value exactly at the limit)?
- Does the code also run on operating systems other than your own?
- Were files changed that have nothing to do with the task?

## AI assistants

AI may be used. Rules and tips: [docs/AI-Usage.md](docs/AI-Usage.md).

## Getting help

Whoever is stuck for more than about 30 minutes asks the team. Describe what
you were trying to do, what you tried and which error message appears (as
text, not as a photo of the screen).
