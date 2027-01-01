#!/usr/bin/env python3
"""A local, opt-in control panel for the Yoru Dolphin installer."""

import json
import sys

try:
    from PySide6.QtCore import QProcess, QRectF, QSettings, Qt
    from PySide6.QtGui import QColor, QIcon, QPainter, QPalette
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QColorDialog,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QMessageBox,
        QPushButton,
        QSlider,
        QSpinBox,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )
except ImportError as error:
    raise SystemExit("Yoru Settings needs PySide6. See the installation guide.") from error

from install import FEATURES, RC, RECORD, SOURCE
from theme import DEFAULTS, LIMITS, appearance, surfaces

TOOLS = {
    "preview": ("Quick Look", "Space to preview, arrows to browse"),
    "menu": ("Yoru Tools", "File actions and image export"),
    "git": ("Git badges", "Requires libgit2 development files"),
    "projects": ("Project badges", "Mark project folders in Yoru Line"),
    "sizes": ("Folder sizes", "Open the chart in Filelight"),
}
SIZES = {"IconSize": "Folder icons", "PreviewSize": "File thumbnails"}


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(610, 178)
        self.options = DEFAULTS.copy()
        self.setAccessibleName("Preview of the current colors and panel layout")

    def paintEvent(self, event):
        style = self.options
        window, panel = surfaces(style)
        accent = QColor(style["accent"])
        gap, radius = style["gap"], style["radius"]
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        def box(x, y, width, height, color, r):
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x, y, width, height), r, r)

        def text(x, y, value, color="#ece9fc"):
            p.setPen(QColor(color))
            p.drawText(x, y, value)
            p.setPen(Qt.NoPen)

        box(0, 0, w, h, window, 14)
        left, right = w // 4, w // 5
        start = left + 2 * gap
        width = w - left - right - 4 * gap
        top, height = 39, h - 39 - gap
        text(gap + 14, 25, "‹      ›       ↑", accent)
        text(start + 5, 25, "Home    ›    Projects", accent)
        box(gap, top, left, height, panel, radius)
        box(start, top, width, height, style["background"], radius)
        box(w - right - gap, top, right, height, panel, radius)
        tint = QColor(accent)
        tint.setAlpha(50)
        box(gap + 9, top + 43, left - 18, 28, tint, 8)
        box(gap + 8, top + 49, 3, 16, accent, 1.5)
        for i, label in enumerate(("Home", "Projects", "Pictures")):
            text(gap + 20, top + 30 + i * 32, label)
        for i, color in enumerate((accent, "#87ccbe", "#8caeee")):
            x, y = start + width * (2 * i + 1) / 6, top + height / 2 - 8
            box(x - 23, y - 18, 21, 16, QColor(color).darker(130), 4)
            box(x - 23, y - 12, 46, 31, color, 5)
            box(x - 20, y + 29, 40, 3, "#85819b", 1.5)
        x = w - gap - right // 2
        box(x - 21, top + 21, 42, 42, accent, 10)
        for i, length in enumerate((62, 45, 54)):
            box(x - length / 2, top + 78 + i * 11, length, 3, "#85819b", 1.5)
        p.end()


