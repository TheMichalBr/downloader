import json, shutil

from .config import HISTORY, OLD_HISTORY

def load():
    try:
        if OLD_HISTORY.exists() and not HISTORY.exists():
            shutil.move(OLD_HISTORY, HISTORY)
        records = json.loads(HISTORY.read_text(encoding="utf-8"))
        return [r for r in records if isinstance(r, dict) and {"title", "path", "folder"} <= r.keys()]
    except (OSError, ValueError, TypeError):
        return []

def save(records):
    try:
        temp = HISTORY.with_suffix(".tmp")
        temp.write_text(json.dumps(records[-200:]), encoding="utf-8")
        temp.replace(HISTORY)
    except OSError:
        pass
