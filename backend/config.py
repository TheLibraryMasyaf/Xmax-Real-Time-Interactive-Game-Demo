"""游戏全局配置"""
import os
from pathlib import Path

# 项目根目录（backend/ 的上一级）
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_key(env_name: str, key_file: str) -> str:
    """优先读取环境变量，其次读取本地 API Key 文件（Key 文件不提交到 Git）。"""
    value = os.getenv(env_name, "").strip()
    if value:
        return value
    key_path = PROJECT_ROOT / key_file
    if key_path.exists():
        return key_path.read_text(encoding="utf-8").strip()
    return ""


# Xmax API - 实时视频生成
XMAX_PERMANENT_API_KEY = _load_key("XMAX_API_KEY", "API_KEY_XMAX.txt")
XMAX_API_BASE = "https://api.xmaxai.com/open/api/v1"

# DeepSeek API - 智能对话 LLM
DEEPSEEK_API_KEY = _load_key("DEEPSEEK_API_KEY", "API_KEY_LLM.txt")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"

# 临时密钥配置
TEMP_KEY_EXPIRE_SECONDS = 3600  # 1 小时
TEMP_KEY_POINTS_LIMIT = 3000

# 服务器
HOST = "0.0.0.0"
PORT = 5050
DEBUG = True

# 游戏配置
MAX_DIALOGUE_HISTORY = 40  # 保留最近 N 条消息（每轮对话约 2 条）
DRAMA_BEATS_MAX = 15       # 每局最大节拍数
SESSION_TTL_SECONDS = 30 * 60  # 会话空闲超时（秒），超时自动清理
