"""数据模块

标准数据格式常量
"""
# 六列标准字段
REQUIRED_COLUMNS = ["日期", "开盘", "收盘", "最高", "最低", "成交量"]

# AI 预处理模块
from data.data_preprocessor import DataPreprocessor
from data.preprocessor_sandbox import PreprocessorSandbox, ExecutionError
from data.preprocessor_prompts import (
    SYSTEM_PROMPT as PREPROCESSOR_SYSTEM_PROMPT,
    build_user_prompt as build_preprocessor_prompt,
    PREPROCESS_STATUS_MESSAGES,
)
