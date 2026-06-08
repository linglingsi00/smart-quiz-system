# core/exceptions.py - 自定义异常体系

class QBankBaseError(Exception):
    """题库系统基础异常"""
    pass


class FileSecurityError(QBankBaseError):
    """文件安全异常"""
    pass


class FileTooLargeError(QBankBaseError):
    """文件过大异常"""
    pass


class FileFormatError(QBankBaseError):
    """文件格式异常"""
    pass


class OcrEngineUnavailable(QBankBaseError):
    """OCR引擎不可用"""
    pass


class OcrRecognitionError(QBankBaseError):
    """OCR识别失败"""
    pass


class ParseFailedError(QBankBaseError):
    """解析失败"""
    pass


class ApiCallError(QBankBaseError):
    """API调用异常"""
    pass


class DataCorruptedError(QBankBaseError):
    """数据损坏异常"""
    pass