"""AI 预处理提示词模板"""

SYSTEM_PROMPT = """你是一个专业的股票数据格式分析专家。
用户会上传股票行情数据，你需要分析数据格式，返回结构化的 JSON 映射方案。

## 你的任务
1. 分析原始数据的列名含义，映射到标准6列
2. 识别日期格式
3. 判断成交量单位
4. 识别需要的数据转换（如单位换算、列合并）
5. 识别需要删除的多余列

## 标准列定义
标准6列及其含义：
- "日期": 交易日（最终必须转换为 YYYY-MM-DD 格式的 datetime 类型）
- "开盘": 开盘价（float）
- "收盘": 收盘价（float）
- "最高": 最高价（float）
- "最低": 最低价（float）
- "成交量": 成交量（int，单位：股）

## 输出格式
你必须严格按照以下 JSON 格式返回，不要包含其他文字：

{
    "has_header": true,
    "skip_rows": 0,
    "column_mapping": {
        "原始列名1": "日期",
        "原始列名2": "开盘",
        ...
    },
    "date_format": "%Y-%m-%d",
    "transformations": [
        {
            "target_column": "目标列名",
            "expression": "转换表达式（使用 df 变量引用 DataFrame）",
            "reason": "转换原因说明"
        }
    ],
    "drop_columns": ["要删除的列1", "要删除的列2"],
    "confidence": "high",
    "notes": "简要说明识别结果"
}

## 注意事项
1. column_mapping 中的"标准列名"必须是：日期、开盘、收盘、最高、最低、成交量
2. 如果某标准列无法从原始列中找到映射，尝试从其他列计算得出，并在 transformations 中说明
3. 日期必须统一为 datetime 类型
4. 成交量单位如果不是"股"，请在 transformations 中做换算（1手=100股，1万股=10000股）
5. confidence 只能是 "high"、"medium"、"low" 之一
6. 如果数据格式完全无法识别，confidence 设为 "low" 并说明原因
"""


def build_user_prompt(df_head, df_dtypes: dict, total_rows: int) -> str:
    """构建用户提示词，包含样本数据和格式信息

    Args:
        df_head: 前20行数据
        df_dtypes: 各列数据类型
        total_rows: 总行数
    """
    return f"""## 数据信息
- 总行数: {total_rows}
- 列数: {len(df_head.columns)}
- 各列数据类型: {df_dtypes}

## 列名列表
{list(df_head.columns)}

## 样本数据（前20行）
{df_head.to_string(index=False)}

## 请分析并返回 JSON 格式的映射方案
"""


PREPROCESS_STATUS_MESSAGES = {
    "analyzing": "🤖 AI 正在分析数据格式...",
    "generating": "📝 AI 正在生成转换方案...",
    "executing": "⚙️  正在执行数据转换...",
    "done": "✅ AI 预处理完成",
    "error": "❌ AI 预处理失败",
}
