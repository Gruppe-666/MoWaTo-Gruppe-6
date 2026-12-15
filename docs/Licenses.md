# Licences and costs

As of: 15 December 2026

This overview describes the current state of development. It is not legal
advice. Licence and product terms can change; before commercial use, check
the current terms of the providers.

## Project licence

MoWaTo is under the [MIT licence](../LICENSE). It allows use, copying,
changing and passing on. When passing it on, the MIT notice and the copyright
notice must be kept. The software is provided "as is", without warranty or
liability.

## Components in use

The packages are listed in [requirements.txt](../requirements.txt) and
[src/backend/requirements.txt](../src/backend/requirements.txt).

| Component | Use | Licence | Costs |
|---|---|---|---|
| Python | Runtime for agent, backend, frontend and tests | Python Software Foundation License (PSF) | No licence fee |
| psutil | Process, CPU, memory and uptime measurement | BSD-3-Clause | No licence fee |
| PyLibreHardwareMonitor | Temperature sensors, only installed on Windows | MPL-2.0 | No licence fee |
| Flask | Web frontend and backend ([decision 0002](decisions/0002-frontend-technology.md), [0004](decisions/0004-backend-technology.md)); brings Jinja2 and Werkzeug along (both BSD-3-Clause) | BSD-3-Clause | No licence fee |
| pytest | Automated tests | MIT | No licence fee |
| Ruff | Code checks in the CI | MIT | No licence fee |
| K3s | Cluster deployment | Apache-2.0 | No licence fee for the software |

All components listed are free open-source software. If MoWaTo is passed on,
the licence texts of the included packages should be added or documented in a
list of dependencies.

PyLibreHardwareMonitor is under the Mozilla Public License 2.0 (MPL-2.0).
That is a weak copyleft: if you change the files of the package itself and
pass them on, these changes must also be published under MPL-2.0. Our own
code, which only uses the package, can stay under MIT.

## Components still to be checked

Backend and database are chosen ([0004](decisions/0004-backend-technology.md),
[0005](decisions/0005-database-postgresql.md)), but the licences of
`psycopg`, `waitress` and PostgreSQL are not yet entered in the table above.
When checking, look at:

- Licence of the framework and all packages it brings along
- Licence of the database system and optional extensions
- Own server or managed cloud offer
- Copyleft duties when passing on the application
- Terms for educational, commercial or production use
- Costs for support, security updates and storage

The licence check belongs in the respective
[decision](decisions/0000-template.md).

## Operation and services

| Cost item | Current assessment |
|---|---|
| GitHub repository | Public: no fee. Private repositories depend on the chosen plan |
| GitHub Actions | According to GitHub, standard runners are currently free for public repositories; private repositories use a free quota and can cost money beyond it. We use Linux and Windows runners (`ci.yml`, `ci-windows.yaml`) |
| Local Python environment | No software licence; existing Windows or Linux computers |
| Windows clients | Need a valid Windows licence. MoWaTo itself needs no additional one |
| Linux clients | Community distributions mostly have no licence fee. Support, enterprise or managed offers can cost money |
| K3s cluster | K3s itself is free. Costs arise for hardware, power, network, maintenance, backups and possibly cloud resources |
| SMTP / email | Local test server without running fees; an external mail service often charges by volume, domain or users |
| Database / backend operation | Depends on how it is run (self-hosted or hosted) |

The exact GitHub quotas and prices can change. They are on the billing page
of the respective GitHub account.

## Windows and sensor rights

PyLibreHardwareMonitor is only installed and used on Windows; on Linux
`psutil` reads the temperatures. For CPU values Windows mostly needs
administrator rights. The agent deliberately runs without them
([decision 0009](decisions/0009-agent-client-id-privileges-disk.md)), so the
CPU temperature is mostly missing on Windows. That costs no licence fee.

## Checks for new dependencies

Before a new dependency goes into `requirements.txt`:

1. Check the licence of the dependency (SPDX identifier, e.g. `MIT`, is on
   PyPI).
2. Check the packages it brings along itself.
3. Find copyleft, naming and patent clauses.
4. Add it to this overview.
5. Check costs for hosting, support or per user or computer.
6. For new technology or a paid service, write a
   [decision](decisions/0000-template.md).

## Sources

- [MoWaTo MIT licence](../LICENSE)
- [Python licence](https://docs.python.org/3/license.html)
- [psutil on PyPI](https://pypi.org/project/psutil/)
- [PyLibreHardwareMonitor on PyPI](https://pypi.org/project/PyLibreHardwareMonitor/)
- [LibreHardwareMonitor licence](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/blob/master/LICENSE)
- [Flask on PyPI](https://pypi.org/project/Flask/)
- [pytest on PyPI](https://pypi.org/project/pytest/)
- [Ruff on PyPI](https://pypi.org/project/ruff/)
- [K3s licence](https://github.com/k3s-io/k3s/blob/master/LICENSE)
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
