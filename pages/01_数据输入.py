"""页面1：数据输入"""

import os
import pandas as pd
import streamlit as st
from datetime import datetime
from data.data_loader import (
    load_from_stock_code,
    load_from_pasted_text,
    load_from_file,
    load_from_tushare,
)


def _reset_analysis_state():
    """重置分析相关状态"""
    st.session_state["active_indicators"] = []
    st.session_state["subplot_indicator"] = None
    st.session_state["ai_report"] = None
    st.session_state["analysis_time"] = None


st.title("📥 股票数据输入")

# 使用Tab实现四种输入方式切换
tab1, tab2, tab3, tab4 = st.tabs(["🔍 股票代码", "📋 粘贴数据", "📁 上传文件", "🔄 Tushare"])

with tab1:
    col1, col2, col3 = st.columns([3, 2, 1])
    with col1:
        stock_code = st.text_input(
            "输入股票代码",
            placeholder="例如: 000001, 600519",
            key="input_stock_code",
        )
    with col2:
        period = st.selectbox(
            "时间范围",
            ["近3月", "近6月", "近1年", "近3年", "近5年"],
            key="input_period",
        )
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        btn_fetch = st.button("获取数据", key="btn_fetch", type="primary", use_container_width=True)

    if btn_fetch:
        if not stock_code:
            st.error("请输入股票代码")
        else:
            with st.spinner("正在获取数据..."):
                result = load_from_stock_code(stock_code, period)
            if result["success"]:
                st.session_state["data"] = result["data"]
                st.session_state["stock_code"] = stock_code
                _reset_analysis_state()
                st.success(f"数据加载成功！共 {len(result['data'])} 条记录")
            else:
                st.error(result["error"])

with tab2:
    pasted_data = st.text_area(
        "粘贴数据",
        height=200,
        placeholder="格式: 日期,开盘,收盘,最高,最低,成交量\n2024-01-01,10.0,10.5,10.8,9.8,100000\n支持CSV或制表符分隔格式",
        key="input_pasted",
    )

    if st.button("解析数据", key="btn_parse", type="primary"):
        if not pasted_data.strip():
            st.error("粘贴内容为空")
        else:
            with st.spinner("正在解析数据..."):
                result = load_from_pasted_text(pasted_data)
            if result["success"]:
                st.session_state["data"] = result["data"]
                st.session_state["stock_code"] = "粘贴数据"
                _reset_analysis_state()
                st.success(f"数据解析成功！共 {len(result['data'])} 条记录")
            else:
                st.error(result["error"])

with tab3:
    uploaded_file = st.file_uploader(
        "选择文件",
        type=["csv", "xlsx"],
        help="支持CSV和Excel格式，文件需包含：日期、开盘、收盘、最高、最低、成交量",
        key="input_file",
    )

    if uploaded_file is not None:
        with st.spinner("正在读取文件..."):
            result = load_from_file(uploaded_file)
        if result["success"]:
            st.session_state["data"] = result["data"]
            st.session_state["stock_code"] = uploaded_file.name
            _reset_analysis_state()
            st.success(f"文件读取成功！共 {len(result['data'])} 条记录")
        else:
            st.error(result["error"])

with tab4:
    st.markdown("**Tushare 数据获取**")
    st.caption("通过 Tushare API 获取 A 股历史行情数据，需要先在 https://tushare.pro 注册获取 token")

    # 优先从侧边栏获取 token，否则手动输入
    saved_tushare_token = st.session_state.get("tushare_token", "")

    col1, col2 = st.columns([3, 2])
    with col1:
        ts_token = st.text_input(
            "Tushare Token",
            type="password",
            value=saved_tushare_token,
            placeholder="输入你的 Tushare token",
            help="在 https://tushare.pro 注册后，进入个人主页获取 token",
            key="input_ts_token",
        )
    with col2:
        ts_code = st.text_input(
            "股票代码",
            placeholder="例如: 000001, 600519",
            value=st.session_state.get("ts_stock_code", ""),
            key="input_ts_code",
        )

    col1, col2 = st.columns(2)
    with col1:
        ts_start = st.date_input(
            "开始日期",
            value=datetime.now().replace(year=datetime.now().year - 1),
            key="input_ts_start",
        )
    with col2:
        ts_end = st.date_input(
            "结束日期",
            value=datetime.now(),
            key="input_ts_end",
        )

    # 是否保存到本地
    save_to_local = st.checkbox("获取后保存到本地文件", value=False, key="input_ts_save")

    col1, col2 = st.columns([1, 5])
    with col1:
        btn_ts = st.button("获取数据", key="btn_ts", type="primary", use_container_width=True)

    if btn_ts:
        if not ts_token:
            st.error("请输入 Tushare Token")
        elif not ts_code:
            st.error("请输入股票代码")
        else:
            # 保存 token 到 session_state（去除空白）
            ts_token = ts_token.strip()
            st.session_state["tushare_token"] = ts_token
            st.session_state["ts_stock_code"] = ts_code

            # 确定保存路径（使用绝对路径）
            save_path = ""
            if save_to_local:
                ts_code_clean = ts_code.strip().replace(".", "_")
                save_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "examples"))
                save_path = os.path.join(save_dir, f"tushare_{ts_code_clean}.csv")

            with st.spinner("正在通过 Tushare 获取数据..."):
                result = load_from_tushare(
                    token=ts_token,
                    stock_code=ts_code,
                    start_date=ts_start.strftime("%Y%m%d"),
                    end_date=ts_end.strftime("%Y%m%d"),
                    save_path=save_path if save_to_local else "",
                )

            if result["success"]:
                st.session_state["data"] = result["data"]
                stock_label = f"Tushare-{ts_code}"
                st.session_state["stock_code"] = stock_label
                st.session_state["last_save_path"] = save_path if save_to_local else ""
                _reset_analysis_state()
                msg = f"数据获取成功！共 {len(result['data'])} 条记录"
                if result.get("saved_msg"):
                    msg += result["saved_msg"]
                st.success(msg)
                if save_to_local and save_path:
                    st.info(f"📁 文件已保存到：`{save_path}`")
            else:
                st.error(result["error"])

