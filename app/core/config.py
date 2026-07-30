import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"
VIDEOS_DIR = DATA_DIR / "videos"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
OUTPUTS_DIR = DATA_DIR / "outputs"
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "knowledge.db"

for d in [DATA_DIR, VIDEOS_DIR, TRANSCRIPTS_DIR, OUTPUTS_DIR, DATABASE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

TEXT_BACKEND = os.getenv("TEXT_BACKEND", "deepseek")

if TEXT_BACKEND == "minimax":
    TEXT_API_KEY = os.getenv("MINIMAX_API_KEY", "")
    TEXT_BASE_URL = os.getenv("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")
    TEXT_MODEL = os.getenv("MINIMAX_MODEL", "MiniMax-M2.7")
else:
    TEXT_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    TEXT_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    TEXT_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro")

DEEPSEEK_API_KEY = TEXT_API_KEY
DEEPSEEK_BASE_URL = TEXT_BASE_URL
DEEPSEEK_MODEL = TEXT_MODEL

ENABLE_VISION = os.getenv("ENABLE_VISION", "false").lower() == "true"
VISION_API_KEY = os.getenv("VISION_API_KEY", "")
VISION_BASE_URL = os.getenv("VISION_BASE_URL", "https://api.openai.com/v1")
VISION_MODEL = os.getenv("VISION_MODEL", "gpt-4o")

MAX_TRANSCRIPT_LENGTH = 50000

TEN_QUESTIONS = {
    1: "这个视频的作者想回答的核心问题是什么？",
    2: "关于这个问题，前人回答到了什么程度？",
    3: "这位作者给出了什么样独特的、全新的答案？",
    4: "作者用了哪些全新的素材和案例方法？",
    5: "相同时代、相同主题的其他书或流媒体提出了哪些不同观点？",
    6: "这个视频的结论被质疑过吗？它有什么局限性？",
    7: "作者在这个视频中提出了哪些待解决的新问题和新方向？",
    8: "这个视频的内容能给外行带来什么样的跨界启发？",
    9: "整个视频里最有启发的一个故事和案例是什么？",
    10: "看完视频后，需要记住或者落实的一个行动建议是什么？"
}