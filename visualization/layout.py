"""图表布局工具"""

import plotly.graph_objects as go


def configure_layout(fig, height: int = 650):
    """配置图表通用布局"""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
        dragmode="pan",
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
    return fig
