"""MACD指标"""

import pandas as pd


def compute_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """计算MACD指标

    新增列: DIF, DEA, MACD
    """
    result = df.copy()
    result["EMA_fast"] = result["收盘"].ewm(span=fast, adjust=False).mean()
    result["EMA_slow"] = result["收盘"].ewm(span=slow, adjust=False).mean()
    result["DIF"] = result["EMA_fast"] - result["EMA_slow"]
    result["DEA"] = result["DIF"].ewm(span=signal, adjust=False).mean()
    result["MACD"] = 2 * (result["DIF"] - result["DEA"])
    # 清理中间列
    result.drop(columns=["EMA_fast", "EMA_slow"], inplace=True)
    return result
