# infra/agreement.py - 协议同意状态持久化
import json
import os

# 按你的项目实际配置目录调整
_CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".smart_quiz_system")
_AGREEMENT_FILE = os.path.join(_CONFIG_DIR, "agreement.json")


def has_accepted(version: str) -> bool:
    """是否已同意指定版本的协议。"""
    try:
        with open(_AGREEMENT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("accepted_version") == version
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return False


def save_accepted(version: str) -> None:
    """记录用户已同意的协议版本。"""
    try:
        os.makedirs(_CONFIG_DIR, exist_ok=True)
        with open(_AGREEMENT_FILE, "w", encoding="utf-8") as f:
            json.dump({"accepted_version": version}, f, ensure_ascii=False)
    except OSError:
        # 写入失败不阻断程序，仅下次再次弹出
        pass