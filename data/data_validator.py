"""数据校验模块"""

import pandas as pd
from data import REQUIRED_COLUMNS


def validate_data(df: pd.DataFrame) -> dict:
    """校验数据完整性和合法性

    Returns:
        {
            "is_valid": True/False,
            "warnings": [警告信息列表],
            "errors": [错误信息列表],
            "total_rows": int,
            "date_range": (start_date, end_date),
            "price_range": {"lowest": float, "highest": float}
        }
    """
    result = {
        "is_valid": True,
        "warnings": [],
        "errors": [],
        "total_rows": 0,
        "date_range": (None, None),
        "price_range": {"lowest": None, "highest": None},
    }

    if df is None or df.empty:
        result["is_valid"] = False
        result["errors"].append("数据为空")
        return result

    result["total_rows"] = len(df)

    # 1. 必需列检查
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        result["is_valid"] = False
        result["errors"].append(f"缺少必需列: {', '.join(missing_cols)}")
        return result

    # 2. 日期列单调递增检查
    if not df["日期"].is_monotonic_increasing:
        # 尝试排序
        df_sorted = df.sort_values("日期").reset_index(drop=True)
        if not df_sorted["日期"].is_monotonic_increasing:
            result["warnings"].append("日期列不是单调递增")
        else:
            result["warnings"].append("日期列已自动排序")

    # 3. 缺失值检查
    nan_positions = []
    for col in REQUIRED_COLUMNS:
        nan_mask = df[col].isna()
        if nan_mask.any():
            nan_rows = df[nan_mask].index.tolist()
            for row in nan_rows:
                nan_positions.append(f"第{row + 2}行 {col}")
    if nan_positions:
        result["is_valid"] = False
        result["errors"].append(f"存在缺失值: {', '.join(nan_positions[:10])}")
        if len(nan_positions) > 10:
            result["errors"][-1] += f" 等{len(nan_positions)}处"

    # 4. 价格逻辑校验
    price_errors = []
    for idx, row in df.iterrows():
        if pd.isna(row["开盘"]) or pd.isna(row["收盘"]) or pd.isna(row["最高"]) or pd.isna(row["最低"]):
            continue
        if row["开盘"] > row["最高"]:
            price_errors.append(f"第{idx + 2}行: 开盘价({row['开盘']}) > 最高价({row['最高']})")
        elif row["收盘"] > row["最高"]:
            price_errors.append(f"第{idx + 2}行: 收盘价({row['收盘']}) > 最高价({row['最高']})")
        elif row["最低"] > row["开盘"]:
            price_errors.append(f"第{idx + 2}行: 最低价({row['最低']}) > 开盘价({row['开盘']})")
        elif row["最低"] > row["收盘"]:
            price_errors.append(f"第{idx + 2}行: 最低价({row['最低']}) > 收盘价({row['收盘']})")

    if price_errors:
        result["is_valid"] = False
        result["errors"].append(f"价格逻辑错误: {price_errors[0]}")
        if len(price_errors) > 1:
            result["errors"][-1] += f" 等{len(price_errors)}处"

    # 5. 数据量检查
    if len(df) < 20:
        result["is_valid"] = False
        result["errors"].append(f"数据量不足（{len(df)}根K线），至少需要20根K线")

    # 6. 重复日期检查
    dup_dates = df[df["日期"].duplicated(keep="first")]
    if not dup_dates.empty:
        result["warnings"].append(f"存在{len(dup_dates)}个重复日期，已保留第一条记录")

    # 统计信息
    if result["is_valid"]:
        clean_df = df.dropna(subset=REQUIRED_COLUMNS)
        result["date_range"] = (clean_df["日期"].min(), clean_df["日期"].max())
        result["price_range"] = {
            "lowest": float(clean_df["最低"].min()),
            "highest": float(clean_df["最高"].max()),
        }

    return result
