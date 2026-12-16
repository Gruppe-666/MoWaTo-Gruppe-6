"""Starts all of MoWaTo on your own computer: python start_local.py

Four parts are started, each as its own program (process):

    PostgreSQL   in the Docker container mowato-local-db, port 55433
    Backend      python -m src.backend.app, port 5001
    Frontend     python -m src.frontend.app, port 5000 (asks the backend)
    Agent        python mowato.py run --interval 10 (measures this computer)

All output appears in this one terminal, prefixed with the name of the part,
e.g. "[backend] ...". Ctrl+C stops everything, including the container.
The measurements are kept in the Docker volume mowato-local-data.

Without Docker, only the frontend with mock data:

    python start_local.py --mock-only

This file lives in the main folder because, like mowato.py, it is a start
file. Meant for trying things out only, not for production (for that: K3s,
see docs/Deployment.md).
"""

import argparse
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

MAIN_DIR = Path(__file__).resolve().parent
# Data folder of the agent for the local run. Kept apart from the normal
# data folder so that config.json, logs and buffer of the real agent stay
# untouched. Listed in .gitignore.
AGENT_DIR = MAIN_DIR / ".local" / "agent"

CONTAINER = "mowato-local-db"
VOLUME = "mowato-local-data"
DATABASE_PORT = 55433  # 55432 is used by the test database (docs/Tests.md)
DATABASE_USER = "mowato"
DATABASE_NAME = "mowato"
# A fixed, obvious value on purpose: the database only listens on 127.0.0.1
# and only holds measurements of this computer. A real password never
# belongs in the code.
DATABASE_PASSWORD = "local-testing-only"

BACKEND_PORT = 5001
FRONTEND_PORT = 5000
DEFAULT_INTERVAL = 10


def create_key():
    """Returns a random key with 32 characters.

    The backend requires at least 16 characters. Because the key is created
    anew on every start, it never appears in the code or the repository.
    """
    return secrets.token_hex(16)


def database_url():
    """Returns the address of the local database in the format psycopg uses."""
    return (f"postgresql://{DATABASE_USER}:{DATABASE_PASSWORD}"
            f"@127.0.0.1:{DATABASE_PORT}/{DATABASE_NAME}")


def backend_environment(base, client_key, read_key):
    """Returns the environment variables for the backend.

    base is os.environ when running, a normal dict in the tests. We do not
    change base but work on a copy.
    """
    environment = dict(base)
    environment.update({
        "MOWATO_DATABASE_URL": database_url(),
        "MOWATO_CLIENT_KEY": client_key,
        "MOWATO_READ_KEY": read_key,
        # Backend and frontend both read MOWATO_HOST and MOWATO_PORT. That is
        # why we set them explicitly for each process; otherwise both would
        # take the same port from the terminal.
        "MOWATO_HOST": "127.0.0.1",
        "MOWATO_PORT": str(BACKEND_PORT),
        # Pass output on right away instead of collecting it (see forward).
        "PYTHONUNBUFFERED": "1",
    })
    return environment


def frontend_environment(base, read_key, mock_only):
    """Returns the environment variables for the frontend."""
    environment = dict(base)
    environment.update({
        "MOWATO_HOST": "127.0.0.1",
        "MOWATO_PORT": str(FRONTEND_PORT),
        "PYTHONUNBUFFERED": "1",
    })
    if mock_only:
        environment["MOWATO_DATA_SOURCE"] = "mock"
    else:
        environment.update({
            "MOWATO_DATA_SOURCE": "api",
            "MOWATO_BACKEND_URL": f"http://127.0.0.1:{BACKEND_PORT}",
            "MOWATO_READ_KEY": read_key,
        })
    return environment


def write_agent_config(folder, client_key):
    """Writes config.json for the local agent and returns its path.

    An existing file is not replaced but updated: your own entries such as
    "thresholds" stay. Only backend_url and client_key are set every time.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "config.json"

    settings = {}
    if file.exists():
        settings = json.loads(file.read_text(encoding="utf-8"))
    settings["backend_url"] = f"http://127.0.0.1:{BACKEND_PORT}"
    settings["client_key"] = client_key

    file.write_text(json.dumps(settings, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return file


def run_command(command):
    """Runs a short command and returns True if it succeeds."""
    # check=False: a failure is no exception here, we check the exit code
    # ourselves.
    result = subprocess.run(command, check=False, capture_output=True,
                            text=True)
    return result.returncode == 0


def docker_is_running():
    """Returns True if Docker is installed and answers."""
    try:
        return run_command(["docker", "info"])
    except FileNotFoundError:
        # The docker command does not exist at all.
        return False


def start_database():
    """Starts the PostgreSQL container in the background."""
    # A leftover from last time (e.g. after a crash) would block the name.
    # If there is none, the command fails, and that is fine.
    run_command(["docker", "rm", "-f", CONTAINER])
    subprocess.run([
        "docker", "run", "-d", "--rm",
        "--name", CONTAINER,
        "-e", f"POSTGRES_USER={DATABASE_USER}",
        "-e", f"POSTGRES_PASSWORD={DATABASE_PASSWORD}",
        "-e", f"POSTGRES_DB={DATABASE_NAME}",
        # The volume survives --rm: the measurements are still there on the
        # next start. Delete with: docker volume rm mowato-local-data
        "-v", f"{VOLUME}:/var/lib/postgresql/data",
        # Only on 127.0.0.1, so that nobody on the network reaches it.
        "-p", f"127.0.0.1:{DATABASE_PORT}:5432",
        "postgres:17",
    ], check=True, capture_output=True)


def wait_for_database(seconds=60):
    """Waits until PostgreSQL accepts connections. Returns True or False."""
    # -h 127.0.0.1 matters: on the very first start PostgreSQL sets itself up
    # with a temporary server that is only reachable internally. Only the
    # real server listens on TCP.
    command = ["docker", "exec", CONTAINER, "pg_isready", "-h", "127.0.0.1",
               "-U", DATABASE_USER, "-d", DATABASE_NAME]
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if run_command(command):
            return True
        time.sleep(1)
    return False


def stop_database():
    """Stops the container. Because of --rm it is deleted, the volume is not."""
    run_command(["docker", "stop", CONTAINER])


def wait_for_url(url, seconds=30):
    """Waits until the address answers with 200. Returns True or False."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass  # Server not ready yet, try again shortly.
        time.sleep(0.5)
    return False


