import os
import re
import gzip
import urllib.request
import socket
from typing import Dict, Any, Optional

try:
    import yt_dlp
except ImportError:
    yt_dlp = None


def _proxy_alive(proxy_url: str) -> bool:
    try:
        host = proxy_url.replace("http://", "").replace("https://", "").split(":")[0]
        port = int(proxy_url.split(":")[-1].split("/")[0])
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False


def extract_video_id(url: str) -> Optional[str]:
    patterns = [
        r'(?:v=|/v/|youtu\.be/)([A-Za-z0-9_-]{11})',
        r'(?:embed/)([A-Za-z0-9_-]{11})',
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def fetch_full_content(url: str) -> Dict[str, Any]:
    if not yt_dlp:
        return {"error": "yt-dlp未安装，请执行 pip install yt-dlp"}

    proxy = os.getenv("YOUTUBE_PROXY", "")

    if proxy and _proxy_alive(proxy):
        info = _extract_info(url, {"proxy": proxy})
    elif proxy:
        info = {"error": f"代理 {proxy} 不可用，尝试直连..."}
        info_direct = _extract_info(url, {}, retries=1)
        if "error" not in info_direct:
            info = info_direct
        else:
            info["error"] += f"\n直连也失败。请确认代理正常运行后重试。"
    else:
        info = _extract_info(url, {}, retries=1)
        if "error" in info:
            info["error"] += "\n\n提示：国内访问YouTube需代理。在.env中设置 YOUTUBE_PROXY=http://127.0.0.1:端口号"

    transcript = _get_transcript(info)
    if not transcript:
        transcript = _fallback_text(info)

    return {
        "title": info.get("title", ""),
        "uploader": info.get("uploader", ""),
        "description": info.get("description", ""),
        "thumbnail": info.get("thumbnail", ""),
        "duration": info.get("duration", 0),
        "transcript": transcript,
        "has_subtitle": bool(transcript and "标题:" not in transcript[:50]),
    }


def _get_transcript(info: Dict) -> str:
    subs = info.get("subtitles", {}) or {}
    auto_caps = info.get("automatic_captions", {}) or {}
    for lang in ["zh-Hans", "zh-CN", "zh-TW", "zh-Hant", "en"]:
        candidates = []
        if lang in subs and subs[lang]:
            candidates = subs[lang]
        elif lang in auto_caps and auto_caps[lang]:
            candidates = auto_caps[lang]
        if candidates:
            text = _fetch_subtitle_text(candidates)
            if text:
                return text
    return ""


def _fallback_text(info: Dict) -> str:
    title = info.get("title", "")
    desc = info.get("description", "")
    parts = [f"标题: {title}"]
    if desc:
        parts.append(f"简介: {desc}")
    return "\n\n".join(parts)


def _extract_info(url: str, extra_opts: dict = None, retries: int = 2) -> Dict[str, Any]:
    opts = {
        "quiet": True,
        "no_warn": True,
        "extract_flat": False,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["zh-Hans", "zh-CN", "zh-TW", "en"],
        "skip_download": True,
        "socket_timeout": 10,
        "retries": retries,
    }
    if extra_opts:
        opts.update(extra_opts)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(url, download=False)
    except Exception as e:
        return {"error": str(e)}


def _fetch_subtitle_text(sub_list: list) -> str:
    for sub in sub_list:
        url = sub.get("url", "")
        if not url:
            continue
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
                try:
                    raw = gzip.decompress(raw)
                except:
                    pass
                content = raw.decode("utf-8", errors="replace")
                lines = _parse_srt_like(content)
                if lines:
                    return "\n".join(lines)
        except Exception:
            continue
    return ""


def _parse_srt_like(text: str) -> list:
    lines = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.match(r"^\d+$", line):
            continue
        if "-->" in line or re.match(r"^\d{2}:\d{2}", line):
            continue
        line = re.sub(r"<[^>]+>", "", line).strip()
        if line:
            lines.append(line)
    return lines