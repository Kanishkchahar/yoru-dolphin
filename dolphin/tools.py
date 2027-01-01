"""Yoru Tools dialogs, run in a process separate from Dolphin."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from operations import COLORS, VIDEO, convert, duplicates, folder_color, publish

try:
    from PySide6.QtCore import QLocale, QStandardPaths, Qt, QThread, QUrl, Signal
    from PySide6.QtGui import QImage, QImageReader, QPainter, QPixmap, QTransform
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QMessageBox,
        QPushButton,
        QSpinBox,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
    )
except ImportError:
    message = "Install PySide6 for the Yoru Tools dialogs."
    if shutil.which("kdialog"):
        subprocess.run(["kdialog", "--error", message], check=False)
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", "Yoru Tools", message], check=False)
    sys.exit(message)


def edited_image(image, edges, rotation):
    left, top, right, bottom = edges
    width, height = image.width() - left - right, image.height() - top - bottom
    if min(*edges, rotation) < 0 or min(width, height) < 1:
        raise ValueError("Keep at least one pixel on each axis.")
    cropped = image.copy(left, top, width, height).transformed(QTransform().rotate(rotation))
    # Render only pixels. Do not copy source text, EXIF, location or color profiles.
    clean = QImage(cropped.size(), QImage.Format_RGBA8888)
    if clean.isNull():
        raise ValueError("This image is too large.")
    clean.fill(Qt.transparent)
    painter = QPainter(clean)
    painter.drawImage(0, 0, cropped)
    painter.end()
    return clean


def edit(path):
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    image = reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    dialog = QDialog()
    dialog.setWindowTitle("Edit image · Yoru")
    layout = QVBoxLayout(dialog)
    view = QLabel()
    view.setFixedSize(480, 260)
    view.setAlignment(Qt.AlignCenter)
    layout.addWidget(view)
    form = QFormLayout()
    layout.addLayout(form)
    rotate = QComboBox()
    rotate.addItems(["Original", "90° clockwise", "180°", "90° counterclockwise"])
    form.addRow("Rotate", rotate)
    crop = []
    for label, extent in zip(("Left", "Top", "Right", "Bottom"), [image.width(), image.height()] * 2):
        spin = QSpinBox()
        spin.setRange(0, extent - 1)
        spin.setSuffix(" px")
        crop.append(spin)
        form.addRow("Crop " + label.lower(), spin)
    layout.addWidget(QLabel("Saves the first frame as a new PNG without source metadata."))
    save = QPushButton("Save clean copy")
    layout.addWidget(save)
    save.clicked.connect(dialog.accept)
    preview = image.scaled(480, 480, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def update():
        left, top, right, bottom = (s.value() for s in crop)
        w, h = image.width() - left - right, image.height() - top - bottom
        save.setEnabled(w > 0 and h > 0)
        if not save.isEnabled():
            view.setText("Keep at least one pixel on each axis.")
            return
        sx, sy = preview.width() / image.width(), preview.height() / image.height()
        part = preview.copy(int(left * sx), int(top * sy), max(1, round(w * sx)), max(1, round(h * sy)))
        part = part.transformed(QTransform().rotate(rotate.currentIndex() * 90))
        view.setPixmap(
            QPixmap.fromImage(part.scaled(view.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        )

    for spin in crop:
        spin.valueChanged.connect(update)
    rotate.currentIndexChanged.connect(update)
    update()
    if dialog.exec():
        clean = edited_image(image, [s.value() for s in crop], rotate.currentIndex() * 90)
        with tempfile.TemporaryDirectory(dir=path.parent, prefix=".yoru-") as directory:
            output = Path(directory) / "copy.png"
            if not clean.save(str(output)):
                raise ValueError("Could not save the edited image.")
            return publish(output, path, "png")


class Worker(QThread):
    progress = Signal(str)
    result = Signal(object)
    failed = Signal(str)

    def __init__(self, task):
        super().__init__()
        self.task = task

    def run(self):
        try:
            self.result.emit(self.task(self.isInterruptionRequested, self.progress.emit))
        except InterruptedError:
            self.failed.emit("Cancelled.")
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.failed.emit(str(error))


class TaskDialog(QDialog):
    def __init__(self, path, video):
        super().__init__()
        self.setWindowTitle("Convert video · Yoru" if video else "Find duplicates · Yoru")
        self.resize(620, 200 if video else 430)
        layout = QVBoxLayout(self)
        self.status = QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setText(str(path))
        layout.addWidget(self.status)
        self.options = QComboBox()
        self.options.addItems(list(VIDEO))
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Matching files · double-click to reveal in Dolphin"])
        self.tree.setHorizontalScrollMode(QTreeWidget.ScrollPerPixel)
        self.tree.setTextElideMode(Qt.ElideMiddle)
        self.tree.itemDoubleClicked.connect(self.reveal)
        if video:
            layout.addWidget(self.options)

            def task(cancel, update):
                return convert(path, self.format, cancel, update)
        else:
            layout.addWidget(self.tree)

            def task(cancel, update):
                return duplicates(path, cancel, update)

        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.start = QPushButton("Convert a copy" if video else "Scan folder")
        self.close_button = QPushButton("Close")
        buttons.addWidget(self.start)
        buttons.addWidget(self.close_button)
        self.worker = Worker(task)
        self.worker.progress.connect(self.status.setText)
        self.worker.result.connect(self.show_result)
        self.worker.failed.connect(self.status.setText)
        self.worker.finished.connect(self.finish)
        self.start.clicked.connect(self.begin)
        self.close_button.clicked.connect(self.reject)

    def begin(self):
        self.tree.clear()
        self.format = self.options.currentText()
        self.start.setEnabled(False)
        self.options.setEnabled(False)
        self.close_button.setText("Cancel")
        self.status.setText("Starting…")
        self.worker.start()

    def reject(self):
        if self.worker.isRunning():
            self.worker.requestInterruption()
            self.status.setText("Cancelling…")
        else:
            super().reject()

    def finish(self):
        self.start.setEnabled(True)
        self.options.setEnabled(True)
        self.close_button.setText("Close")

    def show_result(self, result):
        if isinstance(result, Path):
            self.status.setText(f"Saved {result}")
            return
        groups, skipped = result
        self.status.setText(
            f"{len(groups)} matching groups · {skipped} skipped or changed · No files removed"
        )
        for size, paths in groups:
            item = QTreeWidgetItem(
                self.tree,
                [f"{len(paths)} copies · {QLocale().formattedDataSize(size)} each"],
            )
            for path in paths:
                child = QTreeWidgetItem(item, [str(path)])
                child.setToolTip(0, str(path))
            item.setExpanded(True)

    def reveal(self, item, column):
        if item.parent():
            subprocess.Popen(["dolphin", "--select", item.text(0)])


def color_dialog(path):
    dialog = QDialog()
    dialog.setWindowTitle("Folder color · Yoru")
    layout = QVBoxLayout(dialog)
    label = QLabel()
    label.setTextFormat(Qt.PlainText)
    label.setText(
        f"{path.name}\n\nThis changes the folder’s .directory icon setting.\nRestore returns to its previous icon."
    )
    layout.addWidget(label)
    choices = QComboBox()
    choices.addItems([*COLORS, "Restore"])
    layout.addWidget(choices)
    apply = QPushButton("Apply to folder")
    apply.clicked.connect(dialog.accept)
    layout.addWidget(apply)
    if dialog.exec():
        folder_color(path, choices.currentText())
        if shutil.which("busctl"):
            urls = [QUrl.fromLocalFile(str(path)).toString()]
            if str(path.parent) == QStandardPaths.writableLocation(QStandardPaths.DesktopLocation):
                desktop = QUrl("desktop:/")
                desktop.setPath("/" + path.name)
                urls.append(desktop.toString())
            subprocess.run(
                [
                    "busctl",
                    "--user",
                    "emit",
                    "/",
                    "org.kde.KDirNotify",
                    "FilesChanged",
                    "as",
                    str(len(urls)),
                    *urls,
                ],
                check=False,
            )


if __name__ == "__main__":
    app = QApplication(sys.argv[:1])
    app.setStyleSheet("""
        QDialog, QMessageBox {background:#191828;}
        QLabel, QTreeWidget, QPushButton, QComboBox, QSpinBox, QHeaderView::section {color:#ede8ff;}
        QTreeWidget, QComboBox, QSpinBox, QHeaderView::section {background:#242136; padding:6px; border:1px solid #403854;}
        QPushButton {background:#443861; padding:8px 15px; border-radius:7px;}
        QPushButton:hover {background:#5b4d80;} QPushButton:disabled {color:#a69bb5;}
    """)
    try:
        mode, path = sys.argv[1], Path(sys.argv[2])
        if (
            not path.is_absolute()
            or path.is_symlink()
            or not (path.is_dir() if mode in ("color", "duplicates") else path.is_file())
        ):
            raise ValueError("Select a local file or folder.")
        if mode == "edit":
            result = edit(path)
            if result:
                QMessageBox.information(None, "Yoru Tools", f"Saved {result}")
        elif mode == "color":
            color_dialog(path)
        elif mode in ("duplicates", "video"):
            task = TaskDialog(path, mode == "video")
            task.exec()
            task.worker.requestInterruption()
            task.worker.wait()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        QMessageBox.warning(None, "Yoru Tools", str(error))
