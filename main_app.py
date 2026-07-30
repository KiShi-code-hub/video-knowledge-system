import asyncio
import hashlib
import time

import streamlit as st

from app.core import config
from app.storage.knowledge_storage import StorageService, save_markdown_output
from app.agents.analysis_agent import VideoAnalysisOrchestrator
from services.bilibili import fetch_full_content as fetch_bilibili, detect_platform
from services.youtube import fetch_full_content as fetch_youtube

st.set_page_config(
    page_title="视频知识库",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "storage" not in st.session_state:
    st.session_state.storage = StorageService()
if "page" not in st.session_state:
    st.session_state.page = "list"
if "analyzing" not in st.session_state:
    st.session_state.analyzing = False

storage = st.session_state.storage


def go_list():
    st.session_state.page = "list"
    st.rerun()


def go_detail(video_id: str):
    st.session_state.current_video = video_id
    st.session_state.page = "detail"
    st.rerun()


def add_and_analyze(url: str):
    if not url.strip():
        st.error("请输入视频链接")
        return

    platform = detect_platform(url)
    if platform not in ("bilibili", "youtube"):
        st.error("暂不支持该平台")
        return

    video_id = hashlib.md5(url.encode()).hexdigest()[:12]
    video_dir = config.VIDEOS_DIR / video_id
    video_dir.mkdir(parents=True, exist_ok=True)

    with st.spinner("正在获取视频信息..."):
        try:
            if platform == "bilibili":
                result = fetch_bilibili(url)
            elif platform == "youtube":
                result = fetch_youtube(url)

            if "error" in result:
                st.error(result["error"])
                return

            video_data = {
                "video_id": video_id,
                "url": url,
                "platform": platform,
                "title": result.get("title", ""),
                "uploader": result.get("uploader", ""),
                "description": result.get("description", ""),
                "thumbnail": result.get("thumbnail", ""),
                "duration": result.get("duration", 0),
                "tags": [],
            }
            storage.save_video(video_data)

            transcript = result.get("transcript", "")
            has_sub = result.get("has_subtitle", False)

            if has_sub:
                st.success("✅ 已获取字幕")
            else:
                st.warning("⚠️ 无字幕，将下载音频并用Whisper转写...")

        except Exception as e:
            st.error(f"获取视频失败: {str(e)}")
            return

    if not has_sub:
        try:
            from services.bilibili import download_bilibili_audio, extract_audio_from_video, transcribe_with_whisper

            with st.spinner("📥 正在下载音频..."):
                audio_file = str(video_dir / "audio.mp3")
                success = download_bilibili_audio(url, audio_file)

                if not success:
                    alt_audio = str(video_dir / "audio.m4a")
                    if os.path.exists(alt_audio):
                        success = os.path.getsize(alt_audio) > 0

            if success:
                actual_audio = audio_file
                if not os.path.exists(audio_file):
                    for f in video_dir.glob("audio.*"):
                        if f.suffix in [".m4a", ".mp3", ".wav"]:
                            if f.suffix != ".mp3":
                                with st.spinner("🔄 正在转换音频格式..."):
                                    extract_audio_from_video(str(f), audio_file)
                                    actual_audio = audio_file
                            else:
                                actual_audio = str(f)
                            break

                if os.path.exists(actual_audio) and os.path.getsize(actual_audio) > 0:
                    with st.spinner("🎙️ 正在Whisper语音转写（约需1-3分钟）..."):
                        whisper_text = asyncio.run(asyncio.get_event_loop().run_in_executor(
                            None, transcribe_with_whisper, actual_audio
                        ))
                        if whisper_text:
                            transcript = whisper_text
                            st.success(f"✅ Whisper转写完成（{len(transcript)}字）")
                        else:
                            st.warning("⚠️ Whisper转写失败，使用标题+简介分析")
                else:
                    st.warning("⚠️ 音频下载失败，使用标题+简介分析")
            else:
                st.warning("⚠️ 音频下载失败，使用标题+简介分析")
        except Exception as e:
            st.warning(f"⚠️ Whisper转写出错: {e}")

    if config.ENABLE_VISION:
        try:
            with st.spinner("🖼️ 正在视觉分析（抽帧+GPT-4o）..."):
                vision_text = asyncio.run(_vision_analyze(url, video_dir))
                if vision_text and "失败" not in vision_text:
                    transcript = f"{transcript}\n\n[视觉分析]\n{vision_text}"
                    st.success("✅ 视觉分析完成")
        except Exception as e:
            st.warning(f"⚠️ 视觉分析跳过: {e}")

    if transcript:
        (config.TRANSCRIPTS_DIR / f"{video_id}.txt").write_text(transcript, encoding="utf-8")

    with st.spinner("AI正在分析，请稍候..."):
        try:
            orchestrator = VideoAnalysisOrchestrator()
            metadata = {
                "video_id": video_id,
                "title": result.get("title", ""),
                "uploader": result.get("uploader", ""),
            }
            analysis = asyncio.run(orchestrator.analyze_video(transcript, metadata))
            storage.save_analysis_results(video_id, analysis)

            video_info = storage.get_video(video_id)
            analyses = storage.get_video_analyses(video_id)
            save_markdown_output(video_id, video_info, analyses)

            st.success("✅ 分析完成！")
            st.balloons()
            time.sleep(1)
            go_detail(video_id)

        except Exception as e:
            st.error(f"AI分析失败: {str(e)}")


async def _vision_analyze(url: str, video_dir: Path) -> str:
    """下载视频 + 视觉分析（抽帧+GPT-4o）"""
    import base64
    import subprocess
    import tempfile

    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except:
        return ""

    video_file = None
    for ext in [".mp4", ".flv", ".mkv"]:
        for f in video_dir.glob(f"*{ext}"):
            if f.stat().st_size > 10000:
                video_file = str(f)
                break
    if not video_file:
        if not video_dir.exists():
            return ""
        for f in video_dir.glob("*"):
            if f.suffix in [".mp4", ".flv", ".mkv"]:
                video_file = str(f)
                break
    if not video_file:
        try:
            from services.bilibili import download_bilibili_audio
            import yt_dlp
            ydl_opts = {
                "format": "best[height<=720]",
                "outtmpl": str(video_dir / "%(title)s.%(ext)s"),
                "quiet": True,
                "no_warn": True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            for f in video_dir.glob("*"):
                if f.suffix in [".mp4", ".flv"]:
                    video_file = str(f)
                    break
        except:
            return ""

    if not video_file:
        return ""

    frames_b64 = []
    with tempfile.TemporaryDirectory() as tmpdir:
        out_pattern = str(Path(tmpdir) / "frame_%03d.jpg")
        cmd = [ffmpeg, "-y", "-i", video_file, "-vf", "fps=1/30", "-q:v", "5", "-frames:v", "15", out_pattern]
        try:
            subprocess.run(cmd, capture_output=True, timeout=120)
        except:
            return ""

        for img in sorted(Path(tmpdir).glob("frame_*.jpg"))[:10]:
            with open(img, "rb") as f:
                frames_b64.append(base64.b64encode(f.read()).decode())

    if not frames_b64:
        return ""

    try:
        import openai
    except:
        return ""

    api_key = os.getenv("VISION_API_KEY", "")
    if not api_key:
        return ""

    client = openai.OpenAI(
        api_key=api_key,
        base_url=os.getenv("VISION_BASE_URL", "https://api.openai.com/v1"),
    )
    model = os.getenv("VISION_MODEL", "gpt-4o")

    content = [{
        "type": "text",
        "text": "请分析以下视频截图，描述：1) 画面中的关键场景和视觉元素；2) 出现的图表、文字或数据；3) 人物、环境、情绪氛围。用中文回答，控制在500字以内。"
    }]
    for frame in frames_b64:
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
        return f"[视觉分析API错误: {e}]"

def delete_video(video_id: str):
    storage.delete_video(video_id)
    md_file = config.OUTPUTS_DIR / f"{video_id}.md"
    if md_file.exists():
        md_file.unlink()
    txt_file = config.TRANSCRIPTS_DIR / f"{video_id}.txt"
    if txt_file.exists():
        txt_file.unlink()
    st.rerun()


def format_duration(seconds: int) -> str:
    if not seconds:
        return ""
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def show_list_page():
    st.title("🎬 视频知识库")
    st.caption("深度理解视频内涵，整理十大精华")

    with st.container(border=True):
        col1, col2 = st.columns([5, 1])
        with col1:
            url_input = st.text_input("视频链接", placeholder="粘贴B站/YouTube视频链接", label_visibility="collapsed")
        with col2:
            if st.button("🚀 添加并分析", use_container_width=True, type="primary"):
                add_and_analyze(url_input)

    with st.sidebar:
        st.header("🔍 筛选")
        platform_filter = st.multiselect("平台", ["bilibili", "youtube"], default=[])
        search_keyword = st.text_input("搜索标题", placeholder="输入关键词")

    videos = storage.list_videos(100)
    if platform_filter:
        videos = [v for v in videos if v.get("platform") in platform_filter]
    if search_keyword:
        videos = [v for v in videos if search_keyword.lower() in v.get("title", "").lower()]

    st.divider()
    st.subheader(f"📚 已分析视频 ({len(videos)})")

    if not videos:
        st.info("暂无视频，请添加第一个视频链接开始分析")
        return

    for v in videos:
        vid = v.get("video_id", "")
        with st.container(border=True):
            c1, c2, c3 = st.columns([6, 2, 2])
            with c1:
                st.markdown(f"**{v.get('title', '未命名')}**")
                st.caption(f"🏷️ {v.get('platform', '')} · 👤 {v.get('uploader', '')}")
            with c2:
                if st.button("📖 查看", key=f"view_{vid}", use_container_width=True):
                    go_detail(vid)
            with c3:
                col_del, col_md = st.columns(2)
                with col_del:
                    if st.button("🗑️", key=f"del_{vid}", help="删除"):
                        delete_video(vid)
                with col_md:
                    md_path = config.OUTPUTS_DIR / f"{vid}.md"
                    if md_path.exists():
                        st.download_button(
                            "📄", data=md_path.read_text(encoding="utf-8"),
                            file_name=f"{vid}.md", mime="text/markdown",
                            key=f"md_{vid}", help="下载Markdown"
                        )


def show_detail_page(video_id: str):
    video_info = storage.get_video(video_id)
    analyses = storage.get_video_analyses(video_id)

    if not video_info:
        st.error("视频未找到")
        if st.button("← 返回列表"):
            go_list()
        return

    col_title, col_btn = st.columns([8, 2])
    with col_title:
        st.title(video_info.get("title", ""))
    with col_btn:
        if st.button("← 返回列表"):
            go_list()

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("平台", video_info.get("platform", ""))
        c2.metric("作者", video_info.get("uploader", ""))
        dur = format_duration(video_info.get("duration", 0))
        c3.metric("时长", dur)
        c4.metric("添加时间", video_info.get("created_at", "")[:10])

    st.divider()
    st.subheader("🔍 十大问题分析")

    for analysis in sorted(analyses, key=lambda x: x.get("question_num", 0)):
        q_num = analysis.get("question_num")
        q_text = analysis.get("question", "")
        answer = analysis.get("answer", "")

        with st.expander(f"问题{q_num}: {q_text}", expanded=(q_num == 1)):
            st.markdown(answer)


if st.session_state.page == "detail":
    show_detail_page(st.session_state.get("current_video", ""))
else:
    show_list_page()