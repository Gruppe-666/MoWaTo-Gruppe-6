"""Module storage: writes JSON files safely and manages the buffer.

The buffer is a folder with one JSON file per measurement that the backend
has not received yet (e.g. because it was not reachable). On the next run,
delivery.py sends them afterwards.
"""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

# Buffer at most this many measurements: one per minute, for one week.
# After that the oldest ones are deleted so the disk does not fill up.
BUFFER_MAX_COUNT = 7 * 24 * 60


def write_json_atomically(data, file):
    """Writes data as JSON in a way that never leaves a half-written file.

    First we write to a temporary file, then os.replace() renames it in one
    step. If the program crashes while writing, the old file stays unchanged.
    """
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    file_handle, temporary = tempfile.mkstemp(dir=file.parent, suffix=".tmp")
    try:
        with os.fdopen(file_handle, "w", encoding="utf-8") as output:
            json.dump(data, output, ensure_ascii=False, indent=2)
        os.replace(temporary, file)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def buffer_measurement(message, buffer_dir):
    """Stores a measurement as its own file in the buffer and returns the path."""
    buffer_dir = Path(buffer_dir)
    buffer_dir.mkdir(parents=True, exist_ok=True)

    # The file name starts with date and time down to the microsecond (%f).
    # So sorting alphabetically gives the order in time, even for several
    # measurements within the same second. mkstemp also appends random
    # characters, so two measurements never get the same file.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    file_handle, name = tempfile.mkstemp(
        dir=buffer_dir, prefix=f"measurement-{stamp}-", suffix=".json")
    os.close(file_handle)
    write_json_atomically(message, name)

    limit_buffer(buffer_dir)
    return Path(name)


def buffered_files(buffer_dir):
    """Returns all buffered measurements, oldest first."""
    buffer_dir = Path(buffer_dir)
    if not buffer_dir.exists():
        return []
    return sorted(buffer_dir.glob("measurement-*.json"))


def limit_buffer(buffer_dir, max_count=BUFFER_MAX_COUNT):
    """Deletes the oldest measurements when the buffer is too full."""
    files = buffered_files(buffer_dir)
    too_many = len(files) - max_count
    for file in files[:max(0, too_many)]:
        file.unlink(missing_ok=True)
