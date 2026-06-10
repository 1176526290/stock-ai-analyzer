"""RSI指标"""

import pandas as pd


def compute_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """计算RSI指标

    新增列: RSI
    """
    result = df.copy()
    delta = result["收盘"].diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, float("nan"))
    result["RSI"] = 100 - (100 / (1 + rs))
    return result
