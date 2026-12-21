from PyQt6.QtWidgets import QPushButton, QStyle, QStyleOptionButton, QStylePainter

#* Added between the time and its label, on top of the font's own line spacing
LINE_GAP = 2


class PresetButton(QPushButton):
    """A button with a time and a label under it, its text being "time\\nlabel".
    Stylesheets can't set line spacing, so each line is drawn on its own. The style still does
    the drawing, which keeps the hover and pressed colors"""

    def paintEvent(self, event) -> None:
        painter = QStylePainter(self)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        time, _, label = option.text.partition("\n")
        painter.drawControl(QStyle.ControlElement.CE_PushButtonBevel, option)

        #* Each line is centered in the button, then moved half the distance up or down
        line_distance = self.fontMetrics().lineSpacing() + LINE_GAP
        up = line_distance // 2
        for text, offset in ((time, -up), (label, line_distance - up)):
            option.text = text
            option.rect = self.rect().translated(0, offset)
            painter.drawControl(QStyle.ControlElement.CE_PushButtonLabel, option)
