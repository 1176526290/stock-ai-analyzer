"""SQLite数据库操作"""

import sqlite3
import json
from datetime import datetime
from typing import Optional
from utils.config import get_db_path


class AnalysisDatabase:
    """分析记录数据库操作类"""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or get_db_path()
        self.init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """创建数据表"""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analysis_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stock_code TEXT NOT NULL,
                    analysis_date DATETIME NOT NULL,
                    data_summary TEXT,
                    indicators_used TEXT,
                    ai_report TEXT,
                    user_notes TEXT DEFAULT '',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_stock_code
                ON analysis_records(stock_code)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_analysis_date
                ON analysis_records(analysis_date)
            """)

    def save_record(self, record: dict) -> int:
        """保存分析记录

        Args:
            record: {
                "stock_code": str,
                "analysis_date": datetime,
                "data_summary": dict,
                "indicators_used": list,
                "ai_report": str,
                "user_notes": str
            }

        Returns:
            record_id
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO analysis_records
                    (stock_code, analysis_date, data_summary, indicators_used, ai_report, user_notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.get("stock_code", ""),
                    record.get("analysis_date", datetime.now()).isoformat(),
                    json.dumps(record.get("data_summary", {}), ensure_ascii=False, default=str),
                    json.dumps(record.get("indicators_used", []), ensure_ascii=False),
                    record.get("ai_report", ""),
                    record.get("user_notes", ""),
                ),
            )
            return cursor.lastrowid

    def get_records(self, limit: int = 50) -> list:
        """获取历史记录列表，按时间倒序"""
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, stock_code, analysis_date, data_summary, indicators_used,
                       substr(ai_report, 1, 200) as ai_report_preview, user_notes, created_at
                FROM analysis_records
                ORDER BY analysis_date DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        result = []
        for row in rows:
            d = dict(row)
            d["analysis_date"] = d["analysis_date"]
            d["data_summary"] = json.loads(d["data_summary"]) if d["data_summary"] else {}
            d["indicators_used"] = json.loads(d["indicators_used"]) if d["indicators_used"] else []
            result.append(d)
        return result

    def get_record(self, record_id: int) -> dict:
        """获取单条记录详情"""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM analysis_records WHERE id = ?", (record_id,)
            ).fetchone()

        if row is None:
            return None

        d = dict(row)
        d["data_summary"] = json.loads(d["data_summary"]) if d["data_summary"] else {}
        d["indicators_used"] = json.loads(d["indicators_used"]) if d["indicators_used"] else []
        return d

    def delete_record(self, record_id: int):
        """删除记录"""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM analysis_records WHERE id = ?", (record_id,))

    def update_notes(self, record_id: int, notes: str):
        """更新备注"""
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE analysis_records SET user_notes = ? WHERE id = ?",
                (notes, record_id),
            )
