"""Module agent: command line of the MoWaTo agent. Controls all other modules.

Call it from the root folder of the repository:

    python mowato.py measure               # measure once and show the values
    python mowato.py measure --json        # as it is sent to the backend
    python mowato.py run                   # measure, check, send
    python mowato.py run --interval 60     # every minute, until Ctrl+C
    python mowato.py config                # create and show config.json
    python mowato.py autostart setup       # every minute in the background
    python mowato.py autostart remove

A run has five steps:

    measurement.measure_all()            collect all measurements
    message.build_message()              convert to the API format
    storage.write_json_atomically()      save as last_measurement.json
    checks.check_thresholds()            check soft/hard limits (log, mail)
    delivery.deliver_measurement()       send to the backend or buffer
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from src.client import output
from src.client.alerting import checks
from src.client.collect import measurement
from src.client.system import autostart, config, paths
from src.client.transport import delivery, message, storage

logger = logging.getLogger(__name__)


def build_paths(data_dir):
    """Returns all files and folders the agent uses in the data folder."""
    data_dir = Path(data_dir)
    return {
        "config": data_dir / "config.json",
        "last_measurement": data_dir / "last_measurement.json",
        "buffer": data_dir / "buffer",
        "log_dir": data_dir / "logs",
        "agent_log": data_dir / "logs" / "agent.log",
        "alarm_log": data_dir / "logs" / "alarm.log",
    }


def setup_logging(log_file):
    """Sends log messages to the log file and to the terminal."""
    log_file = Path(log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

    handlers = [logging.FileHandler(log_file, encoding="utf-8")]
    # Under pythonw.exe (Windows task) there is no terminal: stderr is None.
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in handlers:
        handler.setFormatter(formatter)
        root.addHandler(handler)
    return handlers


def stop_logging(handlers):
    """Removes the handlers again and closes the log file."""
    root = logging.getLogger()
    for handler in handlers:
        root.removeHandler(handler)
        handler.close()


def single_run(settings, agent_paths,
               measure=measurement.measure_all, sender=delivery.send_measurement):
    """Measures once, checks the thresholds and sends. Returns the delivery result."""
    # alarm.py writes to alarm.log but does not create the folder itself.
    agent_paths["log_dir"].mkdir(parents=True, exist_ok=True)
    measurements = measure(process_limit=settings["process_limit"])
    client_id = config.determine_client_id(settings)
    new_message = message.build_message(measurements, client_id)

    storage.write_json_atomically(new_message, agent_paths["last_measurement"])
    checks.check_thresholds(
        new_message,
        settings["thresholds"],
        agent_paths["alarm_log"],
        mail_settings=settings["mail"],
    )
    return delivery.deliver_measurement(
        new_message,
        settings["backend_url"],
        settings["client_key"],
        agent_paths["buffer"],
        sender,
    )


def execute_runs(settings, agent_paths, interval=None, runs=None,
                 measure=measurement.measure_all, sender=delivery.send_measurement):
    """Executes one run or (with interval) several runs. Returns the exit code.

    Exit code 0: measurement sent. 1: buffered or rejected. 2: error.
    Without interval this is exactly one run, the way the task scheduler
    starts it every minute. There the exit code shows whether the run worked.
    """
    exit_code = 0
    number = 0
    while True:
        number += 1
        try:
            result = single_run(settings, agent_paths, measure, sender)
            exit_code = 0 if result == delivery.SENT else 1
        except Exception:
            # As an exception we catch every error here: in the background
            # nobody sees the terminal. Only this way does the error end up
            # in agent.log with a complete traceback.
            logger.exception("Run %s failed.", number)
            exit_code = 2

        if interval is None:
            return exit_code
        if runs is not None and number >= runs:
            return exit_code
        time.sleep(interval)


def parse_arguments(arguments=None):
    """Defines the command line parameters (help with -h)."""
    parser = argparse.ArgumentParser(
        prog="mowato.py",
        description="MoWaTo agent: measures the computer and reports to the backend.")
    parser.add_argument(
        "--data-dir", type=Path, default=paths.default_data_dir(),
        help="folder for config.json, logs and buffer "
             "(default: %(default)s)")
    commands = parser.add_subparsers(dest="command", required=True)

    measure = commands.add_parser("measure", help="measure once and show the values")
    measure.add_argument("--json", action="store_true",
                         help="print as JSON, the way it is sent to the backend")

    run = commands.add_parser("run", help="measure, check and send to the backend")
    run.add_argument("--backend-url", help="overrides backend_url from config.json")
    run.add_argument("--interval", type=int,
                     help="repeat every N seconds, until Ctrl+C")
    run.add_argument("--runs", type=int,
                     help="stop after N runs (only with --interval)")

    commands.add_parser("config", help="create and show config.json")

    start = commands.add_parser("autostart", help="run every minute in the background")
    start.add_argument("action", choices=["setup", "remove"])

    parameters = parser.parse_args(arguments)
    if parameters.command == "run":
        if parameters.interval is not None and parameters.interval < 1:
            parser.error("--interval must be at least 1.")
        if parameters.runs is not None:
            if parameters.runs < 1:
                parser.error("--runs must be at least 1.")
            if parameters.interval is None:
                parser.error("--runs only works together with --interval.")
    return parameters


def main(arguments=None):
    """Starts the chosen command and returns the exit code."""
    parameters = parse_arguments(arguments)
    agent_paths = build_paths(parameters.data_dir)

    if parameters.command == "autostart":
        if parameters.action == "setup":
            print(autostart.setup_autostart())
        else:
            print(autostart.remove_autostart())
        return 0

    if parameters.command == "config":
        if config.write_example_config(agent_paths["config"]):
            print(f"Created: {agent_paths['config']}")
        else:
            print(f"Exists: {agent_paths['config']}")
        print(agent_paths["config"].read_text(encoding="utf-8"))
        return 0

    if parameters.command == "measure":
        settings = config.load_config(agent_paths["config"])
        measurements = measurement.measure_all(process_limit=settings["process_limit"])
        if parameters.json:
            client_id = config.determine_client_id(settings)
            new_message = message.build_message(measurements, client_id)
            print(json.dumps(new_message, ensure_ascii=False, indent=2))
        else:
            print(output.format_readable(measurements))
        return 0

    # parameters.command == "run"
    # Logging first, so that an error in config.json ends up in agent.log too.
    handlers = setup_logging(agent_paths["agent_log"])
    try:
        try:
            settings = config.load_config(agent_paths["config"])
        except (ValueError, TypeError) as error:
            logger.error("Error in the configuration: %s", error)
            return 2
        if parameters.backend_url:
            settings["backend_url"] = parameters.backend_url
        return execute_runs(
            settings, agent_paths, parameters.interval, parameters.runs)
    except KeyboardInterrupt:
        logger.info("Agent stopped with Ctrl+C.")
        return 0
    finally:
        stop_logging(handlers)


if __name__ == "__main__":
    raise SystemExit(main())
