"""支撑压力位计算"""

import numpy as np
import pandas as pd


def _chip_concentration_method(df: pd.DataFrame, bins: int = 50) -> list:
    """筹码密集区法：找出成交量最大的3个区间"""
    from analysis.chip_distribution import calculate_chip_distribution

    chip_data = calculate_chip_distribution(df, bins)
    if not chip_data or "volumes" not in chip_data:
        return []

    volumes = np.array(chip_data["volumes"])
    price_bins = np.array(chip_data["price_bins"])

    # 找到成交量最大的3个区间（去重）
    top_indices = volumes.argsort()[-3:][::-1]
    levels = []
    for idx in top_indices:
        if volumes[idx] > 0:
            levels.append({
                "price": float(round(price_bins[idx], 2)),
                "method": "筹码密集区",
            })

    return levels


def _high_low_method(df: pd.DataFrame, lookback: int = 60) -> list:
    """前期高低点法：近N个交易日中出现次数>=3的局部高点和低点"""
    recent = df.tail(lookback)
    if len(recent) < 5:
        return []

    levels = []

    # 检测局部高点（比前后都高）
    highs = []
    for i in range(1, len(recent) - 1):
        if (recent["最高"].iloc[i] > recent["最高"].iloc[i - 1] and
                recent["最高"].iloc[i] > recent["最高"].iloc[i + 1]):
            highs.append(recent["最高"].iloc[i])

    # 检测局部低点（比前后都低）
    lows = []
    for i in range(1, len(recent) - 1):
        if (recent["最低"].iloc[i] < recent["最低"].iloc[i - 1] and
                recent["最低"].iloc[i] < recent["最低"].iloc[i + 1]):
            lows.append(recent["最低"].iloc[i])

    # 合并并统计频率
    all_points = highs + lows
    if len(all_points) < 3:
        return []

    # 按价格聚类（差距<1%视为相同）
    clustered = _cluster_prices(all_points)
    for price, count in clustered:
        if count >= 3:
            levels.append({
                "price": float(round(price, 2)),
                "method": "前期高低点",
            })

    return levels


def _ma_method(df: pd.DataFrame) -> list:
    """均线法：MA60, MA120, MA250 的当前值"""
    levels = []
    for period in [60, 120, 250]:
        if len(df) >= period:
            ma_value = df["收盘"].tail(period).mean()
            levels.append({
                "price": float(round(ma_value, 2)),
                "method": f"均线法(MA{period})",
            })
    return levels


def _cluster_prices(prices: list, threshold: float = 0.01) -> list:
    """将接近的价格聚类

    Args:
        prices: 价格列表
        threshold: 差距阈值（比例）

    Returns:
        [(price, count), ...] 按count降序
    """
    if not prices:
        return []

    sorted_prices = sorted(prices)
    clusters = []
    current_cluster = [sorted_prices[0]]

    for p in sorted_prices[1:]:
        if abs(p - current_cluster[-1]) / max(current_cluster[-1], 0.01) < threshold:
            current_cluster.append(p)
        else:
            clusters.append((np.mean(current_cluster), len(current_cluster)))
            current_cluster = [p]

    clusters.append((np.mean(current_cluster), len(current_cluster)))
    return clusters


def _merge_levels(support_levels: list, resistance_levels: list, current_price: float) -> dict:
    """合并去重支撑压力位

    两个价位差距 < 1% 时视为相同，取平均值
    """
    all_levels = support_levels + resistance_levels

    if not all_levels:
        return {"support_levels": [], "resistance_levels": []}

    # 按价格排序
    all_levels.sort(key=lambda x: x["price"])

    # 聚类合并
    merged = []
    current_group = [all_levels[0]]

    for level in all_levels[1:]:
        prev_price = current_group[-1]["price"]
        if prev_price > 0 and abs(level["price"] - prev_price) / prev_price < 0.01:
            current_group.append(level)
        else:
            merged.append(current_group)
            current_group = [level]

    merged.append(current_group)

    # 合并每组
    final_levels = []
    for group in merged:
        avg_price = np.mean([l["price"] for l in group])
        methods = [l["method"] for l in group]
        unique_methods = list(set(methods))

        # 强度判定
        if len(unique_methods) >= 2:
            strength = "强"
        elif len(group) >= 2:
            strength = "中"
        else:
            strength = "弱"

        final_levels.append({
            "price": float(round(avg_price, 2)),
            "method": "+".join(unique_methods),
            "strength": strength,
        })

    # 分为支撑和压力
    supports = [l for l in final_levels if l["price"] < current_price]
    resistances = [l for l in final_levels if l["price"] >= current_price]

    # 支撑从高到低，压力从低到高
    supports.sort(key=lambda x: x["price"], reverse=True)
    resistances.sort(key=lambda x: x["price"])

    return {
        "support_levels": supports[:5],
        "resistance_levels": resistances[:5],
    }


def calculate_support_resistance(df: pd.DataFrame) -> dict:
    """计算支撑位和压力位

    三种方法并列计算，返回合并去重后的结果：
    1. 筹码密集区法
    2. 前期高低点法
    3. 均线法

    Returns:
        {
            "support_levels": [
                {"price": float, "method": "筹码密集区", "strength": "强"},
            ],
            "resistance_levels": [...]
        }
    """
    if df is None or df.empty:
        return {"support_levels": [], "resistance_levels": []}

    current_price = float(df["收盘"].iloc[-1])

    # 三种方法并列计算
    chip_levels = _chip_concentration_method(df) if df is not None else []
    hl_levels = _high_low_method(df)
    ma_levels_list = _ma_method(df)

    all_supports = chip_levels + hl_levels + ma_levels_list
    all_resistances = chip_levels + hl_levels + ma_levels_list

    # 分为支撑和压力（初步）
    supports = [l for l in all_supports if l["price"] < current_price]
    resistances = [l for l in all_resistances if l["price"] >= current_price]

    return _merge_levels(supports, resistances, current_price)
