# infra/cache.py - 文件级缓存
import os
import json
import hashlib
import time
from typing import Any, Optional
from infra.logger import get_logger

log = get_logger("cache")


class FileCache:
    """以文件SHA256+命名空间作为key，缓存OCR/解析结果"""

    def __init__(self, cache_dir: str = "data/cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _file_hash(self, filepath: str) -> str:
        h = hashlib.sha256()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                h.update(chunk)
        return h.hexdigest()

    def _cache_path(self, filepath: str, namespace: str) -> str:
        key = f"{namespace}_{self._file_hash(filepath)}"
        return os.path.join(self.cache_dir, key + ".json")

    def get(self, filepath: str, namespace: str) -> Optional[Any]:
        try:
            p = self._cache_path(filepath, namespace)
            if os.path.exists(p):
                with open(p, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                log.info("缓存命中: %s [%s]", os.path.basename(filepath), namespace)
                return data
        except Exception as e:
            log.warning("读取缓存失败: %s", e)
        return None

    def set(self, filepath: str, namespace: str, value: Any):
        try:
            p = self._cache_path(filepath, namespace)
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(value, f, ensure_ascii=False, indent=2)
            log.info("缓存写入: %s [%s]", os.path.basename(filepath), namespace)
        except Exception as e:
            log.warning("写入缓存失败: %s", e)

    def invalidate(self, filepath: str, namespace: str):
        try:
            p = self._cache_path(filepath, namespace)
            if os.path.exists(p):
                os.remove(p)
                log.info("缓存已清除: %s [%s]", os.path.basename(filepath), namespace)
        except Exception as e:
            log.warning("清除缓存失败: %s", e)

    def clear_all(self):
        try:
            for f in os.listdir(self.cache_dir):
                fp = os.path.join(self.cache_dir, f)
                if os.path.isfile(fp):
                    os.remove(fp)
            log.info("已清除所有缓存")
        except Exception as e:
            log.warning("清除所有缓存失败: %s", e)


file_cache = FileCache()