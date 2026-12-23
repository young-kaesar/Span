import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from single_instance import SingleInstanceMessenger


@pytest.fixture
def socket_name():
    return f"span-test-{uuid.uuid4().hex}"


@pytest.fixture
def messenger(socket_name):
    running_instance = SingleInstanceMessenger(socket_name)
    assert running_instance.listen()
    yield running_instance
    running_instance.server.close()


#* From another thread, as it's another process in real life. On Windows the message is only
#* delivered once the running instance reads it, which it can't do while its own thread is waiting
@pytest.fixture
def launch_again(qtbot, messenger, socket_name):
    def launch() -> bool:
        with ThreadPoolExecutor() as other, qtbot.waitSignal(messenger.show_requested, timeout=2000):
            answered = other.submit(SingleInstanceMessenger.ask_running_instance_to_show, socket_name)
        return answered.result()
    return launch


def test_a_second_launch_asks_the_running_instance_to_show(launch_again):
    assert launch_again()


def test_with_nobody_listening_the_launch_reports_failure():
    nobody = f"span-test-{uuid.uuid4().hex}"
    assert not SingleInstanceMessenger.ask_running_instance_to_show(nobody, attempts=1, timeout_ms=50)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no socket file to leave behind")
def test_a_socket_file_left_by_a_crash_does_not_block_listening(socket_name):
    crashed = SingleInstanceMessenger(socket_name)
    assert crashed.listen()
    path = crashed.server.fullServerName()
    crashed.server.close()
    Path(path).touch()

    restarted = SingleInstanceMessenger(socket_name)
    assert restarted.listen()
    restarted.server.close()


def test_a_window_hidden_in_the_tray_comes_back_when_asked(with_tray, base, messenger, launch_again):
    messenger.show_requested.connect(base.reveal)
    base.preferences_dialog.close_to_tray_switch.setChecked(True)
    base.show()
    base.close()
    assert base.isHidden()

    launch_again()
    assert base.isVisible()


def test_a_minimized_window_is_restored_when_asked(base, messenger, launch_again):
    messenger.show_requested.connect(base.reveal)
    base.show()
    base.showMinimized()
    assert base.isMinimized()

    launch_again()
    assert not base.isMinimized()
