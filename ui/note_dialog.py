"""
StudyNote 备注输入弹窗

截图后弹出，用于输入标题和笔记内容。
支持新建模式和编辑模式。
"""

import os

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPlainTextEdit, QPushButton,
    QLabel, QWidget, QApplication,
    QComboBox, QInputDialog, QMessageBox,
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap

from core.screenshot import rename_screenshot_with_title


class NoteDialog(QDialog):
    """备注输入弹窗（新建 / 编辑）"""

    note_saved = pyqtSignal(int)

    DIALOG_WIDTH = 420
    THUMB_MAX_HEIGHT = 200

    def __init__(
        self,
        parent=None,
        screenshot_path: str | None = None,
        shot_type: str = "none",
        note_id: int | None = None,
        title: str = "",
        content: str = "",
        category_id: int | None = None,
    ):
        super().__init__(parent)
        self._screenshot_path = screenshot_path
        self._shot_type = shot_type
        self._note_id = note_id  # None = 新建, int = 编辑
        self._prefill_title = title
        self._prefill_content = content
        self._prefill_category_id = category_id
        self._new_category_name: str | None = None  # 新建分类触发时设置
        self._init_ui()

    # ============================================================
    # UI
    # ============================================================
    def _init_ui(self):
        is_edit = self._note_id is not None
        self.setWindowTitle(
            "StudyNote — 编辑笔记" if is_edit else "StudyNote — 记笔记"
        )
        self.setFixedWidth(self.DIALOG_WIDTH)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowContextHelpButtonHint
        )
        self.setAttribute(Qt.WA_DeleteOnClose, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # --- 截图缩略图（仅新建模式且有截图时显示）---
        if (
            not is_edit
            and self._screenshot_path
            and os.path.exists(self._screenshot_path)
        ):
            thumb = self._create_thumbnail()
            if thumb:
                layout.addWidget(thumb, alignment=Qt.AlignCenter)

        # --- 标题 ---
        self._title_edit = QLineEdit()
        self._title_edit.setPlaceholderText("标题（可选）")
        self._title_edit.setObjectName("noteTitleEdit")
        if self._prefill_title:
            self._title_edit.setText(self._prefill_title)
        layout.addWidget(self._title_edit)

        # --- 分类选择 ---
        cat_row = QHBoxLayout()
        cat_row.setSpacing(8)

        cat_label = QLabel("分类：")
        cat_label.setObjectName("noteCatLabel")
        cat_row.addWidget(cat_label)

        self._category_combo = QComboBox()
        self._category_combo.setObjectName("noteCatCombo")
        self._category_combo.setCursor(Qt.PointingHandCursor)
        self._category_combo.setMinimumWidth(180)
        self._load_category_combo()
        cat_row.addWidget(self._category_combo, stretch=1)

        new_cat_btn = QPushButton("＋ 新增")
        new_cat_btn.setObjectName("noteCatNewBtn")
        new_cat_btn.setProperty("cssClass", "secondary")
        new_cat_btn.setStyleSheet("")
        new_cat_btn.setCursor(Qt.PointingHandCursor)
        new_cat_btn.clicked.connect(self._on_new_category)
        cat_row.addWidget(new_cat_btn)

        layout.addLayout(cat_row)

        # --- 内容 ---
        self._content_edit = QPlainTextEdit()
        self._content_edit.setPlaceholderText("输入笔记内容...")
        self._content_edit.setObjectName("noteContentEdit")
        self._content_edit.setMinimumHeight(120)
        if self._prefill_content:
            self._content_edit.setPlainText(self._prefill_content)
        layout.addWidget(self._content_edit, stretch=1)

        # --- 按钮行 ---
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        save_text = "保存修改" if is_edit else "保存"
        self._save_btn = QPushButton(save_text)
        self._save_btn.setObjectName("noteSaveBtn")
        self._save_btn.setCursor(Qt.PointingHandCursor)
        self._save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(self._save_btn)

        if not is_edit and self._screenshot_path:
            self._skip_btn = QPushButton("跳过截图保存")
            self._skip_btn.setObjectName("noteSkipBtn")
            self._skip_btn.setProperty("cssClass", "secondary")
            self._skip_btn.setStyleSheet("")
            self._skip_btn.setCursor(Qt.PointingHandCursor)
            self._skip_btn.clicked.connect(self._on_skip_screenshot)
            btn_layout.addWidget(self._skip_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("noteCancelBtn")
        cancel_btn.setProperty("cssClass", "secondary")
        cancel_btn.setStyleSheet("")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(self._on_cancel)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

        self._title_edit.setFocus()

    def _create_thumbnail(self) -> QLabel | None:
        pixmap = QPixmap(self._screenshot_path)
        if pixmap.isNull():
            return None
        scaled = pixmap.scaledToHeight(
            self.THUMB_MAX_HEIGHT, Qt.SmoothTransformation
        )
        label = QLabel()
        label.setPixmap(scaled)
        label.setAlignment(Qt.AlignCenter)
        label.setObjectName("noteThumbnail")
        return label

    def _load_category_combo(self):
        """加载分类到下拉框"""
        self._category_combo.clear()
        self._category_combo.addItem("（无分类）", None)

        app = QApplication.instance()
        db = app.property("database") if app else None
        if db:
            for cat in db.get_all_categories():
                self._category_combo.addItem(f"📂 {cat['name']}", cat["id"])

        # 预选当前分类
        if self._prefill_category_id is not None:
            for i in range(self._category_combo.count()):
                if self._category_combo.itemData(i) == self._prefill_category_id:
                    self._category_combo.setCurrentIndex(i)
                    break

    def _on_new_category(self):
        """在弹窗中新增分类"""
        name, ok = QInputDialog.getText(
            self, "新建分类", "输入分类名称："
        )
        if not ok or not name.strip():
            return

        app = QApplication.instance()
        db = app.property("database") if app else None
        if db is None:
            return

        cid = db.add_category(name.strip())
        if cid:
            self._load_category_combo()
            # 自动选中新建的分类
            for i in range(self._category_combo.count()):
                if self._category_combo.itemData(i) == cid:
                    self._category_combo.setCurrentIndex(i)
                    break
        else:
            QMessageBox.warning(self, "错误", "分类名重复或创建失败。")

    def _get_selected_category_id(self) -> int | None:
        """获取当前选中的分类 id"""
        return self._category_combo.currentData()

    # ============================================================
    # 回调
    # ============================================================
    def _on_save(self):
        if self._note_id is not None:
            note_id = self._update_in_db()
        else:
            note_id = self._save_to_db(keep_screenshot=True)
        if note_id:
            self.note_saved.emit(note_id)
            self.accept()

    def _on_skip_screenshot(self):
        self._discard_screenshot()
        self._screenshot_path = None
        self._shot_type = "none"
        note_id = self._save_to_db(keep_screenshot=False)
        if note_id:
            self.note_saved.emit(note_id)
            self.accept()

    def _on_cancel(self):
        # 仅新建模式下丢弃截图
        if self._note_id is None:
            self._discard_screenshot()
        self.reject()

    # ============================================================
    # 数据库操作
    # ============================================================
    def _save_to_db(self, keep_screenshot: bool = True) -> int | None:
        db = QApplication.instance().property("database")
        if db is None:
            print("[NoteDialog] 错误：未找到数据库实例")
            return None

        title = self._title_edit.text().strip()
        content = self._content_edit.toPlainText().strip()
        screenshot = self._screenshot_path if keep_screenshot else None
        # 标题非空 → 截图按「标题 + 时间」重命名；标题为空 → 保持原命名
        if title and screenshot:
            screenshot = rename_screenshot_with_title(screenshot, title)
        stype = self._shot_type if keep_screenshot else "none"
        category_id = self._get_selected_category_id()

        note_id = db.insert_note(
            title=title, content=content,
            screenshot=screenshot, shot_type=stype,
            category_id=category_id,
        )
        if note_id:
            print(f"[NoteDialog] 笔记已保存, id={note_id}")
        return note_id

    def _update_in_db(self) -> int | None:
        db = QApplication.instance().property("database")
        if db is None:
            print("[NoteDialog] 错误：未找到数据库实例")
            return None

        title = self._title_edit.text().strip()
        content = self._content_edit.toPlainText().strip()
        category_id = self._get_selected_category_id()

        ok = db.update_note(self._note_id, title=title, content=content)
        if ok:
            # 同时更新分类
            db.update_note_category(self._note_id, category_id)
            print(f"[NoteDialog] 笔记已更新, id={self._note_id}")
            return self._note_id
        return None

    def _discard_screenshot(self):
        if self._screenshot_path and os.path.exists(self._screenshot_path):
            os.remove(self._screenshot_path)
            print(f"[NoteDialog] 已丢弃截图: {self._screenshot_path}")
