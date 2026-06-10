"""页面3：AI分析报告展示"""

import streamlit as st
from storage.database import AnalysisDatabase

st.title("🤖 AI技术分析报告")

# 检查是否有分析报告
if st.session_state.get("ai_report") is None and st.session_state.get("data") is None:
    st.info("请先在「K线图表」页面点击「AI分析」按钮生成报告")
    if st.button("前往K线图表"):
        st.switch_page("pages/02_K线图表.py")
    st.stop()

# 顶部信息
df = st.session_state.get("data")
if df is not None:
    col1, col2, col3 = st.columns(3)
    with col1:
        stock_label = st.session_state.get("stock_code", "未知")
        st.metric("股票/数据源", stock_label)
    with col2:
        analysis_time = st.session_state.get("analysis_time", "刚刚")
        st.metric("分析时间", analysis_time if analysis_time else "刚刚")
    with col3:
        st.metric("数据量", f"{len(df)} 根K线")

st.divider()

# 显示分析报告
report = st.session_state.get("ai_report")

if report:
    st.markdown(report)

    st.divider()

    # 底部操作按钮
    col1, col2, col3, col4 = st.columns([2, 2, 2, 4])
    with col1:
        if st.button("🔄 重新分析", use_container_width=True):
            st.switch_page("pages/02_K线图表.py")
    with col2:
        if st.button("📝 添加备注", use_container_width=True):
            st.session_state["show_notes_input"] = True

    with col3:
        if st.button("📥 导出报告", use_container_width=True):
            report_text = f"""# AI技术分析报告

股票/数据源: {st.session_state.get("stock_code", "未知")}
分析时间: {st.session_state.get("analysis_time", "刚刚")}

{report}

---
*本报告由AI自动生成，仅供参考，不构成投资建议。*
"""
            st.download_button(
                "确认下载",
                data=report_text,
                file_name=f"ai_report_{st.session_state.get('stock_code', 'unknown')}.md",
                mime="text/markdown",
                use_container_width=True,
            )

    # 备注输入
    if st.session_state.get("show_notes_input"):
        notes = st.text_area("备注内容", key="notes_input")
        if st.button("保存备注"):
            st.session_state["user_notes"] = notes
            st.session_state["show_notes_input"] = False
            st.success("备注已保存")

    # ---- 历史记录 ----
    st.divider()
    st.subheader("历史分析记录")

    try:
        db = AnalysisDatabase()
        records = db.get_records(limit=20)

        if not records:
            st.caption("暂无历史记录")
        else:
            for record in records:
                with st.expander(
                    f"{record['stock_code']} - {record['analysis_date'][:19]}"
                ):
                    preview = record.get("ai_report_preview", "")[:300]
                    st.markdown(preview + "...")

                    col1, col2, col3 = st.columns([2, 2, 6])
                    with col1:
                        if st.button("👁 查看完整", key=f"view_{record['id']}"):
                            full = db.get_record(record["id"])
                            if full:
                                st.session_state["viewing_record"] = full
                                st.rerun()
                    with col2:
                        if st.button("🗑 删除", key=f"del_{record['id']}"):
                            db.delete_record(record["id"])
                            st.rerun()

        # 查看历史完整记录
        if st.session_state.get("viewing_record"):
            st.divider()
            st.subheader("历史报告详情")
            record = st.session_state["viewing_record"]
            st.caption(f"股票: {record['stock_code']} | 时间: {record['analysis_date']}")
            st.markdown(record["ai_report"])
            if st.button("关闭历史报告"):
                st.session_state["viewing_record"] = None
                st.rerun()

    except Exception as e:
        st.warning(f"加载历史记录失败: {e}")

else:
    st.info("暂无分析报告，请先在「K线图表」页面点击「AI分析」按钮生成报告")
    if st.button("前往K线图表"):
        st.switch_page("pages/02_K线图表.py")
