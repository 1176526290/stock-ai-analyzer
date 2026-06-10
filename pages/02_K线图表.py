"""页面2：K线图表与技术指标管理"""

import streamlit as st
from datetime import datetime

from visualization.kline_chart import create_kline_chart, get_ma_color
from indicators.registry import (
    INDICATOR_REGISTRY,
    DEFAULT_INDICATORS,
    compute_indicator,
)
from analysis.chip_distribution import calculate_chip_distribution
from analysis.support_resistance import calculate_support_resistance
from analysis.pattern_recognition import recognize_patterns
from ai.deepseek_client import DeepSeekClient
from ai.prompts import get_prompt
from ai.report_parser import prepare_ai_data
from storage.database import AnalysisDatabase
from utils.config import get_deepseek_api_key
from utils.helpers import generate_indicator_id


def _save_analysis_record(df, report_text):
    """保存分析记录到数据库"""
    try:
        record = {
            "stock_code": st.session_state.get("stock_code", "未知"),
            "analysis_date": datetime.now(),
            "data_summary": {
                "start": str(df["日期"].min()),
                "end": str(df["日期"].max()),
                "count": len(df),
            },
            "indicators_used": st.session_state.get("active_indicators", []),
            "ai_report": report_text,
            "user_notes": "",
        }
        db = AnalysisDatabase()
        record_id = db.save_record(record)
        st.success("分析记录已保存")
        return record_id
    except Exception as e:
        st.warning(f"保存记录失败: {e}")
        return None


st.title("📈 K线图与技术指标")

# 检查是否有数据
if st.session_state.get("data") is None:
    st.warning("请先在「数据输入」页面加载数据")
    if st.button("前往数据输入"):
        st.switch_page("pages/01_数据输入.py")
    st.stop()

df = st.session_state["data"]

# 初始化活跃指标（首次加载时添加默认指标）
if not st.session_state.get("active_indicators"):
    indicators = []
    for default_ind in DEFAULT_INDICATORS:
        ind_id = generate_indicator_id(default_ind["type"], default_ind["params"])
        indicators.append({
            "id": ind_id,
            "type": default_ind["type"],
            "params": default_ind["params"],
            "params_str": str(default_ind["params"]["period"]),
            "name": f"{default_ind['type']}{default_ind['params']['period']}",
            "col_name": f"{default_ind['type']}{default_ind['params']['period']}",
            "visible": True,
        })
    st.session_state["active_indicators"] = indicators

# ===== 计算所有活跃指标 =====
df_with_indicators = df.copy()
for ind in st.session_state["active_indicators"]:
    try:
        df_with_indicators = compute_indicator(ind["type"], df_with_indicators, **ind["params"])
    except Exception as e:
        st.warning(f"指标 {ind['name']} 计算失败: {e}")

# ===== 布局：左侧图表 + 右侧指标管理 =====
left_col, right_col = st.columns([7, 3])

