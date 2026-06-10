"""K线形态识别"""

import pandas as pd


def _get_body_top(row):
    """获取实体上端"""
    return max(row["开盘"], row["收盘"])


def _get_body_bottom(row):
    """获取实体下端"""
    return min(row["开盘"], row["收盘"])


def _get_body_length(row):
    """获取实体长度"""
    return abs(row["收盘"] - row["开盘"])


def _get_total_range(row):
    """获取全幅"""
    return row["最高"] - row["最低"]


def _is_bullish(row):
    """是否为阳线"""
    return row["收盘"] > row["开盘"]


def _is_bearish(row):
    """是否为阴线"""
    return row["收盘"] < row["开盘"]


def _is_doji(row, threshold: float = 0.05):
    """是否为十字星"""
    total_range = _get_total_range(row)
    if total_range == 0:
        return False
    return _get_body_length(row) / total_range <= threshold


def recognize_patterns(df: pd.DataFrame, lookback: int = 5) -> list:
    """识别常见K线形态，仅检测最近 lookback 根K线

    支持的形态: 锤子线, 上吊线, 看涨吞没, 看跌吞没, 十字星,
                晨星, 暮星, 红三兵, 三只乌鸦

    Returns:
        [
            {
                "pattern": "锤子线",
                "position": df.index[-1],
                "direction": "看涨",
                "confidence": "高/中/低"
            },
        ]
    """
    if df is None or len(df) < lookback + 3:
        return []

    recent = df.tail(lookback + 2).reset_index(drop=True)
    patterns = []

    for i in range(2, len(recent)):
        idx = len(df) - (len(recent) - i)
        row = recent.iloc[i]

        # --- 十字星 ---
        if _is_doji(row):
            patterns.append({
                "pattern": "十字星",
                "position": idx,
                "direction": "中性",
                "confidence": "高",
            })
            # 如果十字星出现在第2根，检查晨星/暮星
            if i >= 2:
                prev1 = recent.iloc[i - 1]
                prev2 = recent.iloc[i - 2]
                # 晨星：前一根长阴 + 十字星跳空低开 + 后一根长阳
                if (i + 1 < len(recent) and
                        _is_bearish(prev2) and _is_doji(prev1) and
                        prev1["最低"] < prev2["最低"] and
                        _is_bullish(recent.iloc[i + 1]) and
                        recent.iloc[i + 1]["收盘"] > _get_body_mid(prev2)):
                    patterns.append({
                        "pattern": "晨星",
                        "position": idx,
                        "direction": "看涨",
                        "confidence": "高",
                    })
                # 暮星：前一根长阳 + 十字星跳空高开 + 后一根长阴
                if (i + 1 < len(recent) and
                        _is_bullish(prev2) and _is_doji(prev1) and
                        prev1["最高"] > prev2["最高"] and
                        _is_bearish(recent.iloc[i + 1]) and
                        recent.iloc[i + 1]["收盘"] < _get_body_mid(prev2)):
                    patterns.append({
                        "pattern": "暮星",
                        "position": idx,
                        "direction": "看跌",
                        "confidence": "高",
                    })
            continue

        body_len = _get_body_length(row)
        total_range = _get_total_range(row)
        if total_range == 0:
            continue

        upper_shadow = row["最高"] - _get_body_top(row)
        lower_shadow = _get_body_bottom(row) - row["最低"]

        # --- 锤子线 / 上吊线 ---
        if lower_shadow >= body_len * 2 and upper_shadow <= body_len * 0.3:
            # 判断是否在趋势高位
            prev_trend = _check_prev_trend(recent, i, lookback=3)
            if prev_trend == "up":
                patterns.append({
                    "pattern": "上吊线",
                    "position": idx,
                    "direction": "看跌",
                    "confidence": "中",
                })
            else:
                patterns.append({
                    "pattern": "锤子线",
                    "position": idx,
                    "direction": "看涨",
                    "confidence": "高" if prev_trend == "down" else "中",
                })
            continue

        # --- 看涨吞没 / 看跌吞没 ---
        if i >= 1:
            prev = recent.iloc[i - 1]
            if _is_bearish(prev) and _is_bullish(row):
                if (row["开盘"] < prev["收盘"] and row["收盘"] > prev["开盘"]):
                    patterns.append({
                        "pattern": "看涨吞没",
                        "position": idx,
                        "direction": "看涨",
                        "confidence": "高",
                    })
                    continue
            if _is_bullish(prev) and _is_bearish(row):
                if (row["开盘"] > prev["收盘"] and row["收盘"] < prev["开盘"]):
                    patterns.append({
                        "pattern": "看跌吞没",
                        "position": idx,
                        "direction": "看跌",
                        "confidence": "高",
                    })
                    continue

    # 红三兵 / 三只乌鸦（连续三根）
    if len(recent) >= 5:
        last3 = recent.iloc[-3:]
        # 红三兵
        if all(_is_bullish(r) for _, r in last3.iterrows()):
            prices = last3["收盘"].values
            opens = last3["开盘"].values
            if (prices[1] > prices[0] and prices[2] > prices[1] and
                    opens[1] > _get_body_bottom(last3.iloc[0]) and opens[1] < _get_body_top(last3.iloc[0]) and
                    opens[2] > _get_body_bottom(last3.iloc[1]) and opens[2] < _get_body_top(last3.iloc[1])):
                patterns.append({
                    "pattern": "红三兵",
                    "position": len(df) - 1,
                    "direction": "看涨",
                    "confidence": "高",
                })
        # 三只乌鸦
        if all(_is_bearish(r) for _, r in last3.iterrows()):
            prices = last3["收盘"].values
            opens = last3["开盘"].values
            if (prices[1] < prices[0] and prices[2] < prices[1] and
                    opens[1] > _get_body_bottom(last3.iloc[0]) and opens[1] < _get_body_top(last3.iloc[0]) and
                    opens[2] > _get_body_bottom(last3.iloc[1]) and opens[2] < _get_body_top(last3.iloc[1])):
                patterns.append({
                    "pattern": "三只乌鸦",
                    "position": len(df) - 1,
                    "direction": "看跌",
                    "confidence": "高",
                })

    return patterns


def _get_body_mid(row):
    """获取实体中点"""
    return (row["开盘"] + row["收盘"]) / 2


def _check_prev_trend(recent: pd.DataFrame, idx: int, lookback: int = 3) -> str:
    """检查当前位置之前的趋势方向"""
    if idx < lookback:
        return "neutral"

    segment = recent.iloc[idx - lookback: idx]
    closes = segment["收盘"].values

    if len(closes) < 2:
        return "neutral"

    if closes[-1] > closes[0]:
        return "up"
    elif closes[-1] < closes[0]:
        return "down"
    return "neutral"
