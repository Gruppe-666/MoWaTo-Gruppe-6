# Glossary

Terms used in the project. Something missing? Just add it, in alphabetical
order.

| Term | Meaning |
|---|---|
| **ADR** (Architecture Decision Record) | A short document that records a decision and its reasons. Ours are in [docs/decisions/](decisions/README.md). |
| **Agent** | A program that runs in the background on a client and collects measurements. Ours: `python mowato.py`, code in `src/client/`. |
| **API** | Interface through which programs talk to each other, e.g. the client with the backend. |
| **Autoplay block** | Browsers only play sounds after you have clicked or tapped on the page. That is why the alarm sound in the frontend needs the "Sound on" button. |
| **Backend** | Central service that receives, checks and stores the data of the clients. In `src/backend/`, see [API](API.md). |
| **Bearer key** | A secret text that a program sends in the HTTP header `Authorization: Bearer <key>` to log in. The agent uses `client_key` from `config.json`. |
| **Branch** | A working copy of its own in the Git repository. Changes there do not disturb `main`. |
| **Buffer** | Temporary storage. In the agent, the folder `buffer/` with measurements the backend has not received yet; they are sent at the next run. |
| **CI** (Continuous Integration) | Automatic check at every push. Ours: GitHub Actions runs `pytest`, see `.github/workflows/ci.yml`. |
| **Client** | A monitored computer on which the agent runs. |
| **Commit** | A saved state of changes in Git, with a message. |
| **Container image** | A packaged program with everything it needs (Python, packages, code). Docker builds it from a `Dockerfile`; K3s starts containers from it. Ours: `ghcr.io/gruppe-666/mowato-backend`, see [Deployment](Deployment.md). |
| **CronJob** | Kubernetes object that starts a short program on a schedule. Ours deletes old measurements every night at 03:00 (`deploy/k3s/40-cleanup.yaml`). |
| **CSS** | Language that defines the look of a web page (colours, spacing, font). Ours is in `src/frontend/static/style.css`. |
| **Database** | Stores the measurements permanently. Ours is PostgreSQL, see [decision 0005](decisions/0005-database-postgresql.md). |
| **Docker** | Tool that starts programs in isolated containers. We use it for a test database, see [Tests](Tests.md#database-tests). |
| **Docstring** | Description text in `"""…"""` directly below a function. |
| **Exit code** | Number a program ends with. 0 means "all good", anything else "error". The task scheduler shows it. In the agent: 0 sent, 1 buffered or rejected, 2 error. |
| **Fixture** | Prepared test data that pytest passes to a test as a parameter, e.g. `sample_measurements` from `tests/conftest.py` or `tmp_path`. |
| **Flask** | Python library (web framework) we build the frontend and the backend with. See [decision 0002](decisions/0002-frontend-technology.md). |
| **Frontend** | Web interface on which you look at the measurements. See [Frontend plan](Frontend-Plan.md). |
| **Hard limit** | Upper threshold. If it is exceeded, there is an alarm with a log entry and an email. |
| **HTTP status code** | Three-digit number in every answer of a web server: 200 OK, 201 created, 400 bad request, 401 not logged in, 404 not found, 503 service unavailable. |
| **Ingress** | Kubernetes object that makes a service reachable from outside the cluster under a host name. Ours: `backend.mowato.local`. |
| **Integration test** | Test that runs several modules together, e.g. agent → real backend or agent → `alarm` → log → email. The counterpart of the unit test. See [Tests](Tests.md). |
| **Issue** | Task or bug report on GitHub. |
| **JavaScript** | Programming language that runs in the browser. We use it for the alarm sound and the charts: `src/frontend/static/`. |
| **Jinja2** | Python library for HTML templates: placeholders in an HTML file are filled with data when the page is called. Comes with Flask; the templates are in `src/frontend/templates/`. |
| **JSON** | Text format for data made of lists and dictionaries, e.g. `{"alarms": []}`. We use it for the mock data, the API and the address `/alarms.json`. |
| **K3s** | Lightweight Kubernetes variant. Backend, database and frontend run on it. |
| **Measurement** | A measured number, e.g. disk usage in % or number of processes. |
| **Mock / fake** | Stand-in for a real object in a test, so that the test always gives the same result. See [Tests](Tests.md). |
| **Mock data** | Made-up but realistic data to work with as long as the real data source does not exist yet. See [Frontend plan](Frontend-Plan.md). |
| **Monitoring** | Ongoing observation of systems to spot problems early. |
| **Polling** | Asking regularly whether there is something new. `alarm.js` asks `/alarms.json` every 10 seconds. |
| **PostgreSQL** | Free database that stores data in tables and is queried with SQL. |
| **psutil** | Python library we read system values with (CPU, RAM, disk, processes, users). |
| **Pull request (PR)** | Request to take over the changes of a branch into `main`. It is reviewed first. |
| **pytest** | Tool we write and run tests with. |
| **Review** | Another person reads the code in the PR and gives feedback. |
| **Route** | Connection between an address (e.g. `/`) and the Python function that creates the page for it. In Flask with `@app.route("/")`. |
| **Secret** (Kubernetes) | Kubernetes object for passwords and keys. Containers get them as environment variables, so they never appear in the repository. Ours: `mowato-secrets`. |
| **SMTP** | Protocol for sending emails. |
| **Soft limit** | Lower warning threshold. If it is exceeded, there is a warning and a log entry, but no email. |
| **SQL** | Language for creating, changing and querying data in a database, e.g. `SELECT * FROM clients`. |
| **SQL injection** | Attack in which input is run as an SQL command. Protection: always pass values through placeholders (`%s`), never build them into the SQL text. |
| **Swap** | Space on the disk that the operating system uses when the RAM is full. A lot of swap use makes the computer slow. |
| **systemd timer** | The Linux way to start a program regularly. Consists of a `.service` file (what) and a `.timer` file (when). |
| **Task scheduler** | Part of the operating system that starts programs at fixed times. Windows: Task Scheduler (`schtasks`), Linux: systemd timer or cron. Starts our agent every minute. |
| **Threshold** | General term for soft and hard limit. |
| **Unit test** | Test for a single function, separate from the rest of the program. |
| **Vagrant** | Tool that creates and sets up a VM from a text file (`Vagrantfile`). Planned as the environment K3s runs in. See [Sequence diagrams](Sequence-Diagrams.md#5-deployment-in-k3s-on-vagrant-planned). |
| **venv** | Virtual Python environment just for this project. See [Getting started](Getting-Started.md). |
| **VM** (virtual machine) | A complete computer with its own operating system that runs as a program on a real computer. Not to be confused with venv. |
| **WSGI server** | Program that runs a Python web app such as Flask in operation. Ours is waitress; `app.run()` is only for development. |
| **Writing atomically** | Writing a file so that there is never half a file: first into a temporary file, then rename it in one step (`os.replace`). Ours is in `src/client/transport/storage.py`. |
