# Documentation – overview

Here is everything you need to know about the project without reading the
code. New team members best read in this order:

1. [Getting started](Getting-Started.md) – set up your computer and start the project
2. [Goals](Goals.md) – where do we want to go?
3. [Inventory](Inventory.md) – what exists already?
4. [Architecture](Architecture.md) – how is it to be built?
5. [Roadmap](Roadmap.md) – in which steps do we get there?
6. [Contributing](../CONTRIBUTING.md) – how do we work together?

## Reference

| Document | Content |
|---|---|
| [Coding guidelines](Coding-Guidelines.md) | Naming, structure of functions, logging, error handling |
| [Tests](Tests.md) | Running and writing tests, examples from the project |
| [AI usage](AI-Usage.md) | How we use AI assistants; instructions for the AI in [AGENTS.md](../AGENTS.md) |
| [Glossary](Glossary.md) | Terms such as soft limit, agent, CI, K3s |
| [Decisions](decisions/README.md) | Why we did something the way we did |
| [Backend API](API.md) | Endpoints, data format and database tables of the backend |
| [Licences and costs](Licenses.md) | Which licences and running costs matter |
| [Frontend plan](Frontend-Plan.md) | Structure of the frontend, first with mock data |
| [Client open questions](Client-Open-Questions.md) | What stayed open in the review of the client |
| [Sequence diagrams](Sequence-Diagrams.md) | How the parts talk to each other, step by step |
| [Deployment diagram](../deployment-diagram.md) | How the agent runs on a computer |
| [Deployment](Deployment.md) | Running backend and database in K3s |
| [Infrastructure and lock-in](Infrastructure-and-Lock-in.md) | Services used, dependency on providers and countermeasures |

## Rules for the documentation

- Documentation is written in English and Markdown (`.md`) and lives in
  `docs/`.
- Diagrams are drawn with [Mermaid](https://mermaid.js.org/) directly in the
  Markdown. GitHub shows them automatically.
- Whoever changes code updates the affected docs in the same pull request.
- Planned things are marked as "planned", so that nobody thinks they already
  exist.
- Links between documents are relative (e.g. `[Tests](Tests.md)`), so that
  they work on GitHub and locally.
