import uuid
from pathlib import Path

import pytest

from src.single_instance import SingleInstanceMessenger


@pytest.fixture
def socket_name():
    return f"span-test-{uuid.uuid4().hex}"


@pytest.fixture
def messenger(socket_name):
    running_instance = SingleInstanceMessenger(socket_name)
    assert running_instance.listen()
    yield running_instance
    running_instance.server.close()


def test_a_second_launch_asks_the_running_instance_to_show(qtbot, messenger, socket_name):
    with qtbot.waitSignal(messenger.show_requested, timeout=2000):
        assert SingleInstanceMessenger.ask_running_instance_to_show(socket_name)


def test_with_nobody_listening_the_launch_reports_failure():
    nobody = f"span-test-{uuid.uuid4().hex}"
    assert not SingleInstanceMessenger.ask_running_instance_to_show(nobody, attempts=1, timeout_ms=50)


def test_a_socket_file_left_by_a_crash_does_not_block_listening(socket_name):
    crashed = SingleInstanceMessenger(socket_name)
    assert crashed.listen()
    path = crashed.server.fullServerName()
    crashed.server.close()
    Path(path).touch()

    restarted = SingleInstanceMessenger(socket_name)
    assert restarted.listen()
    restarted.server.close()


def test_a_window_hidden_in_the_tray_comes_back_when_asked(with_tray, qtbot, base, messenger, socket_name):
    messenger.show_requested.connect(base.reveal)
    base.preferences_page.close_to_tray_switch.setChecked(True)
    base.show()
    base.close()
    assert base.isHidden()

    with qtbot.waitSignal(messenger.show_requested, timeout=2000):
        SingleInstanceMessenger.ask_running_instance_to_show(socket_name)
    assert base.isVisible()


def test_a_minimized_window_is_restored_when_asked(qtbot, base, messenger, socket_name):
    messenger.show_requested.connect(base.reveal)
    base.show()
    base.showMinimized()
    assert base.isMinimized()

    with qtbot.waitSignal(messenger.show_requested, timeout=2000):
        SingleInstanceMessenger.ask_running_instance_to_show(socket_name)
    assert not base.isMinimized()