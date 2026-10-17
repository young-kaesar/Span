from PyQt6.QtCore import QMetaType

try:
    from PyQt6.QtDBus import QDBus, QDBusArgument, QDBusConnection, QDBusMessage
except ImportError:
    QDbus = None


SERVICE = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"
INTERFACE = "org.freedesktop.Notifications"


def send_notification(
    summary: str,
    body: str,
    app_name: str = "Span",
    icon: str = "",
    timeout_ms: int = 5000,
    desktop_entry: str | None = None,
) -> bool:
    if QDBus is None:
        return False
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        return False

    