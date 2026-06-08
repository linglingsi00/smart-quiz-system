# infra/async_worker.py - PyQt异步任务封装
from PyQt5.QtCore import QObject, QThread, pyqtSignal
from typing import Callable, Any, Optional
from infra.logger import get_logger

log = get_logger("async_worker")


class TaskWorker(QObject):
    """后台任务工作者"""
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn: Callable, args: tuple = (), kwargs: dict = None):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs or {}

    def run(self):
        try:
            self.kwargs["progress_cb"] = lambda p, m="": self.progress.emit(p, m)
            result = self.fn(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            log.exception("后台任务异常: %s", e)
            self.failed.emit(str(e))


def run_in_thread(parent, fn: Callable, on_done: Callable,
                  on_fail: Optional[Callable] = None,
                  on_progress: Optional[Callable] = None,
                  args: tuple = (), kwargs: dict = None):
    """
    在后台线程中执行函数，不阻塞UI

    用法:run_in_thread(
            self,
            import_service.import_file,
            on_done=self.handle_result,
            on_fail=self.handle_error,
            on_progress=self.update_progress,
            kwargs={"filepath": path}
        )
    """
    kwargs = kwargs or {}
    thread = QThread(parent)
    worker = TaskWorker(fn, args, kwargs)
    worker.moveToThread(thread)

    thread.started.connect(worker.run)
    worker.finished.connect(lambda r: (on_done(r), thread.quit()))

    if on_fail:
        worker.failed.connect(lambda e: (on_fail(e), thread.quit()))
    else:
        worker.failed.connect(lambda e: (log.error("未处理的任务错误: %s", e), thread.quit()))

    if on_progress:
        worker.progress.connect(on_progress)

    thread.finished.connect(worker.deleteLater)
    thread.finished.connect(thread.deleteLater)

    # 防止被GC回收
    if not hasattr(parent, '_bg_threads'):
        parent._bg_threads = []
    parent._bg_threads.append(thread)

    thread.start()
    return thread