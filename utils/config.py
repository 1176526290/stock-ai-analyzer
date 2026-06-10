"""配置管理模块 - 读取环境变量"""

import os
from dotenv import load_dotenv

load_dotenv(encoding="utf-8")


def get_deepseek_api_key() -> str:
    """获取DeepSeek API Key"""
    api_key = os.getenv("DEEPSEEK_API_KEY", "")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY 未设置，请在 .env 文件中配置")
    return api_key


def get_deepseek_model() -> str:
    """获取DeepSeek模型名称"""
    return os.getenv("DEEPSEEK_MODEL", "deepseek-chat")


def get_app_name() -> str:
    """获取应用名称"""
    return os.getenv("APP_NAME", "股票AI技术分析工具")


def get_app_version() -> str:
    """获取应用版本号"""
    return os.getenv("APP_VERSION", "1.0.0")


def get_db_path() -> str:
    """获取数据库路径"""
    return os.getenv("DB_PATH", "analysis_records.db")
