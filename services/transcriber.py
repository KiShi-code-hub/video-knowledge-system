import os
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional

import imageio_ffmpeg


def get_ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def extract_audio(video_path: str, output_path: str) -> bool:
    import subprocess
    ffmpeg = get_ffmpeg()
    cmd = [
        ffmpeg, "-y", "-i", video_path,
        "-vn", "-acodec", "mp3", "-q:a", "2",
        output_path
    ]
    try:
        subprocess.run(cmd, capture_output=True, timeout=300, check=True)
        return os.path.exists(output_path)
    except Exception as e:
        print(f"[Audio] 提取失败: {e}")
        return False


def transcribe_audio(audio_path: str, model_size: str = "base") -> str:
    try:
        import whisper
    except ImportError:
        return ""

    model = whisper.load_model(model_size)
    result = model.transcribe(audio_path, language="zh", verbose=False)
    return result.get("text", "")


async def transcribe_video(video_path: str) -> str:
    import asyncio
    loop = asyncio.get_event_loop()
    
    def _do():
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            audio_path = f.name
        
        if not extract_audio(video_path, audio_path):
            return ""
        
        text = transcribe_audio(audio_path, "base")
        
        try:
            os.unlink(audio_path)
        except:
            pass
        
        return text
    
    return await loop.run_in_executor(None, _do)