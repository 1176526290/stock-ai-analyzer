"""通用辅助函数"""

import hashlib
from datetime import datetime


def generate_indicator_id(name: str, params: dict) -> str:
    """根据指标名称和参数生成唯一ID"""
    raw = f"{name}_{str(sorted(params.items()))}_{datetime.now().timestamp()}"
    return hashlib.md5(raw.encode()).hexdigest()[:8]


def format_number(value: float, decimals: int = 2) -> str:
    """格式化数字为字符串"""
    if value is None or value != value:  # 包含 NaN 检查
        return "--"
    return f"{value:.{decimals}f}"


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """安全除法，避免除零错误"""
    if b == 0 or b is None or b != b:
        return default
    return a / b
