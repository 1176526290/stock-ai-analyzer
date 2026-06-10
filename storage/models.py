"""数据模型定义"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class AnalysisRecord:
    """分析记录数据模型"""
    stock_code: str
    analysis_date: datetime
    data_summary: dict  # JSON序列化
    indicators_used: list  # JSON序列化
    ai_report: str
    user_notes: str = ""
    id: Optional[int] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """转换为字典"""
        d = asdict(self)
        d["analysis_date"] = self.analysis_date.isoformat() if self.analysis_date else None
        d["created_at"] = self.created_at.isoformat() if self.created_at else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "AnalysisRecord":
        """从字典创建"""
        if d.get("analysis_date") and isinstance(d["analysis_date"], str):
            d["analysis_date"] = datetime.fromisoformat(d["analysis_date"])
        if d.get("created_at") and isinstance(d["created_at"], str):
            d["created_at"] = datetime.fromisoformat(d["created_at"])
        return cls(**d)
