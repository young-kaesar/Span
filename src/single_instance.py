import time

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtNetwork import QLocalServer, QLocalSocket


class SingleInstanceMessenger(QObject):
    show_requested = pyqtSignal()

    def __init__(self, name: str, parent: QObject | None = None):
        super().__init__(parent)
        self.name = name
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self.on_new_connection)


    def listen(self) -> bool:
        QLocalServer.removeServer(self.name)
        return self.server.listen(self.name)


    def on_new_connection(self) -> None:
        socket = self.server.nextPendingConnection()
        socket.disconnected.connect(socket.deleteLater)
        socket.readyRead.connect(lambda s=socket: self.read_message(s))


    def read_message(self, socket: QLocalSocket) -> None:
        if b"show" in bytes(socket.readAll()):
            self.show_requested.emit()


    @staticmethod
    def ask_running_instance_to_show(name: str, attempts: int = 3, timeout_ms: int = 300) -> bool:
        for _ in range(attempts):
            socket = QLocalSocket()
            socket.connectToServer(name)
            if socket.waitForConnected(timeout_ms):
                socket.write(b"show\n")
                delivered = socket.waitForBytesWritten(timeout_ms)
                socket.disconnectFromServer()
                return delivered
            time.sleep(0.1)
        return False