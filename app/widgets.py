from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QVBoxLayout

from .icons import FOLDER, PLAY, TRASH, icon

def label(text="", name="", wrap=False):
    w = QLabel(text, objectName=name)
    w.setTextFormat(Qt.PlainText)
    w.setWordWrap(wrap)
    return w

class JobCard(QFrame):
    def __init__(self, title, on_button, thumb):
        super().__init__(objectName="job")
        self.record = None
        self.thumb = thumb
        self.folder = ""
        self.finished = False
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 14, 16, 14)
        top = QHBoxLayout()
        self.title = label(title, "heading", True)
        self.button = QPushButton("✕", objectName="close")
        self.button.setFixedSize(30, 30)
        self.button.setToolTip("Cancel download")
        self.button.setCursor(Qt.PointingHandCursor)
        self.path = None
        self.play = QPushButton(objectName="tool")
        self.play.setIcon(icon(PLAY))
        self.play.setFixedSize(30, 30)
        self.play.setToolTip("Play")
        self.play.clicked.connect(self.start_playback)
        self.play.hide()
        self.open = QPushButton(objectName="tool")
        self.open.setIcon(icon(FOLDER))
        self.open.setFixedSize(30, 30)
        self.open.setToolTip("Open folder")
        self.open.setCursor(Qt.PointingHandCursor)
        self.open.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder)))
        self.open.hide()
        self.button.clicked.connect(on_button)
        preview = label("", "thumb")
        preview.setFixedSize(96, 54)
        if not thumb.isNull():
            preview.setPixmap(thumb.scaled(96, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top.addWidget(preview, 0, Qt.AlignTop)
        top.addWidget(self.title, 1)
        top.addWidget(self.play, 0, Qt.AlignTop)
        top.addWidget(self.open, 0, Qt.AlignTop)
        top.addWidget(self.button, 0, Qt.AlignTop)
        box.addLayout(top)
        self.status = label("Queued")
        self.bar = QProgressBar(textVisible=False)
        self.audio_bar = QProgressBar(textVisible=False)
        self.video_label = label("Video", "muted")
        self.audio_label = label("Audio", "muted")
        self.has_video = False
        self.stats = label("", "muted", True)
        self.error = label("", "error", True)
        self.error.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.error.hide()
        for w in (self.status, self.video_label, self.bar, self.audio_label, self.audio_bar,
                  self.stats, self.error):
            box.addWidget(w)
        for w in (self.video_label, self.audio_label, self.audio_bar):
            w.hide()

    def start_playback(self):
        if not (self.path and self.path.is_file()):
            QMessageBox.warning(self, "File missing", "The file was moved or deleted.")
        elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.path))):
            QMessageBox.warning(self, "Cannot play", "No player is set for this file type.")

    def mouseReleaseEvent(self, event):
        if self.record and event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.start_playback()

    def update_bars(self, state, d):
        part, busy, percent = d.get("part"), d.get("busy", False), d.get("percent", 0)
        if part == "video":
            self.has_video = True
            self.video_label.show()
        if part == "audio" and self.has_video:
            self.set_bar(self.bar, False, 100)
            self.audio_label.show()
            self.audio_bar.show()
            self.set_bar(self.audio_bar, busy, percent)
        elif self.audio_bar.isHidden():
            self.set_bar(self.bar, busy, percent)
        elif state.startswith("Processing") or state == "Done":
            self.set_bar(self.audio_bar, False, 100)
        else:
            self.set_bar(self.audio_bar, False, self.audio_bar.value())

    def set_bar(self, bar, busy, percent):
        bar.setRange(0, 0 if busy else 100)
        if not busy:
            bar.setValue(percent)

    def apply(self, d):
        state = d["state"]
        self.status.setText(state)
        color = {"Done": "#6fbf8f", "Failed": "#e58a8f", "Cancelled": "#8d9096"}.get(
            state, "#d9a85c" if state.startswith("Processing") else "#7fa9e8")
        self.status.setStyleSheet(f"color: {color}; font-weight: 600;")
        self.stats.setText(d.get("stats", ""))
        self.update_bars(state, d)
        if d.get("error"):
            self.error.setText(d["error"])
            self.error.show()
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)
        if state in ("Done", "Failed", "Cancelled"):
            self.finished = True
            self.button.setToolTip("Remove from list (the file stays)")
            self.button.setText("")
            self.button.setIcon(icon(TRASH, "#ff8f9c"))
            self.open.setVisible(state == "Done")
            self.button.setEnabled(True)