# 数据预览区域（共用）
st.divider()

if st.session_state.get("data") is not None:
    df = st.session_state["data"]
    st.subheader("数据预览")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("数据量", f"{len(df)} 天")
    with col2:
        st.metric("开始日期", df["日期"].min().strftime("%Y-%m-%d"))
    with col3:
        st.metric("结束日期", df["日期"].max().strftime("%Y-%m-%d"))
    with col4:
        price_range = f"{df['最低'].min():.2f} - {df['最高'].max():.2f}"
        st.metric("价格区间", price_range)

    st.dataframe(
        df.head(20).style.format({
            "开盘": "{:.2f}",
            "收盘": "{:.2f}",
            "最高": "{:.2f}",
            "最低": "{:.2f}",
            "成交量": "{:,}",
        }),
        use_container_width=True,
        hide_index=True,
    )

    col1, col2, col3 = st.columns([2, 2, 6])
    with col1:
        if st.button("开始分析 →", type="primary", use_container_width=True):
            st.switch_page("pages/02_K线图表.py")
    with col2:
        if st.button("清空数据", use_container_width=True):
            st.session_state["data"] = None
            st.session_state["stock_code"] = ""
            st.session_state["active_indicators"] = []
            st.session_state["subplot_indicator"] = None
            st.session_state["ai_report"] = None
            st.rerun()
else:
    st.info("请通过上方三种方式之一输入股票数据")

# ===== 已保存数据文件浏览 =====
st.divider()
st.subheader("📂 已保存的数据文件")

examples_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "examples"))
if os.path.exists(examples_dir):
    csv_files = [f for f in os.listdir(examples_dir) if f.endswith(".csv")]
    if csv_files:
        # 按修改时间排序
        csv_files.sort(key=lambda f: os.path.getmtime(os.path.join(examples_dir, f)), reverse=True)

        for f in csv_files:
            filepath = os.path.join(examples_dir, f)
            fsize = os.path.getsize(filepath)
            fmtime = datetime.fromtimestamp(os.path.getmtime(filepath)).strftime("%m-%d %H:%M")

            c1, c2, c3, c4, c5 = st.columns([3, 1.5, 2, 0.5, 2])
            with c1:
                st.write(f"📄 {f}")
            with c2:
                st.caption(f"{fsize/1024:.1f} KB")
            with c3:
                st.caption(fmtime)
            with c5:
                btn_key = f"load_saved_{f}"
                if st.button("加载", key=btn_key, use_container_width=True):
                    try:
                        df_load = pd.read_csv(filepath)
                        from data.data_loader import _process_dataframe
                        result = _process_dataframe(df_load)
                        if result["success"]:
                            st.session_state["data"] = result["data"]
                            st.session_state["stock_code"] = f"本地-{f}"
                            _reset_analysis_state()
                            st.success(f"已加载 {f}，共 {len(result['data'])} 条记录")
                            st.rerun()
                        else:
                            st.error(f"数据格式错误: {result.get('error', '未知错误')}")
                    except Exception as e:
                        st.error(f"加载失败: {e}")
    else:
        st.caption("暂无已保存的数据文件，使用 Tushare 获取数据时勾选「获取后保存到本地文件」即可生成")
else:
    st.caption("暂无已保存的数据文件")
    os.makedirs(examples_dir, exist_ok=True)
