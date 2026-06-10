"""Tushare 数据源接口"""

import pandas as pd

# Tushare 列名到标准列名的映射
TUSHARE_COLUMN_MAP = {
    "trade_date": "日期",
    "open": "开盘",
    "close": "收盘",
    "high": "最高",
    "low": "最低",
    "vol": "成交量",
}


def _convert_stock_code(code: str) -> str:
    """将纯数字股票代码转为 Tushare 格式（带交易所后缀）"""
    code = code.strip()
    if "." in code:
        # 如果已经带了后缀，直接返回大写格式
        return code.upper()

    if code.startswith("6"):
        return f"{code}.SH"
    elif code.startswith("0") or code.startswith("3"):
        return f"{code}.SZ"
    elif code.startswith("4") or code.startswith("8"):
        return f"{code}.BJ"
    else:
        return f"{code}.SZ"


def fetch_from_tushare(
    token: str,
    stock_code: str,
    start_date: str = "",
    end_date: str = "",
) -> pd.DataFrame:
    """通过 Tushare 获取股票历史行情数据

    Args:
        token: Tushare API token
        stock_code: 股票代码，支持 "000001" 或 "000001.SZ"
        start_date: 开始日期 "20240101" 或 "2024-01-01"，不传则默认近1年
        end_date: 结束日期 "20240601" 或 "2024-06-01"，不传则默认今天

    Returns:
        标准格式的 DataFrame (日期, 开盘, 收盘, 最高, 最低, 成交量)
    """
    try:
        import tushare as ts
    except ImportError:
        raise ImportError("Tushare 未安装，请执行 pip install tushare")

    # 设置 token（去除可能的多余空白）
    token = token.strip()
    ts.set_token(token)
    pro = ts.pro_api()

    # 转换股票代码格式
    ts_code = _convert_stock_code(stock_code)

    # 日期格式处理：支持 "2024-01-01" 或 "20240101"
    def _fmt_date(d: str) -> str:
        return d.replace("-", "") if d else ""

    start = _fmt_date(start_date)
    end = _fmt_date(end_date)

    try:
        df = pro.daily(ts_code=ts_code, start_date=start, end_date=end)
    except Exception as e:
        error_msg = str(e)
        if "没有权限" in error_msg or "402" in error_msg:
            raise ValueError("Tushare token 无效或积分不足，请检查 token 和账户积分")
        if "token不对" in error_msg:
            raise ValueError(
                "Tushare token 无效，请确认：\n"
                "1. 登录 https://tushare.pro 查看你的 token\n"
                "2. token 是否已激活（新注册需要点击「激活」）\n"
                "3. 粘贴时不要包含多余空格"
            )
        raise ValueError(f"Tushare 数据获取失败: {e}")

    if df is None or df.empty:
        raise ValueError(f"未获取到股票 {stock_code} 的数据，请检查代码和日期范围")

    # 按日期升序排列
    df = df.sort_values("trade_date").reset_index(drop=True)

    # 映射为标准列名
    result = pd.DataFrame()
    for ts_col, std_col in TUSHARE_COLUMN_MAP.items():
        if ts_col in df.columns:
            result[std_col] = df[ts_col]

    # 检查必需列
    required = ["日期", "开盘", "收盘", "最高", "最低", "成交量"]
    missing = [col for col in required if col not in result.columns]
    if missing:
        raise ValueError(f"Tushare 返回数据缺少必需列: {missing}")

    # 类型转换
    result["日期"] = pd.to_datetime(result["日期"])
    for col in ["开盘", "收盘", "最高", "最低"]:
        result[col] = result[col].astype(float)
    result["成交量"] = result["成交量"].astype(int)

    return result
