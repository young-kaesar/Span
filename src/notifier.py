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

    replaces_id = QDBusArgument()
    replaces_id.add(0, QMetaType.Type.UInt.value)
    no_actions = QDBusArgument()
    no_actions.beginArray(QMetaType.Type.QString.value)
    no_actions.endArray()

    hints = {"desktop-entry": desktop_entry} if desktop_entry else {}

    message = QDBusMessage.createMethodCall(SERVICE, PATH, INTERFACE, "Notify")
    message.setArguments([app_name, replaces_id, icon, summary, body, no_actions, hints, timeout_ms])

    reply = bus.call(message, QDBus.CallMode.Block, 1000)
    return reply.type() == QDBusMessage.MessageType.ReplyMessage