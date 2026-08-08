"""
StudyNote SQLite 数据层

提供笔记的增删改查操作。
"""

import os
import sqlite3
from datetime import datetime
from typing import Optional


class NoteDatabase:
    """笔记数据库管理类"""

    def __init__(self, db_path: str):
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._create_tables()

    # ============================================================
    # 建表
    # ============================================================
    def _create_tables(self):
        sql = """
        CREATE TABLE IF NOT EXISTS notes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    DEFAULT '',
            content     TEXT    DEFAULT '',
            screenshot  TEXT    DEFAULT NULL,
            shot_type   TEXT    DEFAULT 'none',
            category_id INTEGER DEFAULT NULL,
            created_at  TEXT    NOT NULL,
            updated_at  TEXT    NOT NULL
        );
        """
        self._conn.execute(sql)
        self._conn.commit()

        # 兼容已有数据库：category_id 列不存在则添加
        try:
            self._conn.execute(
                "ALTER TABLE notes ADD COLUMN category_id INTEGER DEFAULT NULL"
            )
            self._conn.commit()
        except Exception:
            pass  # 列已存在

        # 分类表
        self._conn.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL UNIQUE,
            created_at TEXT    NOT NULL
        );
        """)
        self._conn.commit()

    # ============================================================
    # 增
    # ============================================================
    def insert_note(
        self,
        title: str = "",
        content: str = "",
        screenshot: Optional[str] = None,
        shot_type: str = "none",
        category_id: Optional[int] = None,
    ) -> Optional[int]:
        """插入笔记，成功返回 id，失败返回 None"""
        try:
            now = datetime.now().isoformat()
            sql = """
            INSERT INTO notes (title, content, screenshot, shot_type, category_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            cursor = self._conn.execute(
                sql, (title, content, screenshot, shot_type, category_id, now, now)
            )
            self._conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"[DB] insert_note 失败: {e}")
            return None

    # ============================================================
    # 改
    # ============================================================
    def update_note(
        self, note_id: int, title: str = "", content: str = ""
    ) -> bool:
        """更新笔记标题和内容，成功返回 True"""
        try:
            now = datetime.now().isoformat()
            sql = """
            UPDATE notes SET title = ?, content = ?, updated_at = ?
            WHERE id = ?
            """
            self._conn.execute(sql, (title, content, now, note_id))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[DB] update_note 失败: {e}")
            return False

    # ============================================================
    # 删
    # ============================================================
    def delete_note(self, note_id: int) -> bool:
        """删除笔记，同时删除关联的截图文件"""
        try:
            # 先查出截图路径
            note = self.get_note(note_id)
            if note and note.get("screenshot"):
                screenshot_path = note["screenshot"]
                if os.path.exists(screenshot_path):
                    os.remove(screenshot_path)
                    print(f"[DB] 已删除截图文件: {screenshot_path}")

            sql = "DELETE FROM notes WHERE id = ?"
            self._conn.execute(sql, (note_id,))
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[DB] delete_note 失败: {e}")
            return False

    # ============================================================
    # 查
    # ============================================================
    def get_note(self, note_id: int) -> Optional[dict]:
        """查询单条笔记"""
        try:
            sql = "SELECT * FROM notes WHERE id = ?"
            row = self._conn.execute(sql, (note_id,)).fetchone()
            return dict(row) if row else None
        except Exception as e:
            print(f"[DB] get_note 失败: {e}")
            return None

    def get_all_notes(
        self,
        keyword: str = "",
        date_from: str = "",
        date_to: str = "",
        category_id: Optional[int] = None,
    ) -> list[dict]:
        """查询笔记列表，按 created_at DESC 排序"""
        try:
            conditions = []
            params: list = []

            if keyword:
                conditions.append(
                    "(title LIKE ? OR content LIKE ?)"
                )
                kw = f"%{keyword}%"
                params.extend([kw, kw])
            if date_from:
                conditions.append("created_at >= ?")
                params.append(date_from)
            if date_to:
                conditions.append("created_at <= ?")
                params.append(date_to)
            if category_id is not None:
                conditions.append("category_id = ?")
                params.append(category_id)

            sql = "SELECT * FROM notes"
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " ORDER BY created_at DESC"

            rows = self._conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[DB] get_all_notes 失败: {e}")
            return []

    def get_note_count(self) -> int:
        """返回笔记总数"""
        try:
            row = self._conn.execute(
                "SELECT COUNT(*) AS cnt FROM notes"
            ).fetchone()
            return row["cnt"] if row else 0
        except Exception as e:
            print(f"[DB] get_note_count 失败: {e}")
            return 0

    # ============================================================
    # 分类 CRUD
    # ============================================================
    def get_all_categories(self) -> list[dict]:
        """获取所有分类，按 name 排序"""
        try:
            rows = self._conn.execute(
                "SELECT * FROM categories ORDER BY name"
            ).fetchall()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[DB] get_all_categories 失败: {e}")
            return []

    def add_category(self, name: str) -> Optional[int]:
        """新增分类，成功返回 id，失败返回 None"""
        try:
            now = datetime.now().isoformat()
            cursor = self._conn.execute(
                "INSERT INTO categories (name, created_at) VALUES (?, ?)",
                (name.strip(), now),
            )
            self._conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"[DB] add_category 失败: {e}")
            return None

    def rename_category(self, cat_id: int, name: str) -> bool:
        """重命名分类"""
        try:
            self._conn.execute(
                "UPDATE categories SET name = ? WHERE id = ?",
                (name.strip(), cat_id),
            )
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[DB] rename_category 失败: {e}")
            return False

    def delete_category(self, cat_id: int) -> bool:
        """删除分类，该分类下的笔记 category_id 置 NULL"""
        try:
            self._conn.execute(
                "UPDATE notes SET category_id = NULL WHERE category_id = ?",
                (cat_id,),
            )
            self._conn.execute(
                "DELETE FROM categories WHERE id = ?", (cat_id,)
            )
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[DB] delete_category 失败: {e}")
            return False

    def update_note_category(self, note_id: int, category_id: Optional[int]) -> bool:
        """更新笔记的分类"""
        try:
            self._conn.execute(
                "UPDATE notes SET category_id = ? WHERE id = ?",
                (category_id, note_id),
            )
            self._conn.commit()
            return True
        except Exception as e:
            print(f"[DB] update_note_category 失败: {e}")
            return False

    # ============================================================
    # 关闭
    # ============================================================
    def close(self):
        """关闭数据库连接"""
        self._conn.close()
