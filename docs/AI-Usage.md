# Using AI in the project

AI assistants such as GitHub Copilot or ChatGPT can help a lot with learning
or prevent it. This page describes how we use them in the team.

The instructions for the AI itself are in [AGENTS.md](../AGENTS.md). How the
tools are set up is described below under [AI environment](#ai-environment).

## Principle

**You are responsible for every piece of code you commit, even if an AI
wrote it.** If you cannot explain a line in the review, it does not belong in
the pull request.

## Good use

| Instead of … | … rather |
|---|---|
| "Write me the function for RAM usage." | "I want to measure the RAM usage. Which psutil function fits, and what do I have to watch out for?" |
| Paste an error message and take over the solution | "Explain this error message to me. What is the cause?" Then fix it yourself. |
| Take over a big block of code unread | Go through it line by line and ask about what you do not understand. |
| AI writes code and tests | You think of the test cases (normal, edge, error case), the AI helps with the wording. |
| "Make this better." | "What could be improved in this function, and why?" |

## Asking good questions

A good question to the AI contains:

1. **Context:** Which file, which milestone, which issue?
2. **Goal:** What should work in the end?
3. **State:** What have you tried already? Which error message appears?
4. **Wish:** Do you want a hint, an explanation or a finished solution?

## Checking what the AI delivers

AI answers sound confident but are sometimes wrong. Always check:

- [ ] Does `python -m pytest` pass?
- [ ] Do the functions used really exist? (Look them up in the docs quickly,
      e.g. [psutil](https://psutil.readthedocs.io/).)
- [ ] Does the code run on Windows **and** Linux?
- [ ] Does the code fit our [Coding guidelines](Coding-Guidelines.md)?
- [ ] Did the AI change files that have nothing to do with the task?
- [ ] Can I explain every line?

## What never belongs in an AI chat

- Passwords, tokens, credentials
- Real email addresses or personal data of people
- Contents of log files with user names, without making them unrecognisable
  first

## Mention it in the pull request

If an essential part was written with AI help, say so briefly in the PR, e.g.
"Thought of the test cases myself, wording with AI help". That is nothing to
be ashamed of. It helps the review to look more closely.

## AI environment

All AI tools in the project use the same rules, skills and MCP servers. Each
thing is maintained **in exactly one place**.

| What | File |
|---|---|
| Project rules for the AI | `AGENTS.md` |
| Skills (recurring workflows) | `.github/skills/<name>/SKILL.md` |
| MCP servers | `.vscode/mcp.json` |
| Editor settings | `.vscode/settings.json` |
| Recommended extensions | `.vscode/extensions.json` |

Tools that do not read these files (e.g. ChatGPT in the browser): give the
content of `AGENTS.md` at the start of the chat.

### MCP servers

| Server | What for | Login |
|---|---|---|
| **Context7** | Current documentation of libraries (psutil, pytest, Flask, …). Prevents the AI from inventing functions. | none |
| **GitHub** | Read and edit issues, pull requests and CI status | Log in with the GitHub account |
| **Playwright** | Control a browser and test web interfaces (from milestone M5) | none, needs Node.js |

Context7 and GitHub are external services: what you ask there goes to these
services. Do not write secrets into requests.

### Safety rules

- **Do not allow tool calls automatically.** VS Code asks before the AI runs
  a command in the terminal or uses an MCP tool. Keep this prompt on, so no
  "Always allow" and no global auto-approve. With the GitHub server the AI can
  change issues, branches and pull requests in the name of your account.
- **Only trust a workspace if you know its source.** A foreign repository
  can bring MCP servers and tasks of its own through `.vscode/`. In
  "Restricted Mode" they are not started.
- **Pin versions.** Locally started MCP servers have a fixed version (e.g.
  `@playwright/mcp@0.0.86`), no `@latest`. Updates happen on purpose with a
  pull request.
- **Look at the diff before every commit.** Only commit files you chose
  yourself.

### Setting up (VS Code with GitHub Copilot)

1. Open the project in VS Code and install the recommended extensions
   (VS Code asks automatically).
2. Open `.vscode/mcp.json` and click "Start" for every server. For GitHub
   choose "Auth" and log in with the GitHub account.
3. Check: click the tool icon in the chat. All three servers should be
   connected.
