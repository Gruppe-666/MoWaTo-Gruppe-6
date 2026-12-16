# 0002: Frontend with Python, Flask and server-side rendered pages

- **Status:** accepted
- **Date:** 2026-12-10, Flask chosen on 2026-12-11
- **Involved:** group 6, web framework agreed with the backend team

## Context

According to the [roadmap](../Roadmap.md), a web frontend is to show the
measurements of all clients (M5). Backend and database do not exist yet. So
that the team can still work on the frontend already, it should first run
with made-up data (mock data), see [Frontend plan](../Frontend-Plan.md). For
that we have to decide which technology the frontend is built with.

## Options considered

| Option | Advantages | Disadvantages |
|---|---|---|
| **A: Python with server-side rendered pages** (Flask or FastAPI with Jinja2 templates) | The team stays with Python. Tests with pytest and the existing CI work as before. The mock data source is simply a Python module. Runs on Windows and Linux. | Charts still need some JavaScript or a library. Closely tied to the still open backend decision. |
| **B: Plain HTML, CSS and JavaScript** (without a framework) | You learn the basics of the web. No build step; the mock data is a JSON file. In the cluster a small web server container is enough. | A second programming language. Tests not with pytest, but with other tools. |
| **C: JavaScript framework** (e.g. Vue or React) | Widespread in industry, good for very interactive interfaces. | A lot that is new at once (npm, build tools, components). Steepest learning curve. |
| **D: Streamlit** (Python dashboard library) | The fastest way to something visible, everything in Python. | You learn little about the basics of the web. Little control over structure and look. |

The options were rated for a training team: learning curve, docs, effort and
running on Windows and Linux ([decision 0001](0001-operating-systems.md)).

## Decision

We take **option A: Python with server-side rendered pages**, because the
team is learning Python right now and can keep using tools, tests and CI,
instead of learning a second language and new build tools at the same time.

As the web framework we take **Flask**. This is agreed with the backend
team: frontend and backend use the same framework, so that the team only has
to learn one.

Flask and FastAPI would both fit option A. For us, these points speak for
Flask:

- Few concepts to start with: one function per page, plus an HTML template
  (Jinja2 is already built into Flask).
- Mature, with a lot of docs and many examples for beginners.
- A built-in test client that can be used with pytest.

FastAPI is strong for pure data interfaces (automatic checking of input,
automatic API docs). But it relies heavily on type hints and is designed for
`async`, two topics that are still new to the team.

Data source and status logic still stay independent of Flask (see
[Frontend plan](../Frontend-Plan.md#structure)).

## Consequences

- The frontend lives in `src/frontend/`, its tests in `tests/frontend/`.
- The pages only get their data through an exchangeable data source. At
  first it delivers mock data, later data from the backend.
- `flask` is in `requirements.txt`. Jinja2 is installed along with it.
- The backend is built with Flask too (agreed with the backend team).
- For charts in the detail view a solution still has to be chosen later
  (e.g. a small JavaScript library or an image rendered on the server).
- In the cluster (M6) the frontend runs as a Python container.