with left_col:
    # 构建指标列表供绘图
    chart_indicators = []
    for ind in st.session_state["active_indicators"]:
        if ind.get("col_name") and ind["col_name"] in df_with_indicators.columns:
            chart_indicators.append({
                "name": ind["name"],
                "col_name": ind["col_name"],
                "color": get_ma_color(ind["col_name"]),
                "visible": ind.get("visible", True),
            })

    # 构建副图指标
    subplot = st.session_state.get("subplot_indicator")

    # 创建图表
    fig = create_kline_chart(
        df_with_indicators,
        indicators=chart_indicators,
        show_volume=True,
        subplot_indicator=subplot,
    )
    st.plotly_chart(fig, use_container_width=True)

    # 底部按钮
    col1, col2, col3 = st.columns([3, 3, 4])
    with col1:
        btn_ai = st.button("🤖 AI分析", type="primary", use_container_width=True)
    with col2:
        btn_save = st.button("💾 保存当前分析", use_container_width=True)
    with col3:
        if st.button("返回数据输入", use_container_width=True):
            st.switch_page("pages/01_数据输入.py")

    # ---- AI分析触发 ----
    if btn_ai:
        with st.spinner("正在计算技术分析数据..."):
            try:
                # 1. 计算分析数据
                chip_data = calculate_chip_distribution(df)
                sr_data = calculate_support_resistance(df)
                patterns = recognize_patterns(df)

                analysis_results = {
                    "chip_distribution": chip_data,
                    "support_resistance": sr_data,
                    "patterns": patterns,
                }

                # 2. 准备AI数据
                indicators_info = {}
                for ind in st.session_state["active_indicators"]:
                    indicators_info[ind["id"]] = {
                        "name": ind["name"],
                        "type": INDICATOR_REGISTRY[ind["type"]]["type"],
                        "col_name": ind.get("col_name"),
                    }
                # 副图指标
                if subplot:
                    indicators_info["subplot"] = {
                        "name": subplot["type"],
                        "type": "subplot",
                        "col_name": None,
                    }

                ai_data = prepare_ai_data(df_with_indicators, indicators_info, analysis_results)

                # 3. 调用AI API
                with st.spinner("AI正在生成分析报告..."):
                    try:
                        api_key = st.session_state.get("api_key") or get_deepseek_api_key()
                        client = DeepSeekClient(api_key=api_key)
                        prompt = get_prompt("L1")
                        report = client.analyze(ai_data, prompt)

                        st.session_state["ai_report"] = report
                        st.session_state["analysis_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        # 4. 保存到数据库
                        _save_analysis_record(df, report)

                        # 5. 跳转到分析页面
                        st.switch_page("pages/03_AI分析.py")

                    except ValueError as e:
                        st.error(f"API配置错误: {e}")
                        st.info("请在 .env 文件中配置 DEEPSEEK_API_KEY")
                    except ConnectionError as e:
                        st.error(f"网络连接错误: {e}")
                    except Exception as e:
                        st.error(f"AI分析出错: {e}")

            except Exception as e:
                import traceback
                st.error(f"分析数据计算失败: {e}\n\n{traceback.format_exc()}")

    # ---- 保存分析 ----
    if btn_save:
        if st.session_state.get("ai_report"):
            _save_analysis_record(df, st.session_state["ai_report"])
        else:
            st.warning("还没有分析报告，请先点击「AI分析」")

with right_col:
    st.subheader("指标管理")

    # 1. 默认均线开关
    st.markdown("**均线设置**")
    for ind in st.session_state["active_indicators"]:
        if ind["type"] == "MA" and ind["params"]["period"] in [5, 15, 30, 60]:
            visible = st.checkbox(
                ind["name"],
                value=ind.get("visible", True),
                key=f"show_{ind['id']}",
            )
            ind["visible"] = visible

    # 2. 副图指标选择（单选）
    st.markdown("**副图指标**")
    current_subplot = st.session_state.get("subplot_indicator")
    current_subplot_type = current_subplot["type"] if current_subplot else "无"

    subplot_options = ["无", "MACD", "KDJ", "RSI"]
    subplot_index = 0
    if current_subplot_type in subplot_options:
        subplot_index = subplot_options.index(current_subplot_type)

    selected_subplot = st.selectbox(
        "选择副图指标",
        subplot_options,
        index=subplot_index,
        key="subplot_selector",
    )

    if selected_subplot == "无":
        st.session_state["subplot_indicator"] = None
    else:
        # 计算副图指标数据
        try:
            temp_df = df.copy()
            if selected_subplot == "MACD":
                temp_df = compute_indicator("MACD", temp_df, fast=12, slow=26, signal=9)
            elif selected_subplot == "KDJ":
                temp_df = compute_indicator("KDJ", temp_df, n=9, k=3, d=3)
            elif selected_subplot == "RSI":
                temp_df = compute_indicator("RSI", temp_df, period=14)

            st.session_state["subplot_indicator"] = {
                "type": selected_subplot,
            }
            # 合并计算后的数据
            for col in temp_df.columns:
                if col not in df_with_indicators.columns:
                    df_with_indicators[col] = temp_df[col]
        except Exception as e:
            st.warning(f"{selected_subplot} 计算失败: {e}")

    st.divider()

    # 3. 添加自定义指标
    st.markdown("**添加自定义指标**")
    indicator_type = st.selectbox(
        "选择指标类型",
        list(INDICATOR_REGISTRY.keys()),
        key="add_indicator_type",
    )

    if indicator_type:
        indicator_config = INDICATOR_REGISTRY[indicator_type]
        params = {}
        for param in indicator_config["params"]:
            if param["type"] == "int":
                params[param["key"]] = st.number_input(
                    param["name"],
                    min_value=param["min"],
                    max_value=param["max"],
                    value=param["default"],
                    step=param.get("step", 1),
                    key=f"param_{param['key']}",
                )
            elif param["type"] == "float":
                params[param["key"]] = st.number_input(
                    param["name"],
                    min_value=param["min"],
                    max_value=param["max"],
                    value=param["default"],
                    step=param.get("step", 0.1),
                    key=f"param_{param['key']}",
                    format="%.1f",
                )

        if st.button("添加到图表", key="btn_add_indicator", use_container_width=True):
            # 检查是否已存在相同指标
            exists = False
            for ind in st.session_state["active_indicators"]:
                if ind["type"] == indicator_type and ind["params"] == params:
                    exists = True
                    break

            if not exists:
                ind_id = generate_indicator_id(indicator_type, params)

                if indicator_type == "MA":
                    col_name = f"MA{params['period']}"
                    name = f"MA{params['period']}"
                    params_str = str(params["period"])
                elif indicator_type == "EMA":
                    col_name = f"EMA{params['period']}"
                    name = f"EMA{params['period']}"
                    params_str = str(params["period"])
                else:
                    col_name = indicator_type
                    name = indicator_type
                    params_str = ",".join([f"{k}={v}" for k, v in params.items()])

                st.session_state["active_indicators"].append({
                    "id": ind_id,
                    "type": indicator_type,
                    "params": params,
                    "params_str": params_str,
                    "name": name,
                    "col_name": col_name,
                    "visible": True,
                })

                # 立即计算并合并
                try:
                    merged = compute_indicator(indicator_type, df_with_indicators, **params)
                    df_with_indicators.update(merged)
                except Exception as e:
                    st.warning(f"指标 {indicator_type} 计算异常: {e}")

                st.rerun()
            else:
                st.info("该指标已存在")

    st.divider()

    # 4. 当前活跃指标列表
    st.markdown("**当前指标**")
    if not st.session_state["active_indicators"]:
        st.caption("暂无指标")
    else:
        # 过滤掉默认展示的MA指标（在顶部已展示）
        custom_indicators = [
            ind for ind in st.session_state["active_indicators"]
            if not (ind["type"] == "MA" and ind["params"]["period"] in [5, 15, 30, 60])
        ]

        if not custom_indicators:
            st.caption("仅展示默认均线")

        for indicator in custom_indicators:
            col1, col2, col3 = st.columns([4, 1, 1])
            with col1:
                if indicator["type"] == "MA":
                    display_name = f"MA{indicator['params']['period']}"
                elif indicator["type"] == "EMA":
                    display_name = f"EMA{indicator['params']['period']}"
                else:
                    display_name = f"{indicator['type']}({indicator['params_str']})"
                st.text(display_name)
            with col2:
                visible = st.checkbox(
                    "显",
                    value=indicator.get("visible", True),
                    key=f"vis_{indicator['id']}",
                )
                indicator["visible"] = visible
            with col3:
                if st.button("×", key=f"del_{indicator['id']}"):
                    st.session_state["active_indicators"] = [
                        ind for ind in st.session_state["active_indicators"]
                        if ind["id"] != indicator["id"]
                    ]
                    st.rerun()
