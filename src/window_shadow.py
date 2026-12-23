"""A soft shadow around a window, stronger while it's the active one.
Frameless windows get none from the desktop, so it's painted in a transparent margin inside the window"""
import ctypes
import os

from glide import Glide
from style import WINDOW_RADIUS

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QMargins, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QPainter, QRegion
from PyQt6.QtWidgets import QWidget


#* How far the shadow reaches, and how much lower than the window it sits
SHADOW_REACH = 26
SHADOW_OFFSET = 4
#* Transparent room on each side of the window's body for the shadow to fade out in
SHADOW_ROOM = SHADOW_REACH + SHADOW_OFFSET
#* Opacity right under the window's bottom edge, from where it fades out
ACTIVE_OPACITY = 0.32
INACTIVE_OPACITY = 0.16
FADE_MS = 160
#* On a resizable window, this much of the shadow still gets the pointer, to resize it by. Clicks
#* further out go to whatever is behind
GRAB_ROOM = 8

#* Tells the desktop which part of the window is only shadow. Without it, a window snapped to a screen
#* edge would stop short of it. Qt has it for its own plugins, not in PyQt, hence the C++ name
SET_MARGINS = "_ZN15QtWaylandClient23QWaylandNativeInterface16setWindowMarginsEP7QWindowRK8QMargins"


#* None where there's no way to tell the desktop: the window then goes without a shadow
def find_set_margins():
    if not QGuiApplication.platformName().startswith("wayland"):
        return None
    try:
        #* NOLOAD: only the copy this app already runs on, never another Qt installed on the system
        library = ctypes.CDLL("libQt6WaylandClient.so.6", mode=os.RTLD_NOLOAD | os.RTLD_NOW)
        set_margins = getattr(library, SET_MARGINS)
    except (OSError, AttributeError):
        return None
    set_margins.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    set_margins.restype = None
    return set_margins


class WindowShadow:
    """The window leaves margins() free around its content, calls paint() before painting its own
    background on body(), and passes its show, resize and change events to follow()"""

    def __init__(self, window: QWidget, grab_room: int = 0, enabled: bool = True):
        self.window = window
        self.grab_room = grab_room
        self.set_margins = find_set_margins() if enabled else None
        self.room = SHADOW_ROOM if self.set_margins else 0
        #* 0 while another window is active, 1 while this one is
        self.focus = Glide(window, FADE_MS)


    def follow(self, event: QEvent) -> None:
        if not self.room:
            return
        kind = event.type()
        if kind == QEvent.Type.Show:
            self.attach()
        elif kind in (QEvent.Type.Resize, QEvent.Type.WindowStateChange):
            self.refresh_clickable_area()
        elif kind == QEvent.Type.ActivationChange:
            self.focus.to(1.0 if self.window.isActiveWindow() else 0.0)


    def margins(self) -> QMargins:
        return QMargins(self.room, self.room, self.room, self.room)


    #* The window as the user sees it, without the room around it
    def body(self) -> QRect:
        return self.window.rect().marginsRemoved(self.margins())


    #* Needs the native window, and has to come before it's on screen. Safe to repeat
    def attach(self) -> None:
        sides = (ctypes.c_int * 4)(*(self.room,) * 4) #* What a QMargins is made of
        self.set_margins(sip.unwrapinstance(self.window.windowHandle()), sides)
        self.refresh_clickable_area()


    #* On the native window: the widget's own setMask would cut the shadow off too
    def refresh_clickable_area(self) -> None:
        handle = self.window.windowHandle()
        if handle:
            grab = 0 if self.window.isMaximized() else self.grab_room
            handle.setMask(QRegion(self.body().adjusted(-grab, -grab, grab, grab)))


    def paint(self, dirty: QRect) -> None:
        body = self.body()
        #* Maximized, the room is off screen. Most repaints are only about the content
        if not self.room or self.window.isMaximized() or body.contains(dirty):
            return

        painter = QPainter(self.window)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        #* Only around the body and under its rounded corners, the rest is covered by it anyway
        inside = QRegion(body.adjusted(WINDOW_RADIUS, 0, -WINDOW_RADIUS, 0)) \
            + QRegion(body.adjusted(0, WINDOW_RADIUS, 0, -WINDOW_RADIUS))
        painter.setClipRegion(QRegion(dirty) - inside)
        #* From the outside in, each step replacing the previous one instead of adding up
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        opacity = INACTIVE_OPACITY + (ACTIVE_OPACITY - INACTIVE_OPACITY) * self.focus.value
        for distance in range(SHADOW_REACH, -SHADOW_OFFSET - 1, -1):
            fade = 1 - (distance + SHADOW_OFFSET) / SHADOW_ROOM
            painter.setBrush(QColor.fromRgbF(0, 0, 0, opacity * fade * fade))
            radius = WINDOW_RADIUS + distance
            painter.drawRoundedRect(QRectF(body.translated(0, SHADOW_OFFSET)).adjusted(
                -distance, -distance, distance, distance), radius, radius)
