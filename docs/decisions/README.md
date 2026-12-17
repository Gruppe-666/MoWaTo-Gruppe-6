# Decisions

Here we record **what** we decided and **why**. That way nobody has to guess
in half a year why, say, a certain database was chosen, and new team members
can read up on the reasons.

In software development such documents are often called *Architecture
Decision Records* (ADR).

## When do I write a decision down?

Whenever the team agrees on something that is hard to change again or that
affects everyone, for example:

- Choice of a technology (database, frontend framework, web framework)
- Format of the data between client and backend
- Supported operating systems and Python version
- Important working rules

## How?

1. Copy [`0000-template.md`](0000-template.md).
2. Take the next free number, e.g. `0012-short-title.md`.
3. Fill it in and submit it as a pull request. The discussion happens in the
   PR.
4. After the merge, add the entry to the list below.

An accepted decision is not rewritten any more. If it changes, a new
decision is written, and the old one gets the status "superseded by 00XX".
(Translating all decisions into English with
[0011](0011-project-language-english.md) did not change their content.)

## List

| No. | Title | Status |
|---|---|---|
| [0001](0001-operating-systems.md) | The agent supports Windows and Linux | accepted |
| [0002](0002-frontend-technology.md) | Frontend with Python, Flask and server-side rendered pages | accepted |
| [0003](0003-scheduled-measurement.md) | Regular measuring through the task scheduler of the operating system | accepted |
| [0004](0004-backend-technology.md) | The backend is built with Flask | accepted |
| [0005](0005-database-postgresql.md) | Measurements are stored in PostgreSQL | accepted |
| [0006](0006-api-data-format.md) | API and data format follow the mock data of the frontend | accepted |
| [0007](0007-client-authentication.md) | Clients and frontend log in with a shared key | accepted |
| [0008](0008-measurement-retention.md) | Measurements are kept for 30 days and deleted at night | accepted |
| [0009](0009-agent-client-id-privileges-disk.md) | Agent: hostname as client ID, Windows task without admin rights, fullest drive counts | accepted |
| [0010](0010-image-registry-ghcr.md) | The backend image is in the GitHub Container Registry | accepted |
| [0011](0011-project-language-english.md) | The project language is English | accepted |
| [0012](0012-architecture-layers.md) | Three programs, one shared package, folders by layer | accepted |
| [0013](0013-python-version.md) | Python 3.14 is the minimum, CI tests 3.14 and 3.15 | accepted |
| [0014](0014-vagrant-test-vm.md) | A Vagrant VM with VirtualBox and Ubuntu 24.04 runs K3s | accepted |
| [0015](0015-keel-pull-deployment.md) | Keel in K3s rolls out new images (pull instead of push) | accepted |
| [0016](0016-database-outside-k3s.md) | PostgreSQL runs as a Docker container outside K3s | accepted |
| [0017](0017-client-release-latest.md) | Every push to main publishes the client as release "latest" | accepted |
| [0018](0018-frontend-chartjs-basic-auth.md) | Charts with Chart.js from the repository, access by basic auth of Traefik | accepted |
| [0019](0019-no-windows-temperature.md) | No temperature measurement on Windows | accepted |
| [0020](0020-windows-temperature-again.md) | Measure the temperature on Windows again? | proposed |

## Open questions that need a decision

From [Architecture.md](../Architecture.md#open-architecture-decisions):

Concrete questions and suggestions about the client: [Client open questions](../Client-Open-Questions.md).

- How the client is installed (operating systems: see 0001)
- Thresholds per metric (the metrics themselves: see [Goals](../Goals.md#measurements); measuring interval: one minute, see 0003)
- Time zone and schema version in the data format (basic format: see 0006, client ID: see 0009)
- Handling of configuration, secrets, updates and outages
