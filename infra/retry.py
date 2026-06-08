# infra/retry.py - 重试与超时装饰器
import time
import functools
from infra.logger import get_logger

log = get_logger("retry")


def retry_with_timeout(max_retries: int = 3, timeout: int = 60,backoff: float = 2.0,
                       exceptions: tuple = (Exception,)):
    """
    重试装饰器：支持最大重试次数、超时、指数退避
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            delay = 1.0
            last_error = None

            for attempt in range(1, max_retries + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    log.warning(
                        "调用 %s 失败 (%d/%d): %s",
                        fn.__name__, attempt, max_retries, e
                    )
                    if attempt < max_retries:
                        sleep_time = min(delay, timeout / max_retries)
                        log.info("等待 %.1f 秒后重试...", sleep_time)
                        time.sleep(sleep_time)
                        delay *= backoff

            log.error("调用 %s 已达最大重试次数 %d，放弃", fn.__name__, max_retries)
            raise last_error

        return wrapper
    return decorator