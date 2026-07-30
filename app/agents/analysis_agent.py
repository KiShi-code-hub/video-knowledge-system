import asyncio
from typing import Dict, Any

try:
    import openai
except ImportError:
    openai = None

from app.core import config


class QuestionAgent:
    def __init__(self, q_num: int, q_text: str):
        self.q_num = q_num
        self.q_text = q_text
        self.is_minimax = config.TEXT_BACKEND == "minimax"
        self.client = openai.OpenAI(
            api_key=config.TEXT_API_KEY,
            base_url=config.TEXT_BASE_URL
        ) if openai and config.TEXT_API_KEY else None

    def get_prompt(self, transcript: str, metadata: Dict[str, Any]) -> str:
        meta = f"视频标题: {metadata.get('title', '')}\n作者: {metadata.get('uploader', '')}"
        return f"""你是一个视频内容深度分析专家。请根据以下视频内容，回答指定问题。

{meta}
视频内容:
{transcript[:config.MAX_TRANSCRIPT_LENGTH]}

请回答: {self.q_text}
要求: 深入、有见地、引用视频中的具体内容支持你的观点。长度800-1500字。"""

    async def analyze(self, transcript: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        if not self.client:
            return {"question_num": self.q_num, "question": self.q_text, "answer": "未配置API密钥"}

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        def _call():
            kwargs = {
                "model": config.TEXT_MODEL,
                "messages": [
                    {"role": "system", "content": "你是一个视频内容深度分析专家。请用中文回答，内容深入有见地。"},
                    {"role": "user", "content": self.get_prompt(transcript, metadata)}
                ],
                "temperature": 0.7,
                "max_tokens": 4000,
            }
            if self.is_minimax:
                kwargs["temperature"] = 0.9
                kwargs["extra_body"] = {"reasoning_split": True}
            return self.client.chat.completions.create(**kwargs)

        try:
            resp = await loop.run_in_executor(None, _call)
            answer = resp.choices[0].message.content
        except Exception as e:
            answer = f"分析出错: {str(e)}"

        return {"question_num": self.q_num, "question": self.q_text, "answer": answer}


class VideoAnalysisOrchestrator:
    def __init__(self):
        self.agents = [QuestionAgent(n, t) for n, t in config.TEN_QUESTIONS.items()]

    async def analyze_video(self, transcript: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        tasks = [agent.analyze(transcript, metadata) for agent in self.agents]
        outputs = await asyncio.gather(*tasks, return_exceptions=True)

        results = {}
        for out in outputs:
            if isinstance(out, dict):
                results[out["question_num"]] = out

        return {
            "video_id": metadata.get("video_id", ""),
            "title": metadata.get("title", ""),
            "analysis": results,
        }