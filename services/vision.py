import os
import tempfile
import subprocess
import base64
from pathlib import Path
from typing import Dict, Any, List, Optional

import imageio_ffmpeg


def _get_ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def enable_vision() -> bool:
    return os.getenv("ENABLE_VISION", "false").lower() == "true"


def _split_audio_and_frame_only(video_path: str) -> List[str]:
    """Extract key frames from video. Returns list of base64 images."""
    base = "https://api.deepseek.com"
    key = os.getenv("DEEPSEEK_API_KEY", "")

    frames = []
    with tempfile.TemporaryDirectory() as tmpdir:
        ffmpeg = _get_ffmpeg()
        out_pattern = os.path.join(tmpdir, "frame_%03d.jpg")

        cmd = [
            ffmpeg, "-y", "-i", video_path,
            "-vf", "fps=1/30",
            "-q:v", "5",
            "-frames:v", "20",
            out_pattern
        ]
        try:
            subprocess.run(cmd, capture_output=True, timeout=120, check=True)
        except Exception as e:
            print(f"[Vision] 抽帧失败: {e}")
            return []

        for f in sorted(Path(tmpdir).glob("frame_*.jpg")):
            with open(f, "rb") as img:
                frames.append(base64.b64encode(img.read()).decode())

    return frames


async def analyze_visual(video_path: str) -> str:
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _analyze_visual_sync, video_path)


def _analyze_visual_sync(video_path: str) -> str:
    if not enable_vision():
        return ""

    base_url = os.getenv("VISION_BASE_URL", "https://api.openai.com/v1")
    api_key = os.getenv("VISION_API_KEY", "")
    model = os.getenv("VISION_MODEL", "gpt-4o")

    if not api_key:
        return ""

    frames = _split_audio_and_frame_only(video_path)
    if not frames:
        return ""

    try:
        import openai
    except ImportError:
        return ""

    client = openai.OpenAI(api_key=api_key, base_url=base_url)

    content = [{
        "type": "text",
        "text": "请分析以下视频截图，描述：1) 画面中的关键场景和视觉元素；2) 出现的图表、文字或数据；3) 人物、环境、情绪氛围。用中文回答，控制在500字以内。"
    }]

    for frame in frames[:10]:
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{frame}"}
        })

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": content}],
            max_tokens=1000,
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"[视觉分析失败: {e}]"