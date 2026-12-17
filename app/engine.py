import shutil, tempfile, urllib.request
from pathlib import Path

import yt_dlp

from .config import AUDIO, find_runtimes
from .utils import size_text, time_text

Cancelled = yt_dlp.utils.DownloadCancelled

class Silent:
    def debug(self, message): pass
    def info(self, message): pass
    def warning(self, message): pass
    def error(self, message): pass

def options():
    base = {"noplaylist": True, "quiet": True, "no_color": True, "logger": Silent()}
    runtimes = find_runtimes()
    if runtimes:
        base["js_runtimes"] = runtimes
    return base

def fetch_info(url):
    with yt_dlp.YoutubeDL(options()) as y:
        data = y.extract_info(url, download=False)
    if data.get("_type") == "playlist":
        raise ValueError("Playlists are not supported. Paste a link to a single video.")
    if data.get("is_live"):
        raise ValueError("Live streams cannot be downloaded while they are running.")
    try:
        image = urllib.request.urlopen(f"https://i.ytimg.com/vi/{data['id']}/mqdefault.jpg", timeout=10).read()
    except Exception:
        image = b""
    return data, image

def unique_path(folder, name, ext):
    path, n = folder / f"{name}.{ext}", 1
    while path.exists():
        n += 1
        path = folder / f"{name} ({n}).{ext}"
    return path

def download(job, report, cancelled):
    def check():
        if cancelled():
            raise Cancelled()

    def progress(d):
        check()
        if d["status"] != "downloading":
            return
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        percent = min(100, int(d.get("downloaded_bytes", 0) / total * 100)) if total else 0
        part = "audio" if d.get("info_dict", {}).get("vcodec") == "none" else "video"
        speed = d.get("speed")
        report({"state": f"Downloading {part} · {percent}%", "percent": percent, "busy": not total, "part": part,
                "stats": "  ·  ".join((f"{100 - percent if total else '?'}% left", size_text(total),
                                      f"{size_text(speed)}/s" if speed else "-",
                                      f"ETA {time_text(d.get('eta'))}"))})

    def processing(d):
        check()
        if d["status"] == "started":
            step = {"Merger": "Merging video and audio", "ExtractAudio": "Converting audio",
                    "VideoRemuxer": "Changing container"}.get(d["postprocessor"], "Finishing")
            report({"state": f"Processing: {step}…", "busy": True})

    check()
    report({"state": "Preparing…", "busy": True})
    job.folder.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".downloader-", dir=job.folder))
    try:
        opts = {**options(), "concurrent_fragment_downloads": 4, "retries": 10, "fragment_retries": 10,
                "outtmpl": str(work).replace("%", "%%") + "/media.%(ext)s",
                "progress_hooks": [progress], "postprocessor_hooks": [processing]}
        kind, limit = job.kind, f"[height<={job.quality}]"
        if kind in AUDIO:
            opts["format"] = "ba/b"
            opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": kind,
                                       "preferredquality": str(job.quality)}]
        elif kind == "webm":
            opts["format"] = f"bv*[ext=webm]{limit}+ba[ext=webm]/b[ext=webm]{limit}"
            opts["merge_output_format"] = "webm"
        else:
            opts["format"] = f"bv*{limit}+ba/b{limit}"
            opts["merge_output_format"] = kind
            opts["postprocessors"] = [{"key": "FFmpegVideoRemuxer", "preferedformat": kind}]
            if kind == "mp4":
                opts["format_sort"] = ["res", "vcodec:h264", "acodec:aac"]
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([job.url])
        check()
        result = work / f"media.{kind}"
        if not result.is_file():
            raise RuntimeError("The output file was not created.")
        target = unique_path(job.folder, job.name, kind)
        shutil.move(result, target)
        return target
    finally:
        shutil.rmtree(work, ignore_errors=True)
