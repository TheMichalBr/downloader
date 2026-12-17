import os, shutil, sys, tempfile
from pathlib import Path

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    os.environ["PATH"] = sys._MEIPASS + os.pathsep + os.environ.get("PATH", "")

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from app.config import find_runtimes
from app.icons import app_pixmap
from app.style import STYLE
from app.window import Window

def main():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("local.downloader")
    app = QApplication(sys.argv)
    app.setApplicationName("Downloader")
    app.setStyle("Fusion")
    app.setWindowIcon(QIcon(app_pixmap()))
    arrow = Path(tempfile.gettempdir()) / "downloader_arrow.svg"
    arrow.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="12" height="8">'
                     '<path d="M1 1l5 5 5-5" fill="none" stroke="#8d9096" stroke-width="2"/></svg>')
    app.setStyleSheet(STYLE.replace("ARROW", arrow.as_posix()))
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        QMessageBox.critical(None, "Downloader", "Install ffmpeg and add it to PATH!")
        return 1
    if not find_runtimes():
        QMessageBox.warning(None, "Downloader",
                            "Deno was not found. Run \"winget install DenoLand.Deno\" and restart the computer. "
                            "Without it, YouTube downloads can fail.")
    window = Window()
    window.show()
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())