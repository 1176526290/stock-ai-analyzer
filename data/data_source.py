"""AKShare接口封装 - 获取A股历史数据"""

import pandas as pd

# AKShare 列名到标准列名的映射
AKSHARE_COLUMN_MAP = {
    "日期": "日期",
    "开盘": "开盘",
    "收盘": "收盘",
    "最高": "最高",
    "最低": "最低",
    "成交量": "成交量",
}

# 时间范围参数映射
PERIOD_MAP = {
    "近3月": "3month",
    "近6月": "6month",
    "近1年": "1year",
    "近3年": "3year",
    "近5年": "5year",
}


def fetch_from_akshare(stock_code: str, period: str = "近3月") -> pd.DataFrame:
    """通过AKShare获取A股历史数据

    Args:
        stock_code: 股票代码，如 "000001", "600519"
        period: 时间范围，支持 "近3月"/"近6月"/"近1年"/"近3年"/"近5年"

    Returns:
        标准格式的DataFrame (日期, 开盘, 收盘, 最高, 最低, 成交量)

    Raises:
        ImportError: AKShare 未安装
        ValueError: 股票代码无效或数据获取失败
    """
    try:
        import akshare as ak
    except ImportError:
        raise ImportError("AKShare 未安装，请执行 pip install akshare")

    adj_map = {"近3月": "qfq", "近6月": "qfq", "近1年": "qfq", "近3年": "hfq", "近5年": "hfq"}
    adj = adj_map.get(period, "qfq")

    try:
        df = ak.stock_zh_a_hist(
            symbol=stock_code,
            period="daily",
            start_date="19000101",
            adjust=adj,
        )
    except Exception as e:
        raise ValueError(f"获取股票数据失败: {e}")

    if df is None or df.empty:
        raise ValueError(f"股票代码 {stock_code} 未获取到数据，请检查代码是否正确")

    # 根据时间范围截取
    period_days = {"近3月": 60, "近6月": 120, "近1年": 250, "近3年": 750, "近5年": 1250}
    days = period_days.get(period, 60)
    df = df.tail(days).reset_index(drop=True)

    # 映射列名
    result = pd.DataFrame()
    for ak_col, std_col in AKSHARE_COLUMN_MAP.items():
        if ak_col in df.columns:
            result[std_col] = df[ak_col]

    # 检查必需列
    required = ["日期", "开盘", "收盘", "最高", "最低", "成交量"]
    missing = [col for col in required if col not in result.columns]
    if missing:
        raise ValueError(f"AKShare返回数据缺少必需列: {missing}")

    # 类型转换
    result["日期"] = pd.to_datetime(result["日期"])
    result["开盘"] = result["开盘"].astype(float)
    result["收盘"] = result["收盘"].astype(float)
    result["最高"] = result["最高"].astype(float)
    result["最低"] = result["最低"].astype(float)
    result["成交量"] = result["成交量"].astype(int)

    return result
