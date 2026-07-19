# infra/cancellation.py - 线程安全的取消令牌
import threading


class CancelledError(Exception):
    """导入被用户取消"""
    pass


class CancelToken:
    def __init__(self):
        self._event = threading.Event()

    def cancel(self):
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def check(self):
        """在可中断点调用，已取消则抛异常立即跳出"""
        if self._event.is_set():
            raise CancelledError("用户取消导入")