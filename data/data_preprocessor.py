"""AI 数据预处理智能体

作为 data_loader.py 和 data_validator.py 之间的独立处理层。
当自动映射不足以处理数据时，由 DeepSeek AI 全权分析数据格式并生成转换方案。
"""

import json
import hashlib
import streamlit as st
import pandas as pd
from data.data_validator import validate_data
from data.preprocessor_sandbox import PreprocessorSandbox, ExecutionError
from data.preprocessor_prompts import SYSTEM_PROMPT, build_user_prompt
from ai.deepseek_client import DeepSeekClient


class DataPreprocessor:
    """AI 数据预处理智能体

    职责：
    1. 判断是否需要 AI 预处理（自动/手动触发）
    2. 编排 AI 分析、生成方案、用户确认、执行的全流程
    3. 管理缓存（基于列名哈希）
    4. 失败时提供降级
    """

    def __init__(self, api_key: str):
        self.client = DeepSeekClient(api_key)
        self.sandbox = PreprocessorSandbox()

    # ─── Step 1: 分析原始数据 ───────────────────

    def analyze(self, raw_df: pd.DataFrame) -> dict:
        """分析原始数据格式

        将前20行样本 + 列名信息发给 DeepSeek，
        返回结构化分析结果（JSON）。

        Args:
            raw_df: 原始 DataFrame

        Returns:
            dict: AI 返回的 JSON 解析结果
        """
        df_head = raw_df.head(20)
        dtypes_info = {str(col): str(dtype) for col, dtype in raw_df.dtypes.items()}

        user_prompt = build_user_prompt(df_head, dtypes_info, len(raw_df))

        response = self.client.analyze(
            data={"dummy": "placeholder"},
            prompt_template=SYSTEM_PROMPT + "\n\n" + user_prompt,
        )

        # 解析 JSON（兼容 AI 输出可能包含 ```json ... ``` 包裹的情况）
        return self._parse_json_response(response)

    # ─── Step 2: 生成转换方案 ───────────────────

    def generate_plan(self, analysis: dict) -> dict:
        """基于 AI 分析结果生成完整的转换方案

        Args:
            analysis: AI 分析结果

        Returns:
            {
                "column_mapping": {...},
                "transformations": [...],
                "drop_columns": [...],
                "confidence": "high/medium/low",
                "notes": "..."
            }
        """
        return {
            "column_mapping": analysis.get("column_mapping", {}),
            "transformations": analysis.get("transformations", []),
            "drop_columns": analysis.get("drop_columns", []),
            "confidence": analysis.get("confidence", "low"),
            "notes": analysis.get("notes", ""),
        }

    # ─── Step 3: 执行转换方案 ───────────────────

    def execute_plan(self, df: pd.DataFrame, plan: dict) -> pd.DataFrame:
        """执行转换方案

        Args:
            df: 原始 DataFrame
            plan: AI 生成的转换方案

        Returns:
            转换后的标准格式 DataFrame

        Raises:
            ExecutionError: 执行失败时抛出（触发降级）
        """
        return self.sandbox.execute_plan(df, plan)

    # ─── 完整流程 ───────────────────────────────

    def preprocess(self, raw_df: pd.DataFrame) -> dict:
        """完整预处理流程（三步合一）

        Returns:
            {
                "success": True/False,
                "df": pd.DataFrame or None,
                "plan": dict or None,
                "error": str or None,
            }
        """
        try:
            # Step 1: 分析
            analysis = self.analyze(raw_df)

            # Step 2: 生成方案
            plan = self.generate_plan(analysis)

            # Step 3: 执行转换
            result_df = self.execute_plan(raw_df, plan)

            return {
                "success": True,
                "df": result_df,
                "plan": plan,
                "error": None,
            }
        except ExecutionError as e:
            return {
                "success": False,
                "df": None,
                "plan": None,
                "error": f"数据转换失败: {e}",
            }
        except (ConnectionError, TimeoutError, ValueError) as e:
            return {
                "success": False,
                "df": None,
                "plan": None,
                "error": f"AI 预处理失败: {e}",
            }
        except json.JSONDecodeError as e:
            return {
                "success": False,
                "df": None,
                "plan": None,
                "error": f"AI 返回格式异常: {e}",
            }
        except Exception as e:
            return {
                "success": False,
                "df": None,
                "plan": None,
                "error": f"预处理未知错误: {e}",
            }

    # ─── 触发判断 ───────────────────────────────

    @staticmethod
    def need_ai_preprocessing(df: pd.DataFrame) -> bool:
        """判断是否需要 AI 预处理

        触发条件（任一满足）：
        1. 列名匹配率 < 60%
        2. 有缺失值
        3. 无法构成标准6列（缺失关键列）

        Returns: True/False
        """
        if df is None or df.empty:
            return False

        from data.data_loader import COLUMN_MAPPING

        # 条件1：列名匹配率
        matched = sum(1 for col in df.columns if str(col).strip() in COLUMN_MAPPING)
        match_ratio = matched / len(df.columns) if len(df.columns) > 0 else 0

        if match_ratio < 0.6:
            return True

        # 条件2：是否有缺失值
        if df.isnull().any().any():
            return True

        # 条件3：是否缺少标准6列
        required = ["日期", "开盘", "收盘", "最高", "最低", "成交量"]
        present = [col for col in required if col in df.columns]
        if len(present) < 6:
            return True

        return False

    # ─── 缓存管理 ───────────────────────────────

    @staticmethod
    def _hash_columns(columns: list) -> str:
        """基于列名列表生成缓存键"""
        key = "|".join(sorted([str(c) for c in columns]))
        return hashlib.md5(key.encode()).hexdigest()

    @staticmethod
    def get_cached_plan(columns: list):
        """从 session_state 中读取缓存"""
        cache_key = DataPreprocessor._hash_columns(columns)
        cache = st.session_state.get("ai_preprocess_cache", {})
        return cache.get(cache_key)

    @staticmethod
    def set_cached_plan(columns: list, plan: dict):
        """写入缓存到 session_state"""
        cache_key = DataPreprocessor._hash_columns(columns)
        if "ai_preprocess_cache" not in st.session_state:
            st.session_state.ai_preprocess_cache = {}
        st.session_state.ai_preprocess_cache[cache_key] = plan

    @staticmethod
    def clear_cache(columns: list = None):
        """清除缓存

        Args:
            columns: 指定列名列表时只清除对应的缓存，为 None 时清空全部
        """
        if columns is not None:
            cache_key = DataPreprocessor._hash_columns(columns)
            cache = st.session_state.get("ai_preprocess_cache", {})
            cache.pop(cache_key, None)
        else:
            st.session_state["ai_preprocess_cache"] = {}

    # ─── 内部工具 ───────────────────────────────

    @staticmethod
    def _parse_json_response(response: str) -> dict:
        """解析 AI 返回的 JSON 字符串

        兼容 AI 输出可能包含 ```json ... ``` 包裹的情况。
        """
        text = response.strip()

        # 尝试提取 ```json ... ``` 包裹的代码块
        if "```json" in text:
            text = text.split("```json")[1]
            if "```" in text:
                text = text.split("```")[0]
        elif "```" in text:
            text = text.split("```")[1]
            if "```" in text:
                text = text.split("```")[0]

        text = text.strip()
        return json.loads(text)
