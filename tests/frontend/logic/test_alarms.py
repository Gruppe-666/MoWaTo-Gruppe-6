"""Tests for logic/alarms.py: which problems play a sound."""

from src.common.levels import HARD
from src.frontend.logic.alarms import alarm_messages, build_test_alarm
from src.frontend.logic.overview import current_problems
from src.frontend.logic.status import OFFLINE
from tests.frontend.helpers import NOW, client, measurement


def test_sound_for_hard_and_offline():
    clients = [
        client("a-old", measurement("2026-12-10T03:00:00")),
        client("c-hard", measurement(disk_percent=95.5)),
    ]

    messages = alarm_messages(current_problems(clients, NOW))

    assert [message["level"] for message in messages] == [HARD, OFFLINE]


def test_no_sound_for_soft():
    clients = [client("b-soft", measurement(ram_percent=88.0))]

    assert alarm_messages(current_problems(clients, NOW)) == []


def test_alarm_message_contains_only_what_the_browser_needs():
    clients = [client("srv-1", measurement(disk_percent=95.5))]

    messages = alarm_messages(current_problems(clients, NOW))

    assert messages == [{
        "key": "srv-1|disk_percent|hard",
        "hostname": "srv-1",
        "level": HARD,
        "text": "Disk 95.5 % (hard limit 90 %)",
    }]


def test_build_test_alarm():
    assert build_test_alarm(3) == {
        "key": "demo-pc|test-alarm|3",
        "hostname": "demo-pc",
        "level": HARD,
        "text": "Test alarm no. 3 (demo only)",
    }
