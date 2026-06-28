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
from data.data_preprocessor import DataPreprocessor
from data.data_validator import validate_data
from utils.config import get_deepseek_api_key


def _reset_analysis_state():
    """重置分析相关状态"""
    st.session_state["active_indicators"] = []
    st.session_state["subplot_indicator"] = None
    st.session_state["ai_report"] = None
    st.session_state["analysis_time"] = None
    st.session_state["raw_data"] = None


def _get_api_key():
    """获取 API Key，优先从 session_state，其次从 .env"""
    api_key = st.session_state.get("api_key", "")
    if not api_key:
        try:
            api_key = get_deepseek_api_key()
        except Exception:
            api_key = ""
    return api_key


def _display_preprocess_plan(plan: dict):
    """展示 AI 识别结果，供用户确认"""
    confidence = plan.get("confidence", "low")
    if confidence == "high":
        st.success(f"🔍 置信度: 高")
    elif confidence == "medium":
        st.warning(f"🔍 置信度: 中")
    else:
        st.error(f"🔍 置信度: 低（建议检查映射结果）")

    # 列映射对照表
    mapping = plan.get("column_mapping", {})
    if mapping:
        st.markdown("**列映射对照**")
        mapping_data = [{"原始列": orig, "→ 标准列": target} for orig, target in mapping.items()]
        st.dataframe(mapping_data, use_container_width=True, hide_index=True)

    # 数据转换说明
    transforms = plan.get("transformations", [])
    if transforms:
        st.markdown("**数据转换**")
        for t in transforms:
            c1, c2 = st.columns([8, 2])
            with c1:
                st.info(f"📌 {t.get('reason', '')}")
            with c2:
                st.code(t.get("expression", ""), language="python")

    # 多余列
    drop_cols = plan.get("drop_columns", [])
    if drop_cols:
        st.markdown(f"**将忽略的列**: {', '.join(drop_cols)}")

    # AI 说明
    notes = plan.get("notes", "")
    if notes:
        st.caption(f"💡 AI 说明: {notes}")


def _run_ai_preprocessing_flow(preprocessor: DataPreprocessor, df: pd.DataFrame):
    """AI 预处理全流程（分析 → 生成方案 → 展示结果）"""
    status_placeholder = st.empty()

    try:
        # Step 1: 分析数据格式
        status_placeholder.info("🤖 AI 正在分析数据格式...")
        analysis = preprocessor.analyze(df)

        # Step 2: 生成转换方案
        status_placeholder.info("📝 AI 正在生成转换方案...")
        plan = preprocessor.generate_plan(analysis)

        # 存入 session_state 供 UI 展示
        st.session_state["_current_plan"] = plan
        st.session_state["_raw_data_for_plan"] = df

        status_placeholder.success("✅ AI 识别完成")
        st.rerun()

    except Exception as e:
        status_placeholder.error(
            f"❌ AI 预处理失败: {str(e)}\n\n"
            "已切换到手动模式，您可以直接使用数据或调整格式后重试。"
        )
        print(f"[AI预处理] 失败降级: {e}")


def _execute_plan_and_redirect(preprocessor: DataPreprocessor, df: pd.DataFrame, plan: dict):
    """执行转换 → 更新 session_state → 跳转至 K线图页面"""
    status_placeholder = st.empty()

    try:
        status_placeholder.info("⚙️  正在执行数据转换...")

        # 执行转换
        result_df = preprocessor.execute_plan(df, plan)

        # 校验转换结果
        validation = validate_data(result_df)
        if not validation["is_valid"]:
            errors = "；".join(validation["errors"])
            status_placeholder.error(
                f"转换后数据校验不通过: {errors}\n\n请检查 AI 映射方案是否正确。"
            )
            return

        # 存入缓存
        preprocessor.set_cached_plan(df.columns.tolist(), plan)

        # 更新 session_state
        st.session_state["data"] = result_df
        st.session_state["ai_preprocess_applied"] = True

        # 清理临时状态
        st.session_state.pop("_current_plan", None)
        st.session_state.pop("_raw_data_for_plan", None)

        status_placeholder.success("✅ 数据转换完成！")

        # 跳转到 K线图页面
        st.switch_page("pages/02_K线图表.py")

    except Exception as e:
        status_placeholder.error(
            f"❌ 数据转换失败: {str(e)}\n\n"
            "已保留原始数据，您可以手动调整格式后重试，或关闭 AI 智能识别使用默认映射。"
        )
        print(f"[AI预处理] 执行转换失败: {e}")


