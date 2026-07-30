import os
import re
import json
import gzip
import urllib.request
import shutil
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional

import imageio_ffmpeg


def _ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def extract_bv(url: str) -> Optional[str]:
    m = re.search(r'([Bb][Vv][A-Za-z0-9]+)', url)
    if m:
        return m.group(1)
    m = re.search(r'/video/([A-Za-z0-9]+)', url)
    return m.group(1) if m else None


def detect_platform(url: str) -> str:
    u = url.lower()
    if "bilibili.com" in u or "b23.tv" in u:
        return "bilibili"
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    return "unknown"


def _api_get(api_url: str, referer: str = "https://www.bilibili.com") -> Dict[str, Any]:
    req = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": referer,
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_video_info(bvid: str) -> Dict[str, Any]:
    try:
        data = _api_get(
            f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
        )
        if data.get("code") == 0 and data.get("data"):
            d = data["data"]
            return {
                "title": d.get("title", ""),
                "uploader": d.get("owner", {}).get("name", ""),
                "duration": d.get("duration", 0),
                "thumbnail": d.get("pic", ""),
                "description": d.get("desc", ""),
                "cid": d.get("cid"),
                "aid": d.get("aid"),
                "bvid": bvid,
                "tags": d.get("tag", ""),
                "upload_date": d.get("pubdate", 0),
            }
        return {"error": data.get("message", "获取视频信息失败")}
    except Exception as e:
        return {"error": str(e)}


def fetch_subtitle(aid: int, cid: int) -> str:
    try:
        data = _api_get(
            f"https://api.bilibili.com/x/web_interface/subtitle?avid={aid}&cid={cid}"
        )
        if data.get("code") != 0:
            return ""
        subtitle_list = data.get("data", {}).get("subtitles", [])
        if not subtitle_list:
            return ""
        sub_url = subtitle_list[0].get("subtitle_url", "")
        if not sub_url:
            return ""
        req = urllib.request.Request(
            sub_url,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Referer": "https://www.bilibili.com",
            }
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
            try:
                raw = gzip.decompress(raw)
            except:
                pass
            sub_data = json.loads(raw.decode("utf-8"))
            lines = [item.get("content", "") for item in sub_data.get("body", [])]
            return "\n".join(lines)
    except Exception as e:
        print(f"[B站字幕] 获取失败: {e}")
        return ""


def fetch_full_content(url: str, enable_whisper: bool = True) -> Dict[str, Any]:
    bvid = extract_bv(url)
    if not bvid:
        return {"error": "无法解析BV号"}

    info = fetch_video_info(bvid)
    if "error" in info:
        return info

    transcript = ""
    aid = info.get("aid")
    cid = info.get("cid")
    if aid and cid:
        transcript = fetch_subtitle(aid, cid)

    has_subtitle = bool(transcript)

    if not transcript:
        desc = info.get("description", "")
        tags = info.get("tags", "")
        parts = [f"标题: {info['title']}"]
        if desc:
            parts.append(f"简介: {desc}")
        if tags:
            parts.append(f"标签: {tags}")
        transcript = "\n\n".join(parts)

    return {
        "title": info["title"],
        "uploader": info["uploader"],
        "description": info.get("description", ""),
        "thumbnail": info.get("thumbnail", ""),
        "duration": info["duration"],
        "bvid": bvid,
        "transcript": transcript,
        "has_subtitle": has_subtitle,
        "aid": info.get("aid"),
        "cid": info.get("cid"),
    }


def download_bilibili_audio(url: str, output_path: str) -> bool:
    try:
        import yt_dlp
    except ImportError:
        return False

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path.replace(".mp3", ".%(ext)s"),
        "quiet": True,
        "no_warn": True,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.bilibili.com",
        },
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        return os.path.exists(output_path) or os.path.exists(output_path.replace(".mp3", ".m4a"))
    except Exception as e:
        print(f"[B站下载] 失败: {e}")
        return False


def extract_audio_from_video(input_path: str, output_path: str) -> bool:
    ffmpeg = _ffmpeg()
    cmd = [
        ffmpeg, "-y", "-i", input_path,
        "-vn", "-acodec", "mp3", "-q:a", "2", output_path
    ]
    try:
        subprocess.run(cmd, capture_output=True, timeout=300, check=True)
        return os.path.exists(output_path)
    except Exception as e:
        print(f"[音频提取] 失败: {e}")
        return False


def transcribe_with_whisper(audio_path: str) -> str:
    try:
        import whisper
    except ImportError:
        return ""

    model = whisper.load_model("base")
    result = model.transcribe(audio_path, language="zh", verbose=False)
    return result.get("text", "")