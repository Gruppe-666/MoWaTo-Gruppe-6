# Coding guidelines

Goal: everyone in the team should understand other people's code as quickly
as their own. The rules follow [PEP 8](https://peps.python.org/pep-0008/),
the official Python style, and what already works well in the project.

## Language

- **Identifiers, comments, docstrings, output, docs, commit messages and pull
  requests in English**
  ([decision 0011](decisions/0011-project-language-english.md)), e.g.
  `check_value`, `measure_disks`.
- Use the usual technical term rather than inventing one (`hostname`,
  `threshold`, `buffer`).

## Naming

| What | Style | Example |
|---|---|---|
| Functions, variables | `lower_with_underscore` | `measure_processes`, `log_file` |
| Constants | `UPPER_WITH_UNDERSCORE` | `DEFAULT_THRESHOLDS`, `HARD` |
| Classes | `CapitalisedWords` | `PostgresStorage` |
| Files / modules | `lower_with_underscore.py` | `test_checks.py` |

Function names describe an action (`measure_ram`, `check_thresholds`,
`write_log`). Avoid names like `test1`, `x` or `script-1`.

## Structure of a function

- A function does **one** thing. Measuring, checking and output are separate
  tasks. Good model: `alarm.py`.
- Every function gets a docstring that says in one sentence what it does:
  ```python
  def check_value(value, soft_limit, hard_limit):
      """Compares a value with the thresholds and returns the level."""
  ```
- Values that can change (paths, limits, servers) are passed as parameters
  and not written into the code.
- Functions return their result with `return`. That makes them testable.

## Structure of a script

- Imports are at the top: first the standard library, then external packages
  (`psutil`), then our own modules, each group separated by a blank line.
- Code that should run at startup is under `if __name__ == "__main__":`.
  Otherwise it already runs when another module or a test only imports the
  file.
- Do not create folders or open files on import.

## Operating systems

The project runs on several clients. Therefore:

- Build paths with `os.path.join` or `pathlib`, not with `\` or `/` by hand.
- Avoid fixed Windows paths like `C:\Logs` or offer them as the default value
  of a parameter.
- If something only works on one system, say so in the docstring and in the
  [Inventory](Inventory.md).

## Output and logging

- `print` for output the human should see in the terminal.
- Log files for everything that must be traceable later.
- Log files are not committed (`*.log` is in `.gitignore`).

## Error handling

- Only catch errors you can handle sensibly, and then specifically
  (`except OSError`), not `except:` or `except Exception:` without a reason.
- An error must not disappear silently: at least log it. Model: `check_alarm`
  logs when sending the email fails.

## Secrets

- Passwords, tokens and real email addresses never belong in the code, in
  commits or in issues.
- Configuration comes from environment variables (backend, frontend) or a
  `config.json` that is not committed (agent). An example file without real
  values may go into the repository.
- Committed by accident? Tell the team at once. The password must then be
  changed; deleting it in the next commit is not enough.

## Tools

Rules for the code checker Ruff are in `pyproject.toml`. Before every push run:

```bash
ruff check .
```

The editor uses the same rules, so most problems are shown while you type.

## New dependencies

A new library only goes into a requirements file after a short agreement in
the team. The pull request says what it is needed for. Runtime packages go
into `requirements.txt` (or `src/backend/requirements.txt` and
`src/frontend/requirements.txt`), tools for development into
`requirements-dev.txt`. Write the minimum version, e.g. `flask>=3.1`.
