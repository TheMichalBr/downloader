import base64, queue, threading, time
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import *

from . import engine, history
from .config import AUDIO, VIDEO
from .utils import friendly, is_youtube, safe_name, size_text
from .widgets import JobCard, label

@dataclass
class Job:
    id: int
    url: str
    name: str
    kind: str
    quality: object
    folder: Path

class Signals(QObject):
    info = Signal(str, dict, bytes)
    failed = Signal(str)
    update = Signal(int, dict)

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Downloader")
        self.setFixedSize(1060, 660)
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
        self.sig, self.todo = Signals(), queue.Queue()
        self.cards, self.cancelled, self.url_ok, self.count = {}, set(), "", 0
        self.current, self.closing = None, False
        self.pix = QPixmap()
        self.heights = []

        main = QHBoxLayout(self)
        main.setContentsMargins(20, 20, 20, 20)
        main.setSpacing(20)
        panel = self.panel = QFrame(objectName="panel")
        panel.setFixedWidth(360)
        left = QVBoxLayout(panel)
        left.setContentsMargins(20, 20, 20, 20)
        left.setSpacing(10)
        self.url = QLineEdit(placeholderText="Paste a YouTube link")
        self.load = QPushButton("Load video")
        self.thumb = label("Video preview", "thumb")
        self.thumb.setFixedSize(320, 180)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.meta = label("", "muted", True)
        self.name = QLineEdit(placeholderText="File name")
        self.kind, self.quality = QComboBox(), QComboBox()
        for header, kinds, suffix in (("VIDEO FORMATS", VIDEO, "video"),
                                      ("AUDIO FORMATS", AUDIO, "audio only")):
            self.kind.addItem(header)
            self.kind.model().item(self.kind.count() - 1).setEnabled(False)
            for k in kinds:
                self.kind.addItem(f"{k.upper()}  ({suffix})", k)
        self.kind.setCurrentIndex(1)
        for combo in (self.kind, self.quality):
            combo.setItemDelegate(QStyledItemDelegate(combo))
            combo.setMaxVisibleItems(10)
            combo.setCursor(Qt.PointingHandCursor)
        self.folder = QLineEdit(str(Path.home() / "Downloads"), readOnly=True)
        pick = QPushButton("Choose folder")
        self.add = QPushButton("Add to queue", objectName="primary", enabled=False)
        def row(*widgets):
            line = QHBoxLayout()
            line.setSpacing(8)
            for w in widgets:
                line.addWidget(w)
            left.addLayout(line)

        self.load.setText("Load")
        left.addWidget(label("New download", "title"))
        row(self.url, self.load)
        left.addWidget(self.thumb)
        left.addWidget(self.meta)
        left.addWidget(label("File name", "muted"))
        left.addWidget(self.name)
        row(label("Format", "muted"), label("Quality", "muted"))
        row(self.kind, self.quality)
        left.addWidget(label("Save to", "muted"))
        pick.setText("Browse")
        row(self.folder, pick)
        left.addStretch()
        left.addWidget(self.add)
        main.addWidget(panel)

        self.tabs = QTabWidget()
        self.jobs = self.make_list("Queue")
        self.done = self.make_list("History")
        clear = QPushButton("Clear list")
        clear.setToolTip("Removes finished entries in this tab. Files stay on disk.")
        clear.clicked.connect(self.clear_tab)
        corner = QWidget()
        wrap = QHBoxLayout(corner)
        wrap.setContentsMargins(0, 0, 0, 6)
        wrap.addWidget(clear)
        self.tabs.setCornerWidget(corner)
        main.addWidget(self.tabs, 1)

        self.load.clicked.connect(self.fetch)
        self.url.returnPressed.connect(self.fetch)
        self.url.textChanged.connect(lambda: self.add.setEnabled(False))
        self.kind.currentIndexChanged.connect(lambda _: self.fill_quality())
        self.name.returnPressed.connect(lambda: self.add.isEnabled() and self.enqueue())
        pick.clicked.connect(self.pick_folder)
        self.add.clicked.connect(self.enqueue)
        self.sig.info.connect(self.show_info)
        self.sig.failed.connect(self.show_error)
        self.sig.update.connect(self.update_job)
        self.load_history()
        self.thread = threading.Thread(target=self.worker, daemon=True)
        self.thread.start()

    def make_list(self, title):
        holder = QWidget(objectName="list")
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 8, 4, 0)
        layout.setSpacing(6)
        layout.addStretch()
        scroll = QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(holder)
        scroll.viewport().setStyleSheet("background: transparent;")
        self.tabs.addTab(scroll, title)
        return layout

    def clear_tab(self):
        layout = (self.jobs, self.done)[self.tabs.currentIndex()]
        for jid, card in list(self.cards.items()):
            if card.finished and layout.indexOf(card) >= 0:
                self.button_clicked(jid)

    def to_history(self, card, record):
        card.record, card.folder = record, record["folder"]
        path = Path(record["path"].removeprefix("Saved to "))
        card.path = path
        exists = path.is_file()
        info = [path.suffix[1:].upper(), size_text(path.stat().st_size) if exists else "File missing",
                record.get("when", "")]
        card.apply({"state": "Done", "stats": "  ·  ".join(x for x in info if x)})
        card.play.setVisible(exists)
        card.setToolTip(f"Click to play\n{path}" if exists else str(path))
        if exists:
            card.setCursor(Qt.PointingHandCursor)
        for widget in (card.bar, card.audio_bar, card.video_label, card.audio_label):
            widget.hide()
        card.status.hide()
        self.jobs.removeWidget(card)
        self.done.insertWidget(0, card)

    def load_history(self):
        for record in history.load():
            pix = QPixmap()
            try:
                pix.loadFromData(base64.b64decode(record.get("thumb", "")))
            except (ValueError, TypeError):
                pass
            self.to_history(self.new_card(record["title"], pix), record)

    def new_card(self, title, thumb):
        self.count += 1
        jid = self.count
        card = self.cards[jid] = JobCard(title, lambda: self.button_clicked(jid), thumb)
        return card

    def save_history(self):
        history.save([c.record for c in self.cards.values() if c.record])

    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Save to", self.folder.text())
        if d:
            self.folder.setText(d)

    def fetch(self):
        url = self.url.text().strip()
        if not url or not self.load.isEnabled():
            return
        if not is_youtube(url):
            self.show_error("Paste a valid YouTube link.")
            return
        self.load.setEnabled(False)
        self.add.setEnabled(False)
        self.load.setText("Loading…")

        def task():
            try:
                data, image = engine.fetch_info(url)
                self.sig.info.emit(url, data, image)
            except Exception as error:
                self.sig.failed.emit(friendly(error))
        threading.Thread(target=task, daemon=True).start()

    def reset_load(self):
        self.load.setEnabled(True)
        self.load.setText("Load")

    def show_info(self, url, d, img):
        self.reset_load()
        if url != self.url.text().strip():
            return
        self.url_ok = url
        pix = self.pix = QPixmap()
        if img and pix.loadFromData(img):
            self.thumb.setPixmap(pix.scaled(320, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.thumb.setText("No preview")
        self.name.setText(d.get("title", "video"))
        self.meta.setText(f"{d.get('uploader', '')}  {d.get('duration_string', '')}")
        self.heights = sorted({f["height"] for f in d.get("formats", [])
                               if f.get("height") and f.get("vcodec") != "none"
                               and f.get("ext") != "mhtml"}, reverse=True)
        self.fill_quality()
        self.add.setEnabled(self.quality.count() > 0)

    def fill_quality(self):
        kind = self.kind.currentData()
        self.quality.clear()
        if kind in VIDEO:
            for h in self.heights:
                self.quality.addItem(f"{h}p", h)
        elif kind in ("flac", "wav"):
            self.quality.addItem("Lossless", "0")
        else:
            self.quality.addItem("Best quality", "0")
            for rate in ("320", "256", "192", "128", "96"):
                self.quality.addItem(f"{rate} kbps", rate)

    def show_error(self, text):
        self.reset_load()
        QMessageBox.warning(self, "Could not load video", text)

    def enqueue(self):
        if not self.add.isEnabled():
            return
        name, kind = safe_name(self.name.text()), self.kind.currentData()
        card = self.new_card(f"{name}.{kind}", self.pix)
        card.folder = self.folder.text()
        card.stats.setText(self.quality.currentText())
        self.jobs.insertWidget(self.jobs.count() - 1, card)
        self.tabs.setCurrentIndex(0)
        self.todo.put(Job(self.count, self.url_ok, name, kind, self.quality.currentData(), Path(card.folder)))
        self.add.setEnabled(False)
        self.panel.setEnabled(False)
        self.add.setText("Added to queue ✓")
        QTimer.singleShot(3000, self.reset_form)

    def reset_form(self):
        self.url.clear()
        self.name.clear()
        self.meta.clear()
        self.thumb.clear()
        self.thumb.setText("Video preview")
        self.url_ok, self.heights, self.pix = "", [], QPixmap()
        self.fill_quality()
        self.add.setText("Add to queue")
        self.add.setEnabled(False)
        self.panel.setEnabled(True)
        self.url.setFocus()

    def closeEvent(self, event):
        if any(not c.finished for c in self.cards.values()):
            if QMessageBox.question(self, "Downloads in progress", "Quit and stop the downloads?") != QMessageBox.Yes:
                event.ignore()
                return
        self.closing = True
        self.todo.put(None)
        self.hide()
        self.thread.join(timeout=15)
        event.accept()

    def button_clicked(self, jid):
        card = self.cards.get(jid)
        if not card:
            return
        if card.finished:
            card.hide()
            self.cards.pop(jid).deleteLater()
            self.save_history()
            return
        self.cancelled.add(jid)
        if jid == self.current:
            card.status.setText("Cancelling…")
            card.button.setEnabled(False)
        else:
            card.apply({"state": "Cancelled"})

    def update_job(self, jid, data):
        card = self.cards.get(jid)
        if not card or (jid in self.cancelled and data["state"] not in ("Cancelled", "Done", "Failed")):
            return
        card.apply(data)
        if data["state"] == "Done":
            buffer = QBuffer()
            buffer.open(QIODevice.WriteOnly)
            card.thumb.save(buffer, "PNG")
            self.to_history(card, {"title": card.title.text(), "folder": card.folder, "path": data["path"],
                                   "when": time.strftime("%d.%m.%Y %H:%M"),
                                   "thumb": base64.b64encode(bytes(buffer.data())).decode()})
            self.save_history()

    def worker(self):
        while (job := self.todo.get()) and not self.closing:
            if job.id in self.cancelled:
                continue
            self.current = job.id
            try:
                path = engine.download(job, lambda data: self.sig.update.emit(job.id, data),
                                       lambda: self.closing or job.id in self.cancelled)
                self.sig.update.emit(job.id, {"state": "Done", "percent": 100, "path": str(path)})
            except engine.Cancelled:
                self.sig.update.emit(job.id, {"state": "Cancelled"})
            except Exception as error:
                self.sig.update.emit(job.id, {"state": "Failed", "error": friendly(error)})
            finally:
                self.current = None
