"""布林带指标"""

import pandas as pd


def compute_boll(df: pd.DataFrame, period: int = 20, std: float = 2.0) -> pd.DataFrame:
    """计算布林带 (Bollinger Bands)

    新增列: BOLL_MID, BOLL_UPPER, BOLL_LOWER
    """
    result = df.copy()
    result["BOLL_MID"] = result["收盘"].rolling(window=period).mean()
    rolling_std = result["收盘"].rolling(window=period).std()
    result["BOLL_UPPER"] = result["BOLL_MID"] + std * rolling_std
    result["BOLL_LOWER"] = result["BOLL_MID"] - std * rolling_std
    return result
