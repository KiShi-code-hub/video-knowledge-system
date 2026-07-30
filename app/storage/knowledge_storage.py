from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import json
import uuid

from sqlalchemy import create_engine, Column, String, DateTime, Text, JSON, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.core import config

Base = declarative_base()


class VideoRecord(Base):
    __tablename__ = "videos"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    video_id = Column(String(36), unique=True, nullable=False)
    url = Column(String(500), nullable=False)
    title = Column(String(500))
    platform = Column(String(50))
    uploader = Column(String(200))
    upload_date = Column(String(50))
    duration = Column(Integer)
    thumbnail = Column(String(500))
    tags = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class AnalysisRecord(Base):
    __tablename__ = "analyses"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    video_id = Column(String(36), nullable=False)
    question_num = Column(Integer, nullable=False)
    question = Column(String(500))
    answer = Column(Text)
    extra_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)


class StorageService:
    def __init__(self):
        self.engine = create_engine(f"sqlite:///{config.DATABASE_PATH}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def save_video(self, video_data: Dict[str, Any]) -> str:
        """Save video metadata"""
        session = self.Session()
        try:
            video_id = video_data.get("video_id")
            existing = session.query(VideoRecord).filter_by(video_id=video_id).first()
            if existing:
                existing.url = video_data.get("url")
                existing.title = video_data.get("title")
                existing.platform = video_data.get("platform")
                existing.uploader = video_data.get("uploader")
                existing.upload_date = video_data.get("upload_date")
                existing.duration = video_data.get("duration")
                existing.thumbnail = video_data.get("thumbnail")
                existing.tags = video_data.get("tags", [])
            else:
                record = VideoRecord(
                    video_id=video_id,
                    url=video_data.get("url"),
                    title=video_data.get("title"),
                    platform=video_data.get("platform"),
                    uploader=video_data.get("uploader"),
                    upload_date=video_data.get("upload_date"),
                    duration=video_data.get("duration"),
                    thumbnail=video_data.get("thumbnail"),
                    tags=video_data.get("tags", [])
                )
                session.add(record)
            session.commit()
            return video_id
        finally:
            session.close()

    def save_analysis_results(self, video_id: str, analysis: Dict[str, Any]) -> List[str]:
        """Save analysis results"""
        session = self.Session()
        ids = []
        try:
            for q_num, result in analysis.get("analysis", {}).items():
                record = AnalysisRecord(
                    video_id=video_id,
                    question_num=q_num,
                    question=result.get("question"),
                    answer=result.get("answer"),
                    extra_data= {"title": analysis.get("title")}
                )
                session.add(record)
                session.flush()
                ids.append(record.id)
            session.commit()
            return ids
        finally:
            session.close()

    def get_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get video by ID"""
        session = self.Session()
        try:
            record = session.query(VideoRecord).filter_by(video_id=video_id).first()
            if record:
                return {
                    "id": record.id,
                    "video_id": record.video_id,
                    "url": record.url,
                    "title": record.title,
                    "platform": record.platform,
                    "uploader": record.uploader,
                    "upload_date": record.upload_date,
                    "duration": record.duration,
                    "thumbnail": record.thumbnail,
                    "tags": record.tags,
                    "created_at": record.created_at.isoformat() if record.created_at else None
                }
            return None
        finally:
            session.close()

    def get_video_analyses(self, video_id: str) -> List[Dict[str, Any]]:
        """Get all analyses for a video"""
        session = self.Session()
        try:
            records = session.query(AnalysisRecord).filter_by(video_id=video_id).all()
            return [
                {
                    "question_num": r.question_num,
                    "question": r.question,
                    "answer": r.answer
                }
                for r in records
            ]
        finally:
            session.close()

    def list_videos(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List all videos"""
        session = self.Session()
        try:
            records = session.query(VideoRecord).order_by(
                VideoRecord.created_at.desc()
            ).offset(offset).limit(limit).all()
            return [
                {
                    "video_id": r.video_id,
                    "url": r.url,
                    "title": r.title,
                    "platform": r.platform,
                    "uploader": r.uploader,
                    "created_at": r.created_at.isoformat() if r.created_at else None
                }
                for r in records
            ]
        finally:
            session.close()

    def delete_video(self, video_id: str) -> bool:
        """Delete video and its analyses"""
        session = self.Session()
        try:
            session.query(AnalysisRecord).filter_by(video_id=video_id).delete()
            session.query(VideoRecord).filter_by(video_id=video_id).delete()
            session.commit()
            return True
        except:
            session.rollback()
            return False
        finally:
            session.close()


def generate_markdown(video_id: str, video_info: Dict[str, Any], analyses: List[Dict[str, Any]]) -> str:
    """Generate Markdown output from analyses"""
    title = video_info.get("title", "Untitled")
    url = video_info.get("url", "")
    uploader = video_info.get("uploader", "Unknown")
    platform = video_info.get("platform", "Unknown")
    
    md = f"""# {title}

> 视频来源：[{platform}]({url}) | 作者：{uploader}

---

## 📋 视频信息

- **标题**：{title}
- **作者**：{uploader}
- **平台**：{platform}
- **链接**：[查看原视频]({url})

---

## 🔍 深度分析（十个问题）

"""
    
    for analysis in sorted(analyses, key=lambda x: x.get("question_num", 0)):
        q_num = analysis.get("question_num")
        q_text = analysis.get("question", "")
        answer = analysis.get("answer", "")
        
        md += f"""### 问题{q_num}：{q_text}

{answer}

---

"""
    
    md += f"""
## 📊 标签

{', '.join(video_info.get('tags', []) or ['未分类'])}

---

*本文由Video Knowledge Base自动生成*
"""
    return md


def save_markdown_output(video_id: str, video_info: Dict[str, Any], analyses: List[Dict[str, Any]]) -> str:
    """Save analysis results as Markdown file"""
    md = generate_markdown(video_id, video_info, analyses)
    output_path = config.OUTPUTS_DIR / f"{video_id}.md"
    output_path.write_text(md, encoding="utf-8")
    return str(output_path)