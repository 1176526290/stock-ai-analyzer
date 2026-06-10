"""指标叠加绘制工具"""

import plotly.graph_objects as go


def add_overlay_indicator(fig, df, col_name: str, name: str, color: str = "blue",
                          row: int = 1, visible: bool = True):
    """在主图叠加指标线"""
    if col_name not in df.columns:
        return fig

    fig.add_trace(
        go.Scatter(
            x=df["日期"],
            y=df[col_name],
            name=name,
            line=dict(color=color, width=1.5),
            visible=visible,
        ),
        row=row,
        col=1,
    )
    return fig
