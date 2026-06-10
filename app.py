"""股票AI技术分析工具 - 主入口"""

import os
import streamlit as st
from utils.config import get_app_name, get_app_version, get_deepseek_api_key

# 页面配置必须在最前面
st.set_page_config(
    page_title="AI股票技术分析工具",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 自定义CSS
st.markdown("""
<style>
    .stCheckbox { margin-bottom: -8px; }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    .main-title { text-align: center; padding: 2rem 0; }
    .main-title h1 { font-size: 2.5rem; font-weight: 700; }
    .main-title p { font-size: 1.1rem; color: #666; }
</style>
""", unsafe_allow_html=True)

# 初始化session_state
if "data" not in st.session_state:
    st.session_state["data"] = None
if "stock_code" not in st.session_state:
    st.session_state["stock_code"] = ""
if "active_indicators" not in st.session_state:
    st.session_state["active_indicators"] = []
if "subplot_indicator" not in st.session_state:
    st.session_state["subplot_indicator"] = None
if "ai_report" not in st.session_state:
    st.session_state["ai_report"] = None
if "analysis_history" not in st.session_state:
    st.session_state["analysis_history"] = []
if "db_initialized" not in st.session_state:
    st.session_state["db_initialized"] = False
if "analysis_time" not in st.session_state:
    st.session_state["analysis_time"] = None
if "show_notes_input" not in st.session_state:
    st.session_state["show_notes_input"] = False
if "user_notes" not in st.session_state:
    st.session_state["user_notes"] = ""
if "viewing_record" not in st.session_state:
    st.session_state["viewing_record"] = None
if "api_key" not in st.session_state:
    st.session_state["api_key"] = ""
if "tushare_token" not in st.session_state:
    st.session_state["tushare_token"] = ""


def _save_env_var(key: str, value: str):
    """保存环境变量到 .env 文件"""
    try:
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        if not os.path.exists(env_path):
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(f"{key}={value}\n")
            return

        with open(env_path, "r", encoding="utf-8") as f:
            content = f.read()
        if f"{key}=" in content:
            lines = content.split("\n")
            new_lines = []
            for line in lines:
                if line.startswith(f"{key}="):
                    new_lines.append(f"{key}={value}")
                else:
                    new_lines.append(line)
            content = "\n".join(new_lines)
        else:
            content += f"\n{key}={value}\n"
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception:
        pass


# ===== 侧边栏：全局配置 =====
with st.sidebar:
    st.markdown("### ⚙️ 配置")
    st.markdown("---")

    st.markdown("**🤖 DeepSeek AI**")
    api_key_help = "从 https://platform.deepseek.com/ 获取 API Key"
    saved_key = st.session_state.get("api_key", "")
    if not saved_key:
        try:
            saved_key = get_deepseek_api_key()
        except Exception:
            saved_key = ""

    api_key_input = st.text_input(
        "DeepSeek API Key",
        type="password",
        value=saved_key,
        placeholder="输入 DeepSeek API Key",
        help=api_key_help,
        key="sidebar_deepseek_input",
    )

    col_key1, col_key2 = st.columns([1, 1])
    with col_key1:
        if st.button("✅ 确认", key="btn_confirm_deepseek", use_container_width=True):
            if api_key_input.strip():
                st.session_state["api_key"] = api_key_input.strip()
                _save_env_var("DEEPSEEK_API_KEY", api_key_input.strip())
                st.success("✅ DeepSeek Key 已配置")
            else:
                st.error("请输入 API Key")
    with col_key2:
        if st.button("🗑 清除", key="btn_clear_deepseek", use_container_width=True):
            st.session_state["api_key"] = ""
            _save_env_var("DEEPSEEK_API_KEY", "")
            st.rerun()

    if st.session_state.get("api_key") or saved_key:
        st.success("✅ DeepSeek Key 已配置")
    else:
        st.warning("⚠️ 需要 Key 才能使用 AI 分析")

    st.markdown("---")

    st.markdown("**🔄 Tushare**")
    ts_help = "从 https://tushare.pro 注册获取 token"
    saved_ts = st.session_state.get("tushare_token", "")
    if not saved_ts:
        try:
            env_path = os.path.join(os.path.dirname(__file__), ".env")
            if os.path.exists(env_path):
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.startswith("TUSHARE_TOKEN="):
                            saved_ts = line.strip().split("=", 1)[1]
                            break
        except Exception:
            pass

    ts_token_input = st.text_input(
        "Tushare Token",
        type="password",
        value=saved_ts,
        placeholder="输入 Tushare Token",
        help=ts_help,
        key="sidebar_tushare_input",
    )

    col_ts1, col_ts2 = st.columns([1, 1])
    with col_ts1:
        if st.button("✅ 确认", key="btn_confirm_tushare", use_container_width=True):
            if ts_token_input.strip():
                ts_token_input = ts_token_input.strip()
                st.session_state["tushare_token"] = ts_token_input
                _save_env_var("TUSHARE_TOKEN", ts_token_input)
                st.success("✅ Tushare Token 已配置")
            else:
                st.error("请输入 Token")
    with col_ts2:
        if st.button("🗑 清除", key="btn_clear_tushare", use_container_width=True):
            st.session_state["tushare_token"] = ""
            _save_env_var("TUSHARE_TOKEN", "")
            st.rerun()

    if st.session_state.get("tushare_token") or saved_ts:
        st.success("✅ Tushare Token 已配置")

    st.markdown("---")
    st.caption(f"v{get_app_version()}")

# 首页内容
st.markdown('<div class="main-title">', unsafe_allow_html=True)
st.title("📊 AI股票技术分析工具")
st.markdown(f"<p>v{get_app_version()} | 基于DeepSeek AI的智能股票技术分析平台</p>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)

st.markdown("""
### 欢迎使用

本工具帮助您对股票行情数据进行技术分析，主要功能：

- **📥 数据输入** — 支持股票代码获取、粘贴数据、上传文件、Tushare 四种方式输入数据
- **📈 K线图表** — 交互式K线图展示，支持技术指标叠加
- **🤖 AI分析** — 基于DeepSeek AI自动生成专业的技术分析报告

### 快速开始

点击左侧导航栏 **「数据输入」** 开始使用。
""")

# 底部
st.divider()
st.caption("⚠️ 免责声明：本工具仅供学习和研究使用，不构成任何投资建议。股市有风险，投资需谨慎。")