def _render_ai_preprocessing_section(df: pd.DataFrame):
    """渲染 AI 智能数据识别区域"""
    api_key = _get_api_key()
    enable_ai = st.toggle(
        "启用 AI 智能识别",
        value=True,
        help="开启后，AI 会自动分析数据格式并建议列映射方案。"
            "如果数据结构复杂（如列名不规范），建议开启此功能。",
    )

    if enable_ai:
        if not api_key:
            st.warning("⚠️ 请先在侧边栏配置 DeepSeek API Key 以使用 AI 智能识别")
        else:
            cols_hash = DataPreprocessor._hash_columns(df.columns.tolist())
            preprocessor = DataPreprocessor(api_key)
            cached_plan = preprocessor.get_cached_plan(df.columns.tolist())

            # 检查是否有刚生成的 plan 在 session_state 中
            session_plan = st.session_state.get("_current_plan")

            if session_plan is not None:
                st.success("✅ AI 识别完成，请确认以下映射方案：")
                _display_preprocess_plan(session_plan)

                col_confirm, col_cancel = st.columns(2)
                raw_df = st.session_state.get("_raw_data_for_plan", df)
                with col_confirm:
                    if st.button("✔ 确认并应用", key=f"apply_plan_{cols_hash}", use_container_width=True):
                        _execute_plan_and_redirect(preprocessor, raw_df, session_plan)
                with col_cancel:
                    if st.button("取消", key=f"cancel_plan_{cols_hash}", use_container_width=True):
                        st.session_state.pop("_current_plan", None)
                        st.session_state.pop("_raw_data_for_plan", None)
                        st.rerun()

            elif cached_plan:
                st.info(f"📋 已找到缓存的映射方案（置信度: {cached_plan['confidence']}）")
                _display_preprocess_plan(cached_plan)

                col_confirm, col_clear = st.columns(2)
                with col_confirm:
                    if st.button("✔ 确认并应用", key=f"apply_cached_{cols_hash}", use_container_width=True):
                        _execute_plan_and_redirect(preprocessor, df, cached_plan)
                with col_clear:
                    if st.button("🔄 重新识别", key=f"reanalyze_{cols_hash}", use_container_width=True):
                        preprocessor.clear_cache(df.columns.tolist())
                        st.rerun()
            else:
                st.info("💡 点击下方按钮让 AI 自动识别数据列映射关系")
                if st.button("🤖 AI 智能识别格式", type="primary", key=f"ai_recognize_{cols_hash}", use_container_width=True):
                    _run_ai_preprocessing_flow(preprocessor, df)
    else:
        st.caption("AI 智能识别已关闭，将使用默认列名映射。如果数据格式不规范，建议开启此功能。")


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
                st.session_state["raw_data"] = None
                st.session_state["stock_code"] = "粘贴数据"
                _reset_analysis_state()
                st.success(f"数据解析成功！共 {len(result['data'])} 条记录")
            elif result.get("raw_data") is not None:
                # 列映射失败，但保留了原始数据 — 交给 AI 智能识别
                st.session_state["raw_data"] = result["raw_data"]
                st.session_state["data"] = None
                st.session_state["stock_code"] = "粘贴数据(待识别)"
                _reset_analysis_state()
                st.warning(f"默认列映射未能识别数据格式，已启用 AI 智能识别")
                st.info("请滚动到下方「智能数据识别」区域，使用 AI 自动识别列映射关系")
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
            st.session_state["raw_data"] = None
            st.session_state["stock_code"] = uploaded_file.name
            _reset_analysis_state()
            st.success(f"文件读取成功！共 {len(result['data'])} 条记录")
        elif result.get("raw_data") is not None:
            # 列映射失败，但保留了原始数据 — 交给 AI 智能识别
            st.session_state["raw_data"] = result["raw_data"]
            st.session_state["data"] = None
            st.session_state["stock_code"] = f"{uploaded_file.name}(待识别)"
            _reset_analysis_state()
            st.warning(f"默认列映射未能识别数据格式，已启用 AI 智能识别")
            st.info("请滚动到下方「智能数据识别」区域，使用 AI 自动识别列映射关系")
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

    # ─── AI 预处理区域 ─────────────────────────
    st.divider()
    st.subheader("🤖 智能数据识别")
    _render_ai_preprocessing_section(df)

    st.divider()

    col1, col2, col3 = st.columns([2, 2, 6])
    with col1:
        if st.button("开始分析 →", type="primary", use_container_width=True):
            st.switch_page("pages/02_K线图表.py")
    with col2:
        if st.button("清空数据", use_container_width=True):
            st.session_state["data"] = None
            st.session_state["raw_data"] = None
            st.session_state["stock_code"] = ""
            st.session_state["active_indicators"] = []
            st.session_state["subplot_indicator"] = None
            st.session_state["ai_report"] = None
            st.session_state.pop("_current_plan", None)
            st.session_state.pop("_raw_data_for_plan", None)
            st.session_state["ai_preprocess_cache"] = {}
            st.rerun()

elif st.session_state.get("raw_data") is not None:
    # ─── 原始数据预览（列映射失败，待 AI 识别） ──
    df = st.session_state["raw_data"]
    st.subheader("原始数据预览")
    st.caption("当前数据格式未能自动识别，请使用下方的 AI 智能识别功能进行列映射")

    st.dataframe(
        df.head(20),
        use_container_width=True,
        hide_index=True,
    )

    # 显示列名信息
    st.caption(f"检测到列名: {', '.join(list(df.columns))}")

    # ─── AI 预处理区域 ─────────────────────────
    st.divider()
    st.subheader("🤖 智能数据识别")
    _render_ai_preprocessing_section(df)

    st.divider()

    col1, col2 = st.columns([2, 8])
    with col1:
        if st.button("清空数据", use_container_width=True):
            st.session_state["raw_data"] = None
            st.session_state["data"] = None
            st.session_state["stock_code"] = ""
            st.session_state["active_indicators"] = []
            st.session_state["subplot_indicator"] = None
            st.session_state["ai_report"] = None
            st.session_state.pop("_current_plan", None)
            st.session_state.pop("_raw_data_for_plan", None)
            st.session_state["ai_preprocess_cache"] = {}
            st.rerun()

else:
    st.info("请通过上方四种方式之一输入股票数据")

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
