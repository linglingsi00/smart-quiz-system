# infra/security.py - 文件安全校验
import os
import mimetypes
from core.exceptions import FileSecurityError, FileTooLargeError, FileFormatError
from infra.logger import get_logger

log = get_logger("security")

ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg', '.bmp', '.tiff'}

DANGEROUS_EXTENSIONS = {'.exe', '.bat', '.sh', '.js', '.vbs', '.dll', '.scr',
                        '.cmd', '.ps1', '.msi', '.com', '.pif'}

# 文件头魔数
MAGIC_NUMBERS = {
    '.pdf': b'%PDF',
    '.png': b'\x89PNG',
    '.jpg': b'\xff\xd8\xff',
    '.jpeg': b'\xff\xd8\xff',
    '.docx': b'PK',
}


def validate_upload(filepath: str, max_size: int = 100 * 1024 * 1024):
    """上传前安全校验"""
    log.info("安全校验: %s", filepath)

    if not os.path.exists(filepath):
        raise FileSecurityError(f"文件不存在: {filepath}")

    # 大小检查
    size = os.path.getsize(filepath)
    if size > max_size:
        raise FileTooLargeError(
            f"文件大小 {size // 1024 // 1024}MB 超过限制 {max_size // 1024 // 1024}MB"
        )
    if size == 0:
        raise FileSecurityError("文件为空")

    # 扩展名检查
    ext = os.path.splitext(filepath)[1].lower()
    if ext in DANGEROUS_EXTENSIONS:
        raise FileSecurityError(f"危险文件类型: {ext}")
    if ext not in ALLOWED_EXTENSIONS:
        raise FileFormatError(
            f"不支持的文件格式: {ext}，支持: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    # 魔数校验
    if ext in MAGIC_NUMBERS:
        with open(filepath, 'rb') as f:
            head = f.read(16)
        expected = MAGIC_NUMBERS[ext]
        if not head.startswith(expected):
            raise FileSecurityError(
                f"文件头部异常，扩展名为 {ext} 但内容不匹配，疑似伪造"
            )

    log.info("安全校验通过: %s (%.1f KB)", os.path.basename(filepath), size / 1024)