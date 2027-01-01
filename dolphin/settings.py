#!/usr/bin/env python3
"""A local, opt-in control panel for the Yoru Dolphin installer."""

import json
import sys
import time

try:
    from PySide6.QtCore import (
        QIODevice,
        QProcess,
        QRectF,
        QSaveFile,
        QSettings,
        Qt,
        QTimer,
        QUrl,
    )
    from PySide6.QtGui import QColor, QIcon, QPainter, QPalette
    from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QColorDialog,
        QComboBox,
        QFileDialog,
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

from install import CONFIG, FEATURES, RC, RECORD, SOURCE
from profiles import PRESETS, VERSION, parse_profile, stable_version
from theme import DEFAULTS, LIMITS, appearance, surfaces

TOOLS = {
    "preview": ("Quick Look", "Space to preview, arrows to browse"),
    "menu": ("Yoru Tools", "File actions, duplicates, colors and media"),
    "git": ("Git status and badges", "Requires libgit2 development files"),
    "projects": ("Project bookmarks and badges", "Pin and discover projects in the toolbar"),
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
        self.setup_profiles()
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
            QLabel, QCheckBox, QComboBox {color: #dcd8ed;}
            QLabel#title {font-size: 23px; font-weight: 600; color: #eee9ff;}
            QTabWidget::pane {background:#201e30; border:1px solid #383450; border-radius:12px;}
            QTabBar::tab {padding:8px 18px; color:#bcb4d5; background:transparent;}
            QTabBar::tab:selected {color:#d7c4ff; border-bottom:2px solid #b49beb;}
            QPushButton, QSpinBox, QComboBox {padding:6px 12px; background:#302c46; border:1px solid #49435f;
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

    def setup_profiles(self):
        grid = QGridLayout()
        page = QWidget()
        page.setLayout(grid)
        grid.setContentsMargins(18, 14, 18, 14)
        grid.setSpacing(12)
        self.tabs.addTab(page, "Profiles && updates")
        self.presets = QComboBox()
        self.presets.addItems(PRESETS)
        grid.addWidget(self.presets, 0, 0)
        for title, row, col, action in (
            ("Preview preset", 0, 1, self.apply_preset),
            ("Import settings…", 1, 0, self.import_settings),
            ("Export settings…", 1, 1, self.export_settings),
            ("Check for updates", 3, 1, self.check_updates),
        ):
            button = QPushButton(title)
            button.clicked.connect(action)
            grid.addWidget(button, row, col)
            if row == 3:
                self.check = button
        self.prefs = QSettings(str(CONFIG / "yoru-dolphin-settings.ini"), QSettings.IniFormat)
        self.automatic = QCheckBox("Check GitHub daily when Settings opens")
        self.automatic.setChecked(self.prefs.value("automatic", False, type=bool))
        self.automatic.toggled.connect(self.toggle_updates)
        grid.addWidget(self.automatic, 2, 0, 1, 2)
        self.message = QLabel(f"Yoru Dolphin v{VERSION}")
        self.message.setOpenExternalLinks(True)
        self.message.setWordWrap(True)
        grid.addWidget(self.message, 3, 0)
        self.network = QNetworkAccessManager(self)
        self.network.setTransferTimeout(12000)
        if self.automatic.isChecked():
            previous = self.prefs.value("lastCheck", 0, type=int)
            if not 0 <= time.time() - previous < 86400:
                QTimer.singleShot(0, self.check_updates)
            else:
                self.show_version(self.prefs.value("lastTag", ""))

    def apply_preset(self):
        for key, value in PRESETS[self.presets.currentText()].items():
            if key in self.colors:
                self.change(key, value)
            else:
                self.inputs[key].setValue(value)
        self.tabs.setCurrentIndex(0)

    def profile(self):
        return {
            "schema": 1,
            "appearance": self.preview.options.copy(),
            "sizes": {key: self.inputs[key].value() for key in SIZES},
            "features": [key for key in FEATURES if self.tools[key].isChecked()],
        }

    def import_settings(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import settings", "", "Yoru settings (*.json)")
        if not path:
            return
        try:
            with open(path, "rb") as stream:
                profile = parse_profile(stream.read(16385))
        except (ValueError, OSError, RecursionError) as error:
            QMessageBox.warning(self, "Cannot import settings", str(error))
            return
        self.load(profile, profile["sizes"])
        self.force_sizes = True
        self.status.setText("Imported. Review the optional tools before applying.")
        self.tabs.setCurrentIndex(0)

    def export_settings(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export settings", "yoru.json", "Yoru settings (*.json)")
        if path:
            try:
                data = json.dumps(self.profile(), indent=2)
                parse_profile(data)
                output = QSaveFile(path)
                payload = (data + "\n").encode()
                if (
                    not output.open(QIODevice.WriteOnly)
                    or output.write(payload) != len(payload)
                    or not output.commit()
                ):
                    raise OSError(output.errorString())
                self.status.setText("Settings exported.")
            except (ValueError, OSError) as error:
                QMessageBox.warning(self, "Cannot export settings", str(error))

    def toggle_updates(self, enabled):
        # This preference belongs to Settings, not to the installed Dolphin theme.
        self.prefs.setValue("automatic", enabled)
        if enabled:
            self.check_updates()

    def check_updates(self):
        if not self.check.isEnabled():
            return
        self.prefs.setValue("lastCheck", int(time.time()))
        self.message.setText("Checking GitHub…")
        self.check.setEnabled(False)
        request = QNetworkRequest(
            QUrl("https://api.github.com/repos/Kanishkchahar/yoru-dolphin/releases/latest")
        )
        request.setRawHeader(b"User-Agent", b"Yoru-Dolphin-Settings")
        reply = self.network.get(request)
        reply.finished.connect(lambda: self.receive_version(reply))

    def receive_version(self, reply):
        self.check.setEnabled(True)
        try:
            if reply.error() != QNetworkReply.NoError:
                raise ValueError
            release = json.loads(bytes(reply.read(262144)))
            if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
                raise ValueError
            tag = release.get("tag_name")
            stable_version(tag)
            self.prefs.setValue("lastTag", tag)
            self.show_version(tag)
        except (ValueError, RecursionError):
            self.message.setText("Could not check releases. Try again later.")
        finally:
            reply.deleteLater()

    def show_version(self, tag):
        try:
            newer = stable_version(tag) > stable_version("v" + VERSION)
        except ValueError:
            return
        if newer:
            self.tabs.setTabText(2, f"Updates · {tag}")
            self.message.setText(
                f'<a style="color:#cbb4ff" href="https://github.com/Kanishkchahar/yoru-dolphin/releases/tag/{tag}">View {tag} on GitHub</a>'
            )
        else:
            self.tabs.setTabText(2, "Profiles && updates")
            self.message.setText(f"v{VERSION} · No newer stable release")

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
