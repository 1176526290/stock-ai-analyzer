"""筹码分布计算"""

import numpy as np
import pandas as pd


def calculate_chip_distribution(df: pd.DataFrame, bins: int = 50) -> dict:
    """计算筹码分布

    算法：
    1. 确定价格区间：取最低～最高价
    2. 将价格区间等分为 bins 份
    3. 每根K线的成交量按价格均匀分配到所跨越的价格区间
    4. 累加所有K线的分布
    5. 计算获利盘比例和密集区

    Returns:
        {
            "price_bins": [价格区间列表],
            "volumes": [对应成交量],
            "current_price": 当前价格,
            "profit_ratio": 获利盘比例(%),
            "dense_zone": 筹码密集区价格
        }
    """
    if df is None or df.empty:
        return {}

    min_price = df["最低"].min()
    max_price = df["最高"].max()

    if min_price == max_price:
        return {
            "price_bins": [float(min_price)],
            "volumes": [float(df["成交量"].sum())],
            "current_price": float(df["收盘"].iloc[-1]),
            "profit_ratio": 100.0,
            "dense_zone": float(min_price),
        }

    # 生成价格区间边界
    price_bins = np.linspace(min_price, max_price, bins + 1)
    bin_width = (max_price - min_price) / bins
    volumes = np.zeros(bins)

    # 遍历每根K线，分配成交量
    for _, row in df.iterrows():
        low = row["最低"]
        high = row["最高"]
        vol = row["成交量"]

        if vol <= 0:
            continue

        # 确定该K线跨越的区间范围
        start_bin = max(0, int((low - min_price) / bin_width))
        end_bin = min(bins - 1, int((high - min_price) / bin_width))
        n_bins = max(1, end_bin - start_bin + 1)

        # 均分成交量到每个区间
        vol_per_bin = vol / n_bins
        for i in range(start_bin, end_bin + 1):
            volumes[i] += vol_per_bin

    # 价格区间中心值
    price_centers = [(price_bins[i] + price_bins[i + 1]) / 2 for i in range(bins)]

    current_price = float(df["收盘"].iloc[-1])

    # 获利盘比例：当前价格以下的成交量 / 总成交量
    total_vol = volumes.sum()
    if total_vol > 0:
        profit_idx = [i for i in range(bins) if price_centers[i] <= current_price]
        profit_vol = volumes[profit_idx].sum() if profit_idx else 0
        profit_ratio = (profit_vol / total_vol) * 100
    else:
        profit_ratio = 50.0

    # 筹码密集区：成交量最大的区间
    dense_idx = volumes.argmax()
    dense_zone = float(price_centers[dense_idx])

    return {
        "price_bins": [float(x) for x in price_centers],
        "volumes": [float(x) for x in volumes],
        "current_price": float(current_price),
        "profit_ratio": float(round(profit_ratio, 2)),
        "dense_zone": float(round(dense_zone, 2)),
    }