def forward(name, process):
    """Prints every line of the process with its name in front."""
    for line in process.stdout:
        print(f"[{name}] {line.rstrip()}", flush=True)


def start_process(name, command, environment):
    """Starts one part as its own process and returns it."""
    process = subprocess.Popen(
        command,
        cwd=MAIN_DIR,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # errors into the same output
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    # One thread per process reads its output. That way a quiet process does
    # not block the output of the others. daemon=True: the thread does not
    # keep the program alive at the end.
    threading.Thread(target=forward, args=(name, process),
                     daemon=True).start()
    return process


def stop_all(processes):
    """Stops all processes that are still running, by force if needed."""
    for process in processes.values():
        if process.poll() is None:
            process.terminate()
    for name, process in processes.items():
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            print(f"{name} does not respond, killing it.", flush=True)
            process.kill()


def wait_until_one_ends(processes):
    """Waits until Ctrl+C comes or a process stops on its own."""
    while True:
        for name, process in processes.items():
            if process.poll() is not None:
                print(f"\n{name} has stopped (exit code {process.returncode}). "
                      "Stopping everything.", flush=True)
                return
        time.sleep(0.5)


def read_arguments(arguments=None):
    """Defines the command line options (help with -h)."""
    parser = argparse.ArgumentParser(
        prog="start_local.py",
        description="Starts database, backend, frontend and agent locally.")
    parser.add_argument(
        "--mock-only", action="store_true",
        help="start only the frontend with mock data (no Docker)")
    parser.add_argument(
        "--interval", type=int, default=DEFAULT_INTERVAL,
        help="seconds between two measurements of the agent "
             "(default: %(default)s)")
    arguments = parser.parse_args(arguments)
    if arguments.interval < 1:
        parser.error("--interval must be at least 1.")
    return arguments


def start_everything(arguments, processes):
    """Starts the parts one after another and adds them to processes.

    processes is a dict name -> process that main() passes in. That way
    main() knows every started process even if a later part fails to come
    up, and can stop them. Returns True if everything runs.
    """
    # sys.executable is the Python running this script, so also the one from
    # the activated venv.
    python = sys.executable

    if arguments.mock_only:
        processes["frontend"] = start_process(
            "frontend", [python, "-m", "src.frontend.app"],
            frontend_environment(os.environ, "", mock_only=True))
        return True

    print("Starting PostgreSQL in a Docker container ...", flush=True)
    start_database()
    if not wait_for_database():
        print(f"PostgreSQL does not answer. Check with: docker logs {CONTAINER}",
              flush=True)
        return False

    client_key = create_key()
    read_key = create_key()

    processes["backend"] = start_process(
        "backend", [python, "-m", "src.backend.app"],
        backend_environment(os.environ, client_key, read_key))
    # Frontend and agent start only once the backend answers. Otherwise the
    # agent would only buffer its first measurement.
    if not wait_for_url(f"http://127.0.0.1:{BACKEND_PORT}/status"):
        print("The backend does not answer, see the messages above.",
              flush=True)
        return False

    processes["frontend"] = start_process(
        "frontend", [python, "-m", "src.frontend.app"],
        frontend_environment(os.environ, read_key, mock_only=False))

    write_agent_config(AGENT_DIR, client_key)
    processes["agent"] = start_process(
        "agent", [python, "mowato.py", "--data-dir", str(AGENT_DIR),
                  "run", "--interval", str(arguments.interval)],
        dict(os.environ, PYTHONUNBUFFERED="1"))
    return True


def main(arguments=None):
    """Starts everything, waits for Ctrl+C and cleans up afterwards."""
    arguments = read_arguments(arguments)

    if not arguments.mock_only and not docker_is_running():
        print("Docker is not installed or not running. Start Docker, or start "
              "only the frontend with mock data:\n"
              "    python start_local.py --mock-only")
        return 1

    processes = {}
    try:
        if not start_everything(arguments, processes):
            return 1
        if wait_for_url(f"http://127.0.0.1:{FRONTEND_PORT}/"):
            print(f"\nMoWaTo is running: http://127.0.0.1:{FRONTEND_PORT}  "
                  "(stop with Ctrl+C)\n", flush=True)
        wait_until_one_ends(processes)
        return 0
    except KeyboardInterrupt:
        print("\nCtrl+C: stopping everything ...", flush=True)
        return 0
    finally:
        # finally always runs, also after Ctrl+C or an error. That way no
        # process and no container is left behind.
        stop_all(processes)
        if not arguments.mock_only:
            stop_database()
        print("Stopped.", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
