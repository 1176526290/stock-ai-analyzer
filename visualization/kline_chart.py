"""K线图绘制模块"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots


# K线颜色配置
UP_COLOR = "#ef5350"       # 涨（红色，A股惯例）
DOWN_COLOR = "#26a69a"     # 跌（绿色，A股惯例）
VOLUME_UP_COLOR = "rgba(239, 83, 80, 0.5)"
VOLUME_DOWN_COLOR = "rgba(38, 166, 154, 0.5)"


def create_kline_chart(df, indicators=None, show_volume=True,
                       subplot_indicator=None, show_volume_on_main=False):
    """创建K线图

    Args:
        df: 标准格式DataFrame
        indicators: 主图指标列表 [{"name": "MA5", "col_name": "MA5", "color": "blue", "visible": True}, ...]
        show_volume: 是否显示成交量（默认True）
        subplot_indicator: 副图指标 {"type": "MACD", "data": {...}}
        show_volume_on_main: 成交量是否叠加在主图

    Returns:
        Plotly Figure对象
    """
    if indicators is None:
        indicators = []

    # 确定子图布局
    n_subplots = 1  # 主图K线
    row_heights = [0.6]
    subplot_types = [{"type": "candlestick"}]

    if show_volume and not show_volume_on_main:
        n_subplots += 1
        row_heights.append(0.2)
        subplot_types.append({"type": "bar", "name": "成交量"})

    if subplot_indicator:
        n_subplots += 1
        row_heights.append(0.2)
        subplot_types.append({"type": "scatter", "name": subplot_indicator.get("type", "指标")})

    # 创建subplots
    fig = make_subplots(
        rows=n_subplots,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=row_heights,
    )

    # ---- 主图：K线 ----
    colors = [UP_COLOR if row["收盘"] >= row["开盘"] else DOWN_COLOR for _, row in df.iterrows()]

    fig.add_trace(
        go.Candlestick(
            x=df["日期"],
            open=df["开盘"],
            high=df["最高"],
            low=df["最低"],
            close=df["收盘"],
            name="K线",
            increasing_line_color=UP_COLOR,
            decreasing_line_color=DOWN_COLOR,
            showlegend=False,
            hoverinfo="text",
            hovertext=_create_hover_text(df),
        ),
        row=1,
        col=1,
    )

    # ---- 主图：均线等叠加指标 ----
    for ind in indicators:
        if ind.get("col_name") and ind["col_name"] in df.columns:
            visible = ind.get("visible", True)
            fig.add_trace(
                go.Scatter(
                    x=df["日期"],
                    y=df[ind["col_name"]],
                    name=ind["name"],
                    line=dict(color=ind.get("color", "blue"), width=1.5),
                    visible=visible,
                ),
                row=1,
                col=1,
            )

    # ---- 主图：布林带填充 ----
    if "BOLL_UPPER" in df.columns and "BOLL_LOWER" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["日期"],
                y=df["BOLL_UPPER"],
                name="布林上轨",
                line=dict(color="rgba(0,0,0,0)", width=0),
                showlegend=False,
            ),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["日期"],
                y=df["BOLL_LOWER"],
                name="布林下轨",
                line=dict(color="rgba(0,0,0,0)", width=0),
                fill="tonexty",
                fillcolor="rgba(0,128,255,0.08)",
                showlegend=False,
            ),
            row=1, col=1,
        )

    current_row = 2

    # ---- 成交量（副图1） ----
    if show_volume and not show_volume_on_main:
        vol_colors = [VOLUME_UP_COLOR if row["收盘"] >= row["开盘"] else VOLUME_DOWN_COLOR for _, row in df.iterrows()]
        fig.add_trace(
            go.Bar(
                x=df["日期"],
                y=df["成交量"],
                name="成交量",
                marker_color=vol_colors,
                marker_line_width=0,
            ),
            row=current_row,
            col=1,
        )
        current_row += 1

    # ---- 副图指标（副图2） ----
    if subplot_indicator:
        _add_subplot_indicator(fig, df, subplot_indicator, current_row)
        current_row += 1

    # ---- 布局设置 ----
    fig.update_layout(
        height=650,
        margin=dict(l=10, r=10, t=30, b=10),
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
        dragmode="pan",  # 默认平移
        template="plotly_white",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=10),
        ),
    )

    # X轴
    fig.update_xaxes(
        title_text="日期",
        rangeslider_visible=False,
        row=n_subplots,
        col=1,
    )

    # 隐藏中间子图的x轴标签
    for i in range(1, n_subplots):
        fig.update_xaxes(showticklabels=False, row=i, col=1)

    # Y轴
    fig.update_yaxes(title_text="价格", row=1, col=1, side="right")
    if show_volume and not show_volume_on_main:
        fig.update_yaxes(title_text="成交量", row=2, col=1, side="right")

    return fig


def _create_hover_text(df):
    """生成悬停文本"""
    texts = []
    for _, row in df.iterrows():
        text = (
            f"日期: {row['日期'].strftime('%Y-%m-%d')}<br>"
            f"开盘: {row['开盘']:.2f}<br>"
            f"收盘: {row['收盘']:.2f}<br>"
            f"最高: {row['最高']:.2f}<br>"
            f"最低: {row['最低']:.2f}<br>"
            f"成交量: {row['成交量']:,}"
        )
        texts.append(text)
    return texts


def _add_subplot_indicator(fig, df, subplot_indicator, row):
    """添加副图指标到指定row"""
    ind_type = subplot_indicator.get("type", "")

    if ind_type == "MACD":
        if all(col in df.columns for col in ["DIF", "DEA", "MACD"]):
            fig.add_trace(
                go.Scatter(x=df["日期"], y=df["DIF"], name="DIF",
                           line=dict(color="blue", width=1.5)),
                row=row, col=1,
            )
            fig.add_trace(
                go.Scatter(x=df["日期"], y=df["DEA"], name="DEA",
                           line=dict(color="orange", width=1.5)),
                row=row, col=1,
            )
            # MACD柱
            colors = [UP_COLOR if v >= 0 else DOWN_COLOR for v in df["MACD"]]
            fig.add_trace(
                go.Bar(x=df["日期"], y=df["MACD"], name="MACD",
                       marker_color=colors, marker_line_width=0),
                row=row, col=1,
            )

    elif ind_type == "KDJ":
        for col_name, color, name in [("K", "blue", "K"), ("D", "orange", "D"), ("J", "purple", "J")]:
            if col_name in df.columns:
                fig.add_trace(
                    go.Scatter(x=df["日期"], y=df[col_name], name=name,
                               line=dict(color=color, width=1.5)),
                    row=row, col=1,
                )
        fig.add_hline(y=80, line_dash="dash", line_color="red", opacity=0.3, row=row, col=1)
        fig.add_hline(y=20, line_dash="dash", line_color="green", opacity=0.3, row=row, col=1)

    elif ind_type == "RSI":
        if "RSI" in df.columns:
            fig.add_trace(
                go.Scatter(x=df["日期"], y=df["RSI"], name="RSI",
                           line=dict(color="purple", width=1.5)),
                row=row, col=1,
            )
            fig.add_hline(y=70, line_dash="dash", line_color="red", opacity=0.3, row=row, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", opacity=0.3, row=row, col=1)

    fig.update_yaxes(side="right", row=row, col=1)


MA_COLORS = {
    "MA5": "#2196F3",
    "MA10": "#4CAF50",
    "MA15": "#FF9800",
    "MA20": "#9C27B0",
    "MA30": "#F44336",
    "MA60": "#607D8B",
    "MA120": "#795548",
    "MA250": "#000000",
}


def get_ma_color(ma_name: str) -> str:
    """获取均线颜色"""
    return MA_COLORS.get(ma_name, "#666666")
