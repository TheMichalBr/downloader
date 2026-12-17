import shutil, sys
from pathlib import Path

VIDEO = ("mp4", "mkv", "webm")
AUDIO = ("mp3", "m4a", "opus", "flac", "wav")
APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
HISTORY = APP_DIR / "history.json"
OLD_HISTORY = Path.home() / ".downloader_history.json"

def find_runtimes():
    found = {}
    for name in ("deno", "node"):
        path = shutil.which(name)
        local = Path.home() / ".deno" / "bin" / "deno.exe"
        if not path and name == "deno" and local.exists():
            path = str(local)
        if path:
            found[name] = {"path": path}
    return found
