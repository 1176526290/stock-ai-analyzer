"""KDJ指标"""

import pandas as pd


def compute_kdj(df: pd.DataFrame, n: int = 9, k: int = 3, d: int = 3) -> pd.DataFrame:
    """计算KDJ指标

    新增列: K, D, J
    """
    result = df.copy()
    low_n = result["最低"].rolling(window=n).min()
    high_n = result["最高"].rolling(window=n).max()
    rsv = (result["收盘"] - low_n) / (high_n - low_n).replace(0, float("nan")) * 100
    result["K"] = rsv.ewm(alpha=1 / k, adjust=False).mean()
    result["D"] = result["K"].ewm(alpha=1 / d, adjust=False).mean()
    result["J"] = 3 * result["K"] - 2 * result["D"]
    return result
