---
name: document-decision
description: Record an architecture or technology decision as an ADR in docs/decisions/. Use when the team chooses a technology, interface, platform or working rule, or wants to compare options for one.
---

# Document a decision

1. Read `docs/decisions/README.md` and the template
   `docs/decisions/0000-template.md`. Find the next free number.
2. Clarify with the human: which question is being decided, who was
   involved, which options are there? Done when at least two options are
   named.
3. Research advantages and disadvantages for every option, for libraries
   through Context7. Rate them for a training team: learning curve, docs,
   effort, Windows and Linux.
4. Write `docs/decisions/NNNN-short-title.md` following the template.
   Status `proposed` as long as the team has not agreed; the team makes the
   decision.
5. Add the decision to the list in `docs/decisions/README.md` and remove it
   from the open questions. Link to it from affected documents
   (`docs/Goals.md`, `docs/Architecture.md`, `docs/Roadmap.md`).
   Done when all links work.
