"""AI输出解析与格式化"""

import re


def parse_report_sections(report_text: str) -> dict:
    """将AI报告的Markdown文本解析为结构化段落

    Returns:
        {
            "sections": [
                {"title": "趋势判断", "content": "..."},
                ...
            ],
            "full_text": "原始完整文本"
        }
    """
    sections = []
    # 匹配 ## 标题
    pattern = r"^##\s+(.+?)$"
    lines = report_text.split("\n")

    current_title = None
    current_content = []

    for line in lines:
        match = re.match(pattern, line)
        if match:
            if current_title:
                sections.append({
                    "title": current_title,
                    "content": "\n".join(current_content).strip(),
                })
            current_title = match.group(1).strip()
            current_content = []
        else:
            current_content.append(line)

    # 最后一段
    if current_title:
        sections.append({
            "title": current_title,
            "content": "\n".join(current_content).strip(),
        })

    return {
        "sections": sections,
        "full_text": report_text,
    }


def prepare_ai_data(df, indicators: dict, analysis_results: dict) -> dict:
    """准备AI分析所需的数据

    Args:
        df: 标准格式DataFrame
        indicators: 活跃指标信息 {indicator_id: {"name": ..., "type": ..., "data": ...}}
        analysis_results: 分析模块计算结果

    Returns:
        格式化的数据字典，用于填充提示词模板
    """
    last_close = df["收盘"].iloc[-1]
    first_close = df["收盘"].iloc[0]
    change_pct = ((last_close - first_close) / first_close) * 100

    # 技术指标摘要
    indicators_summary = ""
    for key, ind in indicators.items():
        if ind["type"] == "overlay":
            col = ind.get("col_name", key)
            if col in df.columns:
                latest_val = df[col].iloc[-1]
                indicators_summary += f"- {ind['name']}: {latest_val:.2f}\n"

    # 指标表格
    indicators_table = "| 指标名称 | 最新值 |\n|---------|-------|\n"
    for key, ind in indicators.items():
        col = ind.get("col_name", key)
        if col in df.columns:
            latest_val = df[col].iloc[-1]
            indicators_table += f"| {ind['name']} | {latest_val:.2f} |\n"

    # 筹码分布
    chip = analysis_results.get("chip_distribution", {})
    profit_ratio = chip.get("profit_ratio", "--")
    dense_price = chip.get("dense_zone", "--")

    # 支撑压力
    sr = analysis_results.get("support_resistance", {})
    support_levels = sr.get("support_levels", [])
    resistance_levels = sr.get("resistance_levels", [])
    support_str = ", ".join(
        [f"{s['price']}" for s in support_levels if isinstance(s, dict)]
    ) or "无"
    resistance_str = ", ".join(
        [f"{r['price']}" for r in resistance_levels if isinstance(r, dict)]
    ) or "无"

    # 近期数据表
    recent_data = df.tail(30)
    recent_data["日期"] = recent_data["日期"].dt.strftime("%Y-%m-%d")
    recent_data_table = recent_data.to_string(index=False)

    # 指标走势
    indicators_trend = ""
    for key, ind in indicators.items():
        col = ind.get("col_name", key)
        if col in df.columns and len(df) > 5:
            recent_vals = df[col].tail(5).values
            if recent_vals[-1] > recent_vals[0]:
                trend = "上升"
            elif recent_vals[-1] < recent_vals[0]:
                trend = "下降"
            else:
                trend = "持平"
            indicators_trend += f"- {ind['name']}（{trend}），当前值: {recent_vals[-1]:.2f}\n"

    return {
        "date_range": f"{df['日期'].min().strftime('%Y-%m-%d')} 至 {df['日期'].max().strftime('%Y-%m-%d')}",
        "total_days": str(len(df)),
        "last_close": f"{last_close:.2f}",
        "high_price": f"{df['最高'].max():.2f}",
        "low_price": f"{df['最低'].min():.2f}",
        "change_percent": f"{change_pct:.2f}",
        "indicators_summary": indicators_summary or "暂无已添加的指标",
        "indicators_table": indicators_table,
        "indicators_trend": indicators_trend or "暂无已添加的指标",
        "profit_ratio": str(profit_ratio),
        "dense_price": str(dense_price),
        "support_levels": support_str,
        "resistance_levels": resistance_str,
        "recent_data_table": recent_data_table,
    }