class Settings(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Yoru Settings")
        palette = self.palette()
        palette.setColor(QPalette.Button, QColor("#393452"))
        palette.setColor(QPalette.ButtonText, QColor("#ece8fb"))
        palette.setColor(QPalette.Text, QColor("#ece8fb"))
        palette.setColor(QPalette.Highlight, QColor("#75639e"))
        palette.setColor(QPalette.Base, QColor("#29263e"))
        self.setPalette(palette)
        self.setWindowIcon(QIcon.fromTheme("org.kde.dolphin"))
        self.setObjectName("yoru")
        self.resize(740, 585)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(13)
        title = QHBoxLayout()
        heading = QLabel("Yoru Dolphin")
        heading.setObjectName("title")
        title.addWidget(heading)
        title.addStretch()
        title.addWidget(QLabel("Live preview"))
        layout.addLayout(title)
        self.preview = Preview()
        layout.addWidget(self.preview, 1)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        style, tools = QGridLayout(), QGridLayout()
        for name, grid in (("Appearance", style), ("Optional tools", tools)):
            page = QWidget()
            page.setLayout(grid)
            grid.setContentsMargins(18, 14, 18, 14)
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(10)
            self.tabs.addTab(page, name)
        self.colors = {}
        for col, (key, title) in enumerate((("accent", "Accent"), ("background", "File area"))):
            button = QPushButton()
            button.setAccessibleName(title)
            button.clicked.connect(lambda checked=False, name=key: self.choose(name))
            self.colors[key] = button
            style.addWidget(QLabel(title), 0, col * 2)
            style.addWidget(button, 0, col * 2 + 1)
        self.inputs = {}
        for row, (key, title) in enumerate(
            (("radius", "Corners"), ("gap", "Panel gap"), ("duration", "Transition")), 1
        ):
            slider = QSlider(Qt.Horizontal)
            slider.setRange(*LIMITS[key])
            slider.setAccessibleName(title)
            style.addWidget(QLabel(title), row, 0)
            style.addWidget(slider, row, 1, 1, 2)
            number = self.spin(key, title, LIMITS[key], " ms" if key == "duration" else " px")
            slider.valueChanged.connect(number.setValue)
            number.valueChanged.connect(slider.setValue)
            number.valueChanged.connect(lambda value, name=key: self.change(name, value))
            style.addWidget(number, row, 3)
        for col, (key, title) in enumerate(SIZES.items()):
            style.addWidget(QLabel(title), 4, col * 2)
            style.addWidget(self.spin(key, title, (16, 512), " px"), 4, col * 2 + 1)
        self.tools = {}
        for i, (key, (name, tip)) in enumerate(TOOLS.items()):
            box = QCheckBox(name)
            box.setToolTip(tip)
            tools.addWidget(box, i, 0)
            tools.addWidget(QLabel(tip), i, 1)
            self.tools[key] = box
        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        self.reset = QPushButton("Restore defaults")
        self.reset.clicked.connect(self.restore_defaults)
        bottom.addWidget(self.reset)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setAlignment(Qt.AlignCenter)
        bottom.addWidget(self.status, 1)
        self.apply = QPushButton("Apply changes")
        self.apply.setObjectName("apply")
        self.apply.setToolTip("Build and install for this user. Reopen Dolphin to see the result.")
        self.apply.clicked.connect(self.save)
        bottom.addWidget(self.apply)
        self.setStyleSheet("""
            QWidget#yoru {background: #161522;}
            QLabel, QCheckBox {color: #dcd8ed;}
            QLabel#title {font-size: 23px; font-weight: 600; color: #eee9ff;}
            QTabWidget::pane {background:#201e30; border:1px solid #383450; border-radius:12px;}
            QTabBar::tab {padding:8px 18px; color:#bcb4d5; background:transparent;}
            QTabBar::tab:selected {color:#d7c4ff; border-bottom:2px solid #b49beb;}
            QPushButton, QSpinBox {padding:6px 12px; background:#302c46; border:1px solid #49435f;
                                  border-radius:8px; color:#f0edff;}
            QPushButton:hover, QSpinBox:focus, QPushButton:focus {border-color:#b49beb;}
            QPushButton#apply {background:#bda3f5; color:#211833; font-weight:600;}
            QPushButton:disabled {color:#887fa2;}
            QCheckBox::indicator {width: 16px; height: 16px; border:1px solid #9787c6; border-radius:5px; background:#29263e;}
            QCheckBox::indicator:checked {background:#bda3f5; border:3px solid #655388; width:12px; height:12px;}
            QSlider::groove:horizontal {height:5px; background:#484361; border-radius:2px;}
            QSlider::sub-page:horizontal {background:#ac92e1; border-radius:2px;}
            QSlider::handle:horizontal {background:#deceff; width:15px; margin:-5px 0; border-radius:7px;}
        """)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        rc = QSettings(str(RC), QSettings.IniFormat)
        self.force_sizes = False
        self.saved_sizes = {key: rc.value("IconsMode/" + key, 128, type=int) for key in SIZES}
        self.load(json.loads(RECORD.read_text()) if RECORD.exists() else {}, self.saved_sizes)

    def spin(self, key, title, limits, suffix):
        number = QSpinBox()
        number.setButtonSymbols(QSpinBox.NoButtons)
        number.setAccessibleName(title)
        number.setRange(*limits)
        number.setSuffix(suffix)
        self.inputs[key] = number
        return number

    def load(self, record, sizes):
        values = {**DEFAULTS, **record.get("appearance", {}), **sizes}
        self.preview.options = {key: values[key] for key in DEFAULTS}
        for key in self.colors:
            self.change(key, values[key])
        for key, field in self.inputs.items():
            field.setValue(values[key])
        for key, box in self.tools.items():
            box.setChecked(key in record.get("features", []))

    def restore_defaults(self):
        self.force_sizes = True
        self.load({}, {key: 128 for key in SIZES})
        self.status.setText("Apply to reset sizes and turn off optional tools.")

    def choose(self, key):
        color = QColorDialog.getColor(QColor(self.preview.options[key]), self, "Choose color")
        if color.isValid():
            self.change(key, color.name())

    def change(self, key, value):
        self.preview.options[key] = value
        if key in self.colors:
            button = self.colors[key]
            button.setText(value.upper())
            ink = "#100f19" if QColor(value).lightness() > 145 else "white"
            button.setStyleSheet(f"background:{value};color:{ink};")
        self.preview.update()
        try:
            appearance(json.dumps(self.preview.options))
            self.status.setText("Reopen Dolphin after applying.")
            self.apply.setEnabled(True)
        except ValueError as error:
            self.status.setText(str(error))
            self.apply.setEnabled(False)

    def arguments(self):
        selection = ",".join(key for key in FEATURES if self.tools[key].isChecked())
        args = [
            str(SOURCE / "install.py"),
            "--features",
            selection or "none",
            "--appearance",
            json.dumps(self.preview.options),
        ]
        for key, flag in (("IconSize", "--icon-size"), ("PreviewSize", "--preview-size")):
            value = self.inputs[key].value()
            if self.force_sizes or value != self.saved_sizes[key]:
                args.extend((flag, str(value)))
        return args

    def save(self):
        self.setEnabled(False)
        self.status.setText("Building the theme…")
        self.process.start(sys.executable, self.arguments())

    def process_error(self, error):
        if error == QProcess.FailedToStart:
            self.setEnabled(True)
            self.status.setText(self.process.errorString())

    def finished(self, code, exit_status):
        self.setEnabled(True)
        output = bytes(self.process.readAllStandardOutput()).decode(errors="replace")
        if code or exit_status != QProcess.NormalExit:
            self.status.setText("Could not apply changes.")
            QMessageBox.warning(self, "Yoru Settings", output[-2000:] or self.process.errorString())
            return
        self.force_sizes = False
        self.saved_sizes = {key: self.inputs[key].value() for key in SIZES}
        self.status.setText(output.strip().splitlines()[-1])

    def closeEvent(self, event):
        if self.process.state() != QProcess.NotRunning:
            event.ignore()
        else:
            super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    panel = Settings()
    panel.show()
    sys.exit(app.exec())
