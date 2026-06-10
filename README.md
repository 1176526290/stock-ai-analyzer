# 股票AI技术分析工具 📊

一个基于 **Streamlit** 的股票技术分析 Web 应用，内置 **DeepSeek AI** 智能分析引擎。支持多种数据导入方式、常见技术指标计算，并自动生成专业的 AI 分析报告。

---

## ✨ 功能一览

### 数据输入（4 种方式）
| 方式 | 说明 |
|------|------|
| 🔍 **股票代码** | 输入 A 股代码（如 `000001`），通过 AKShare 自动获取行情 |
| 📋 **粘贴数据** | 从其他平台复制 CSV/表格数据直接粘贴 |
| 📁 **上传文件** | 上传 CSV 或 Excel 格式的历史数据文件 |
| 🔄 **Tushare** | 通过 Tushare Pro API 获取数据，支持保存到本地 |

### 技术分析
- 📈 **交互式 K 线图** — Plotly 绘制，支持缩放、平移、悬停查看详情
- 📊 **成交量图** — K 线下方同步显示
- **6 种技术指标**：
  - **MA** (移动平均线) — 默认 MA5/MA15/MA30/MA60
  - **EMA** (指数移动平均线)
  - **MACD** (异同移动平均线)
  - **KDJ** (随机指标)
  - **RSI** (相对强弱指标)
  - **BOLL** (布林带)

### 智能分析
- 🧩 **筹码分布** — 获利盘比例 + 筹码密集区
- 🏋️ **支撑压力位** — 3 种方法合并（筹码密集区 + 前期高低点 + 均线法）
- 🔍 **K 线形态识别** — 锤子线、上吊线、吞没形态、十字星、晨星/暮星、红三兵、三只乌鸦
- 🤖 **AI 分析报告** — 基于 DeepSeek API，自动生成包含趋势判断、支撑压力、指标信号、量价分析、综合建议、风险提示的专业报告

### 其他
- 💾 **分析记录保存** — SQLite 数据库存储，支持回顾历史分析
- 📥 **报告导出** — 下载 AI 报告为 Markdown 文件

---

## 🚀 快速开始

### 1. 安装

```bash
# 下载项目
git clone https://github.com/yourusername/stock-ai-analyzer.git
cd stock-ai-analyzer

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置 API Key

**方法一：侧边栏输入（推荐）**
启动后在网页左侧边栏直接输入，点击「确认」保存。

**方法二：.env 文件**
复制环境变量模板并填入 Key：
```bash
cp .env.example .env
```
编辑 `.env` 文件：
```ini
DEEPSEEK_API_KEY=你的DeepSeek API Key
TUSHARE_TOKEN=你的Tushare Token（可选）
```

> **获取 API Key：**
> - [DeepSeek API](https://platform.deepseek.com/) — 注册后创建 API Key
> - [Tushare Pro](https://tushare.pro/) — 注册后获取 Token（用于通过股票代码获取数据）

### 3. 启动

```bash
streamlit run app.py
```

浏览器自动打开 `http://localhost:8501`，即可开始使用。

---

## 📖 使用指南

### 第一步：导入数据
1. 点击侧边栏 **「数据输入」**
2. 选择一种输入方式：
   - **股票代码** — 输入代码（如 `600519`），选择时间范围，点击获取
   - **粘贴数据** — 复制 CSV 格式数据粘贴到文本框，点击解析
   - **上传文件** — 选择 CSV 或 Excel 文件上传
   - **Tushare** — 输入 Token、股票代码和日期范围，可选保存到本地
3. 数据加载成功后会在底部显示预览

### 第二步：分析图表
1. 点击 **「开始分析 →」** 进入 K 线图表页面
2. **查看 K 线**：鼠标悬停查看详情，拖拽平移，滚轮缩放
3. **管理指标**：
   - 右侧「均线设置」开关默认 MA 均线
   - 「副图指标」选择 MACD/KDJ/RSI
   - 「添加自定义指标」可添加更多指标
4. 点击 **「🤖 AI分析」** 生成 AI 分析报告

### 第三步：查看报告
1. AI 分析完成后自动跳转到报告页面
2. 报告包含：趋势判断、支撑压力、指标信号、量价分析、综合建议、风险提示
3. 可 **导出报告** 为 Markdown 文件，或 **添加备注**
4. 底部可查看历史分析记录

---

## 🏗️ 项目结构

```
stock-ai-analyzer/
├── app.py                          # 主入口 + 侧边栏配置
├── .env.example                    # 环境变量模板
│
├── pages/                          # 三个功能页面
│   ├── 01_数据输入.py              # 数据输入（4种方式）
│   ├── 02_K线图表.py               # K线图 + 指标管理 + AI触发
│   └── 03_AI分析.py               # AI报告展示 + 历史记录
│
├── data/                           # 数据层
│   ├── data_source.py              # AKShare 接口
│   ├── data_source_tushare.py      # Tushare 接口
│   ├── data_loader.py              # 统一加载 + 列映射
│   └── data_validator.py           # 数据校验
│
├── indicators/                     # 技术指标（插件式）
│   ├── registry.py                 # 指标注册表
│   ├── ma.py / macd.py / kdj.py
│   ├── rsi.py / boll.py
│   └── base.py                     # 指标基类
│
├── analysis/                       # 分析模块
│   ├── chip_distribution.py        # 筹码分布
│   ├── support_resistance.py       # 支撑压力位
│   └── pattern_recognition.py      # K线形态识别
│
├── ai/                             # AI分析
│   ├── deepseek_client.py          # DeepSeek API 封装
│   ├── prompts.py                  # 提示词模板（L1/L2）
│   └── report_parser.py            # 数据格式化
│
├── visualization/                  # 可视化
│   ├── kline_chart.py              # K线图绘制
│   ├── indicators_chart.py         # 指标对比图
│   └── layout.py                   # 子图布局
│
├── storage/                        # 持久化
│   ├── database.py                 # SQLite CRUD
│   └── models.py
│
└── utils/                          # 工具函数
    ├── config.py                   # 环境变量读取
    └── helpers.py                  # 通用函数
```

---

## 🛠️ 技术栈

| 技术 | 用途 |
|------|------|
| [Streamlit](https://streamlit.io/) | Web 应用框架 |
| [Plotly](https://plotly.com/) | 交互式图表 |
| [Pandas](https://pandas.pydata.org/) / [NumPy](https://numpy.org/) | 数据处理 |
| [AKShare](https://akshare.akfamily.xyz/) | A 股行情数据 |
| [Tushare Pro](https://tushare.pro/) | 备选数据源 |
| [DeepSeek API](https://platform.deepseek.com/) | AI 分析引擎 |
| [SQLite](https://www.sqlite.org/) | 本地数据存储 |

---

## ⚠️ 免责声明

**本项目仅供学习和研究使用，不构成任何投资建议。**

- AI 分析报告由人工智能生成，仅供参考
- 股市有风险，投资需谨慎
- 请勿将此工具的分析结果作为实际交易决策的唯一依据

## 📄 开源协议

MIT License
