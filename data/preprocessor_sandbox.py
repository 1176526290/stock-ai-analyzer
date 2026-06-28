"""安全沙箱执行器 - 白名单方式执行 AI 生成的转换表达式"""

import re
import pandas as pd
import numpy as np

# ─── 白名单定义 ────────────────────────────────

SAFE_GLOBALS = {
    "pd": pd,
    "np": np,
    "abs": abs,
    "round": round,
    "int": int,
    "float": float,
    "str": str,
    "len": len,
    "range": range,
    "min": min,
    "max": max,
    "sum": sum,
    "zip": zip,
}

SAFE_BUILTINS = {
    "True": True,
    "False": False,
    "None": None,
}

# ─── 禁止关键词检查 ────────────────────────────

BLOCKED_PATTERNS = [
    r"__import__",
    r"\beval\b",
    r"\bexec\b",
    r"\bopen\b",
    r"\bos\.",
    r"\bsubprocess",
    r"\bimport\b",
    r"\bcompile\b",
    r"\bglobals\b",
    r"\blocals\b",
    r"\bvars\b",
    r"\bgetattr\b",
    r"\bsetattr\b",
    r"\bdelattr\b",
    r"__builtins__",
    r"__class__",
    r"__subclasses__",
]


class ExecutionError(Exception):
    """转换执行异常"""
    pass


def validate_expression(expression: str) -> bool:
    """验证转换表达式是否安全

    检查：
    1. 是否包含禁止关键词
    2. 表达式语法是否合法

    Returns:
        True: 安全，False: 不安全
    """
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, expression):
            print(f"[安全沙箱] 拦截危险表达式: {expression}, 匹配模式: {pattern}")
            return False

    try:
        compile(expression, "<string>", "exec")
        return True
    except SyntaxError as e:
        print(f"[安全沙箱] 表达式语法错误: {expression}, 错误: {e}")
        return False


class PreprocessorSandbox:
    """安全沙箱执行器

    以白名单方式执行 AI 生成的转换表达式。
    所有表达式在受限环境中执行，禁止文件/网络/动态代码操作。
    """

    def execute_expression(self, df: pd.DataFrame, expression: str):
        """执行单个转换表达式

        Args:
            df: 当前 DataFrame
            expression: 转换表达式（如 "df['成交量'] * 100"）

        Returns:
            转换结果（pd.Series 或 pd.DataFrame）

        Raises:
            ExecutionError: 执行失败或表达式不安全
        """
        if not validate_expression(expression):
            raise ExecutionError(f"表达式被安全沙箱拦截: {expression}")

        try:
            local_vars = {"df": df}
            result = eval(expression, {"__builtins__": {}}, {
                **SAFE_GLOBALS,
                **SAFE_BUILTINS,
                "df": df,
            })
            return result
        except Exception as e:
            raise ExecutionError(f"表达式执行失败: {expression}, 错误: {e}")

    def execute_plan(self, df: pd.DataFrame, plan: dict) -> pd.DataFrame:
        """执行完整转换方案

        执行顺序：
        1. 删除多余列（drop_columns）
        2. 执行额外转换（transformations）
        3. 列映射（column_mapping）
        4. 只保留标准6列
        5. 确保数据类型正确

        Args:
            df: 原始 DataFrame
            plan: AI 生成的转换方案

        Returns:
            转换后的标准格式 DataFrame

        Raises:
            ExecutionError: 执行失败时抛出
        """
        result = df.copy()

        # Step 1: 删除多余列
        for col in plan.get("drop_columns", []):
            if col in result.columns:
                result = result.drop(columns=[col])

        # Step 2: 执行额外转换
        for transform in plan.get("transformations", []):
            target = transform["target_column"]
            expr = transform["expression"]
            result[target] = self.execute_expression(result, expr)

        # Step 3: 列映射（重命名）
        column_mapping = plan.get("column_mapping", {})
        standard_cols = ["日期", "开盘", "收盘", "最高", "最低", "成交量"]
        rename_map = {
            k: v for k, v in column_mapping.items()
            if k in result.columns and v in standard_cols
        }
        result = result.rename(columns=rename_map)

        # Step 4: 只保留标准6列
        available_cols = [c for c in standard_cols if c in result.columns]
        result = result[available_cols]

        # Step 5: 确保数据类型正确
        if "日期" in result.columns:
            result["日期"] = pd.to_datetime(result["日期"])
        for col in ["开盘", "收盘", "最高", "最低"]:
            if col in result.columns:
                result[col] = pd.to_numeric(result[col], errors="coerce")
        if "成交量" in result.columns:
            result["成交量"] = pd.to_numeric(result["成交量"], errors="coerce").fillna(0).astype(int)

        return result
