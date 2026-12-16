"""Module alarms: which problems play an alarm sound in the browser.

Decided here in Python instead of in static/alarm.js, so that pytest can
check it. The JavaScript only compares: is a key new?
"""

from src.common.levels import HARD
from src.frontend.logic.status import OFFLINE

# For which levels the browser plays an alarm sound. Deliberately not soft:
# warnings are frequent, a sound for each would soon only be annoying.
# This matches alarm.py, where only hard sends an email too.
SOUND_FOR = [HARD, OFFLINE]

# How often the browser asks for new alarms. The measuring task of the client
# runs every minute, asking more often than every few seconds is pointless.
POLL_SECONDS = 10


# --- Alarm sound in the browser ---

def alarm_messages(problems):
    """Picks the current problems that trigger a sound."""
    # Decided here in Python instead of in alarm.js, so that pytest can check
    # it. The JavaScript only compares: is a key new?
    messages = []
    for problem in problems:
        if problem["level"] in SOUND_FOR:
            messages.append({
                "key": problem["key"],
                "hostname": problem["hostname"],
                "level": problem["level"],
                "text": problem["text"],
            })
    return messages


def build_test_alarm(number):
    """Builds a made-up alarm to demonstrate the alarm sound."""
    # The number is part of the key. That way every test alarm is new and it
    # beeps at every click, not only the first.
    return {
        "key": f"demo-pc|test-alarm|{number}",
        "hostname": "demo-pc",
        "level": HARD,
        "text": f"Test alarm no. {number} (demo only)",
    }
