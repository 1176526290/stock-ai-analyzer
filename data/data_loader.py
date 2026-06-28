"""数据加载模块 - 四种输入方式的统一接口"""

import os
import io
import pandas as pd
from datetime import datetime
from data.data_source import fetch_from_akshare
from data.data_source_tushare import fetch_from_tushare
from data.data_validator import validate_data
from data import REQUIRED_COLUMNS
from data.data_preprocessor import DataPreprocessor

# 列名映射（中英文 → 标准列名）
COLUMN_MAPPING = {
    # → 日期
    "日期": "日期", "时间": "日期", "date": "日期", "Date": "日期",
    "交易日期": "日期", "trade_date": "日期",
    # → 开盘
    "开盘": "开盘", "open": "开盘", "Open": "开盘", "开盘价": "开盘",
    # → 收盘
    "收盘": "收盘", "close": "收盘", "Close": "收盘", "收盘价": "收盘",
    # → 最高
    "最高": "最高", "high": "最高", "High": "最高", "最高价": "最高",
    # → 最低
    "最低": "最低", "low": "最低", "Low": "最低", "最低价": "最低",
    # → 成交量
    "成交量": "成交量", "volume": "成交量", "Volume": "成交量",
    "成交股数": "成交量", "vol": "成交量",
}

def _map_columns(df: pd.DataFrame) -> pd.DataFrame:
    """将输入的列名映射为标准列名，只保留六列标准字段"""
    rename_map = {}
    for col in df.columns:
        col_str = str(col).strip()
        if col_str in COLUMN_MAPPING:
            rename_map[col] = COLUMN_MAPPING[col_str]

    result = df.rename(columns=rename_map)
    # 只保留标准列
    keep_cols = [c for c in REQUIRED_COLUMNS if c in result.columns]
    return result[keep_cols]


def _convert_types(df: pd.DataFrame) -> pd.DataFrame:
    """转换数据类型为标准格式"""
    result = df.copy()
    if "日期" in result.columns:
        result["日期"] = pd.to_datetime(result["日期"], errors="coerce")
    for col in ["开盘", "收盘", "最高", "最低"]:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors="coerce")
    if "成交量" in result.columns:
        result["成交量"] = pd.to_numeric(result["成交量"], errors="coerce").fillna(0).astype(int)
    return result


def load_from_stock_code(stock_code: str, period: str = "近3月") -> dict:
    """方式1：通过股票代码获取数据

    Returns:
        {"success": True, "data": DataFrame, "summary": {...}} 或
        {"success": False, "error": str}
    """
    stock_code = stock_code.strip()
    if not stock_code:
        return {"success": False, "error": "请输入股票代码"}

    try:
        df = fetch_from_akshare(stock_code, period)
    except (ValueError, ImportError) as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": f"获取数据异常: {e}"}

    # 校验
    validation = validate_data(df)
    if not validation["is_valid"]:
        return {"success": False, "error": "; ".join(validation["errors"])}

    return {
        "success": True,
        "data": df,
        "summary": validation,
        "stock_code": stock_code,
        "needs_ai": DataPreprocessor.need_ai_preprocessing(df),
    }


def load_from_pasted_text(text: str) -> dict:
    """方式2：从粘贴文本解析数据

    支持 CSV 或制表符分隔格式，第一行为表头
    """
    text = text.strip()
    if not text:
        return {"success": False, "error": "粘贴内容为空"}

    try:
        # 尝试 CSV 解析
        df = pd.read_csv(io.StringIO(text))
        if df.shape[1] < 2:
            # 尝试制表符分隔
            df = pd.read_csv(io.StringIO(text), sep="\t")
    except Exception:
        return {"success": False, "error": "无法解析粘贴数据，请检查格式是否正确"}

    return _process_dataframe(df)


def load_from_file(uploaded_file) -> dict:
    """方式3：从上传文件读取数据

    支持 CSV 和 Excel (.xlsx) 格式
    """
    if uploaded_file is None:
        return {"success": False, "error": "请选择文件"}

    filename = uploaded_file.name
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif filename.endswith(".xlsx"):
            df = pd.read_excel(uploaded_file, engine="openpyxl")
        else:
            return {"success": False, "error": "不支持的文件格式，请上传 CSV 或 Excel 文件"}
    except Exception as e:
        return {"success": False, "error": f"文件读取失败: {e}"}

    return _process_dataframe(df)


def load_from_tushare(
    token: str,
    stock_code: str,
    start_date: str = "",
    end_date: str = "",
    save_path: str = "",
) -> dict:
    """方式4：通过 Tushare 获取数据

    Args:
        token: Tushare API token
        stock_code: 股票代码，如 "000001" 或 "000001.SZ"
        start_date: 开始日期 "2024-01-01" 或 "20240101"
        end_date: 结束日期，默认今天
        save_path: 数据保存路径，为空则不保存

    Returns:
        {"success": True, "data": DataFrame, "summary": {...}} 或
        {"success": False, "error": str}
    """
    stock_code = stock_code.strip()
    if not stock_code:
        return {"success": False, "error": "请输入股票代码"}
    if not token:
        return {"success": False, "error": "请输入 Tushare token"}

    try:
        df = fetch_from_tushare(token, stock_code, start_date, end_date)
    except (ValueError, ImportError) as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": f"获取数据异常: {e}"}

    # 校验
    validation = validate_data(df)
    if not validation["is_valid"]:
        return {"success": False, "error": "; ".join(validation["errors"])}

    # 如果指定了保存路径，保存到 CSV
    if save_path:
        try:
            os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
            df.to_csv(save_path, index=False, encoding="utf-8-sig")
            saved_msg = f"，已保存至 {save_path}"
        except Exception as e:
            saved_msg = f"，保存失败: {e}"
    else:
        saved_msg = ""

    return {
        "success": True,
        "data": df,
        "summary": validation,
        "stock_code": stock_code,
        "saved_msg": saved_msg,
        "needs_ai": DataPreprocessor.need_ai_preprocessing(df),
    }


def _process_dataframe(df: pd.DataFrame) -> dict:
    """处理DataFrame的统一流程：列映射 → 类型转换 → 校验

    校验失败时，会返回原始数据（raw_data）供 AI 预处理使用。
    """
    if df is None or df.empty:
        return {"success": False, "error": "数据为空"}

    # 保留原始数据副本，供 AI 预处理使用
    raw_df = df.copy()

    # 列映射
    df = _map_columns(df)
    # 类型转换
    df = _convert_types(df)

    # 校验
    validation = validate_data(df)
    if not validation["is_valid"]:
        # 校验失败时，返回原始数据供 AI 智能识别
        return {
            "success": False,
            "error": "; ".join(validation["errors"]),
            "raw_data": raw_df,  # 原始数据（未映射），供 AI 分析
        }

    return {
        "success": True,
        "data": df,
        "summary": validation,
        "needs_ai": DataPreprocessor.need_ai_preprocessing(df),
    }
