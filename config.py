# config.py - 系统配置管理
APP_VERSION = "4.0.0"
import os
import json
import sys

def get_base_dir():
    """获取数据存放的基准目录。
    打包成 exe 后返回 exe 所在目录；开发时返回项目根目录。"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后
        return os.path.dirname(sys.executable)
    # 开发环境
    return os.path.dirname(os.path.abspath(__file__))
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional


class QuestionType(Enum):
    """题型枚举"""
    SINGLE_CHOICE = 1
    MULTIPLE_CHOICE = 2
    TRUE_FALSE = 3
    FILL_BLANK = 4
    ESSAY = 5


# ============================================================
# 双AI配置：
#   多模态模型 -> 图片/PDF识别 + 题目排版（识别与排版合一）
#   搜题模型   -> AI在线搜题/解答
# ============================================================

@dataclass
class MultiModalAIConfig:
    """多模态模型配置（识别 + 排版合一）

    用于：
      - 图片/PDF扫描页的文字识别（多模态图像理解）
      - 将识别/提取出的文本整理为结构化题目（AI排版）
    """
    BASE_URL: str = "https://qianfan.baidubce.com/v2/chat/completions"
    API_KEY: str = ""
    MODEL: str = ""

    DEFAULT_TEMPERATURE: float = 0.1
    DEFAULT_TOP_P: float = 0.7

    # 图片处理参数
    MAX_FILE_SIZE: int = 20 * 1024 * 1024
    IMAGE_QUALITY: int = 90
    IMAGE_MAX_SIZE: tuple = (1200, 1600)

    REQUEST_TIMEOUT: int = 120


@dataclass
class SearchAIConfig:
    """在线搜题模型配置（用于AI搜题/解答）"""
    BASE_URL: str = "https://qianfan.baidubce.com/v2/chat/completions"
    API_KEY: str = ""
    MODEL: str = ""

    DEFAULT_TEMPERATURE: float = 0.11
    DEFAULT_TOP_P: float = 0.55
    REQUEST_TIMEOUT: int = 120


@dataclass
class AppConfig:
    """应用配置"""
    MAX_FILE_SIZE: int = 100 * 1024 * 1024
    SUPPORTED_FORMATS: List[str] = None

    AUTO_JUMP_DELAY: int = 2
    SHOW_EXPLANATION_AUTO: bool = True

    COLORS: Dict[str, str] = None

    def __post_init__(self):
        if self.SUPPORTED_FORMATS is None:
            self.SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg']
        if self.COLORS is None:
            self.COLORS = {
                'correct': '#4CAF50',
                'wrong': '#F44336',
                'favorite': '#FFC107',
                'current': '#2196F3',
                'unanswered': '#9E9E9E',
            }


# 全局配置实例
MULTIMODAL_AI_CONFIG = MultiModalAIConfig()
SEARCH_AI_CONFIG = SearchAIConfig()
APP_CONFIG = AppConfig()

# 配置文件路径
_CONFIG_FILE = os.path.join(get_base_dir(), "data", "ai_config.json")


def save_ai_config():
    """保存AI配置到文件"""
    os.makedirs(os.path.dirname(_CONFIG_FILE), exist_ok=True)
    data = {
        "multimodal_ai": {
            "base_url": MULTIMODAL_AI_CONFIG.BASE_URL,
            "api_key": MULTIMODAL_AI_CONFIG.API_KEY,
            "model": MULTIMODAL_AI_CONFIG.MODEL,
            "temperature": MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE,
            "top_p": MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P,
            "request_timeout": MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT,
        },
        "search_ai": {
            "base_url": SEARCH_AI_CONFIG.BASE_URL,
            "api_key": SEARCH_AI_CONFIG.API_KEY,
            "model": SEARCH_AI_CONFIG.MODEL,
            "temperature": SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE,
            "top_p": SEARCH_AI_CONFIG.DEFAULT_TOP_P,
            "request_timeout": SEARCH_AI_CONFIG.REQUEST_TIMEOUT,
        }
    }
    with open(_CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_ai_config():
    """从文件加载AI配置（兼容旧版 ocr_ai / format_ai 字段）"""
    global MULTIMODAL_AI_CONFIG, SEARCH_AI_CONFIG
    if not os.path.exists(_CONFIG_FILE):
        return

    try:
        with open(_CONFIG_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # ── 新版字段 ──
        if "multimodal_ai" in data:
            mm = data["multimodal_ai"]
            MULTIMODAL_AI_CONFIG.BASE_URL = mm.get("base_url", MULTIMODAL_AI_CONFIG.BASE_URL)
            MULTIMODAL_AI_CONFIG.API_KEY = mm.get("api_key", MULTIMODAL_AI_CONFIG.API_KEY)
            MULTIMODAL_AI_CONFIG.MODEL = mm.get("model", MULTIMODAL_AI_CONFIG.MODEL)
            MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE = mm.get("temperature", MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE)
            MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P = mm.get("top_p", MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P)
            MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT = mm.get("request_timeout", MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT)

        if "search_ai" in data:
            se = data["search_ai"]
            SEARCH_AI_CONFIG.BASE_URL = se.get("base_url", SEARCH_AI_CONFIG.BASE_URL)
            SEARCH_AI_CONFIG.API_KEY = se.get("api_key", SEARCH_AI_CONFIG.API_KEY)
            SEARCH_AI_CONFIG.MODEL = se.get("model", SEARCH_AI_CONFIG.MODEL)
            SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE = se.get("temperature", SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE)
            SEARCH_AI_CONFIG.DEFAULT_TOP_P = se.get("top_p", SEARCH_AI_CONFIG.DEFAULT_TOP_P)
            SEARCH_AI_CONFIG.REQUEST_TIMEOUT = se.get("request_timeout", SEARCH_AI_CONFIG.REQUEST_TIMEOUT)

        # ── 兼容旧版配置文件（ocr_ai -> 多模态, format_ai -> 搜题）──
        if "multimodal_ai" not in data and "ocr_ai" in data:
            ocr = data["ocr_ai"]
            MULTIMODAL_AI_CONFIG.BASE_URL = ocr.get("base_url", MULTIMODAL_AI_CONFIG.BASE_URL)
            MULTIMODAL_AI_CONFIG.API_KEY = ocr.get("api_key", MULTIMODAL_AI_CONFIG.API_KEY)
            MULTIMODAL_AI_CONFIG.MODEL = ocr.get("model", MULTIMODAL_AI_CONFIG.MODEL)
            MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT = ocr.get("request_timeout", MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT)

        if "search_ai" not in data and "format_ai" in data:
            fmt = data["format_ai"]
            SEARCH_AI_CONFIG.BASE_URL = fmt.get("base_url", SEARCH_AI_CONFIG.BASE_URL)
            SEARCH_AI_CONFIG.API_KEY = fmt.get("api_key", SEARCH_AI_CONFIG.API_KEY)
            SEARCH_AI_CONFIG.MODEL = fmt.get("model", SEARCH_AI_CONFIG.MODEL)
            SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE = fmt.get("temperature", SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE)
            SEARCH_AI_CONFIG.DEFAULT_TOP_P = fmt.get("top_p", SEARCH_AI_CONFIG.DEFAULT_TOP_P)
            SEARCH_AI_CONFIG.REQUEST_TIMEOUT = fmt.get("request_timeout", SEARCH_AI_CONFIG.REQUEST_TIMEOUT)
    except Exception:
        pass


# 启动时自动加载
load_ai_config()