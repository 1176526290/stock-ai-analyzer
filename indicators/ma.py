"""移动平均线指标"""

import pandas as pd


def compute_ma(df: pd.DataFrame, period: int = 5) -> pd.DataFrame:
    """计算简单移动平均线 (SMA)

    新增列名: MA{period}
    """
    result = df.copy()
    result[f"MA{period}"] = result["收盘"].rolling(window=period).mean()
    return result


def compute_ema(df: pd.DataFrame, period: int = 12) -> pd.DataFrame:
    """计算指数移动平均线 (EMA)

    新增列名: EMA{period}
    """
    result = df.copy()
    result[f"EMA{period}"] = result["收盘"].ewm(span=period, adjust=False).mean()
    return result
