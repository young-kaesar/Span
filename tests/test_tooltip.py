from PyQt6.QtCore import QEvent, QPoint
from PyQt6.QtGui import QHelpEvent
from PyQt6.QtWidgets import QApplication, QLabel, QToolTip

from tooltip import ToolTip


def test_hovered_info_icon_shows_the_app_tooltip_and_leaving_hides_it(qtbot, base):
    dialog = base.preferences_dialog
    dialog.show()
    icon = dialog.findChildren(QLabel, "tooltip-icon")[0]
    QApplication.sendEvent(icon, QHelpEvent(QEvent.Type.ToolTip, QPoint(5, 5), icon.mapToGlobal(QPoint(5, 5))))

    tip = next(w for w in QApplication.topLevelWidgets() if isinstance(w, ToolTip) and w.isVisible())
    assert tip.body.text() == icon.toolTip()
    #* Same font as the rest of the app, and Qt's own tooltip never shows
    assert tip.body.font().family() == "Inter Variable"
    assert not QToolTip.isVisible()

    QApplication.sendEvent(icon, QEvent(QEvent.Type.Leave))
    assert not tip.isVisible()
