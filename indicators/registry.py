"""指标注册表 - 固定公式库核心"""

INDICATOR_REGISTRY = {
    "MA": {
        "name": "移动平均线",
        "description": "N日收盘价的简单移动平均",
        "type": "overlay",
        "params": [
            {
                "name": "周期",
                "key": "period",
                "type": "int",
                "default": 5,
                "min": 2,
                "max": 250,
                "step": 1,
            }
        ],
        "compute_func": "indicators.ma.compute_ma",
    },
    "EMA": {
        "name": "指数移动平均线",
        "description": "N日收盘价的指数加权移动平均",
        "type": "overlay",
        "params": [
            {
                "name": "周期",
                "key": "period",
                "type": "int",
                "default": 12,
                "min": 2,
                "max": 250,
                "step": 1,
            }
        ],
        "compute_func": "indicators.ma.compute_ema",
    },
    "MACD": {
        "name": "MACD指标",
        "description": "指数平滑异同移动平均线，包含DIF、DEA、MACD柱",
        "type": "subplot",
        "params": [
            {"name": "快线周期", "key": "fast", "type": "int", "default": 12, "min": 2, "max": 100},
            {"name": "慢线周期", "key": "slow", "type": "int", "default": 26, "min": 2, "max": 200},
            {"name": "信号周期", "key": "signal", "type": "int", "default": 9, "min": 2, "max": 50},
        ],
        "compute_func": "indicators.macd.compute_macd",
    },
    "KDJ": {
        "name": "KDJ指标",
        "description": "随机指标，包含K值、D值、J值",
        "type": "subplot",
        "params": [
            {"name": "周期", "key": "n", "type": "int", "default": 9, "min": 3, "max": 50},
            {"name": "K平滑", "key": "k", "type": "int", "default": 3, "min": 1, "max": 20},
            {"name": "D平滑", "key": "d", "type": "int", "default": 3, "min": 1, "max": 20},
        ],
        "compute_func": "indicators.kdj.compute_kdj",
    },
    "RSI": {
        "name": "相对强弱指标",
        "description": "衡量价格变动速度和幅度",
        "type": "subplot",
        "params": [
            {
                "name": "周期",
                "key": "period",
                "type": "int",
                "default": 14,
                "min": 2,
                "max": 50,
            }
        ],
        "compute_func": "indicators.rsi.compute_rsi",
    },
    "BOLL": {
        "name": "布林带",
        "description": "布林通道，包含中轨、上轨、下轨",
        "type": "overlay",
        "params": [
            {"name": "周期", "key": "period", "type": "int", "default": 20, "min": 2, "max": 100},
            {
                "name": "标准差倍数",
                "key": "std",
                "type": "float",
                "default": 2.0,
                "min": 1.0,
                "max": 4.0,
                "step": 0.1,
            },
        ],
        "compute_func": "indicators.boll.compute_boll",
    },
}

# 默认指标配置
DEFAULT_INDICATORS = [
    {"type": "MA", "params": {"period": 5}},
    {"type": "MA", "params": {"period": 15}},
    {"type": "MA", "params": {"period": 30}},
    {"type": "MA", "params": {"period": 60}},
]


def get_indicator_config(indicator_type: str) -> dict:
    """获取指标配置"""
    if indicator_type not in INDICATOR_REGISTRY:
        raise ValueError(f"未知指标类型: {indicator_type}")
    return INDICATOR_REGISTRY[indicator_type]


def compute_indicator(indicator_type: str, df, **params):
    """计算指定类型的指标

    Args:
        indicator_type: 指标类型，如 "MA", "MACD"
        df: DataFrame
        **params: 指标参数

    Returns:
        计算后的DataFrame
    """
    config = get_indicator_config(indicator_type)

    # 动态导入计算函数
    import importlib

    module_path, func_name = config["compute_func"].rsplit(".", 1)
    module = importlib.import_module(module_path)
    compute_func = getattr(module, func_name)

    return compute_func(df, **params)
