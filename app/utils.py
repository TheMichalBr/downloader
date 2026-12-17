import re
from urllib.parse import urlparse

RESERVED = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", re.I)

def safe_name(text):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", text).strip(" .")[:120].strip(" .") or "video"
    return f"_{name}" if RESERVED.match(name) else name

def is_youtube(url):
    u = urlparse(url)
    host = (u.hostname or "").lower()
    return u.scheme in ("http", "https") and (host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com"))

def size_text(n):
    if not n:
        return "-"
    return f"{n / 1024**3:.2f} GB" if n >= 1024**3 else f"{n / 1024**2:.1f} MB"

def time_text(sec):
    if sec is None:
        return "-"
    m, sec = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02}:{sec:02}" if h else f"{m:02}:{sec:02}"

def friendly(error):
    text = str(error).removeprefix("ERROR: ")
    hints = {"403": "Update yt-dlp and check that Deno is installed.",
             "Requested format is not available": "Choose a different quality or format.",
             "getaddrinfo": "Check your internet connection.",
             "Sign in": "This video requires a signed-in account."}
    hint = next((v for k, v in hints.items() if k in text), "")
    return f"{text}\n{hint}".strip()
