"""
StudyNote 笔记列表窗口

表格展示所有笔记，支持搜索、日期筛选、查看/编辑/删除操作。
左侧分类栏支持创建、重命名、删除分类，按分类筛选笔记。
"""

import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QDateEdit, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QStatusBar, QAbstractItemView, QMessageBox,
    QApplication, QFileDialog, QListWidget, QListWidgetItem,
    QInputDialog, QMenu, QAction,
)
from PyQt5.QtCore import Qt, QTimer, QDate, QPoint
from PyQt5.QtGui import QPixmap

from core.export import export_note_html, export_all_html


# 类型映射
SHOT_TYPE_MAP = {
    "fullscreen": "📷 全屏",
    "region": "✂ 区域",
    "none": "📝 纯文字",
}

COL_INDEX = 0
COL_TIME = 1
COL_TYPE = 2
COL_THUMB = 3
COL_TITLE = 4
COL_PREVIEW = 5
COL_ACTION = 6

ROW_HEIGHT = 56
THUMB_WIDTH = 80
THUMB_HEIGHT = 60

SIDEBAR_WIDTH = 170


class NoteListWindow(QMainWindow):
    """笔记列表窗口"""

    WINDOW_WIDTH = 1100
    WINDOW_HEIGHT = 600

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_category_id = None  # None = 全部
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(300)
        self._debounce_timer.timeout.connect(self._do_search)

        self._init_ui()
        self._load_categories()
        self.refresh_notes()

    # ============================================================
    # UI 初始化
    # ============================================================
    def _init_ui(self):
        self.setWindowTitle("StudyNote — 笔记列表")
        self.resize(self.WINDOW_WIDTH, self.WINDOW_HEIGHT)
        self._center_on_screen()
        self.setAttribute(Qt.WA_DeleteOnClose, False)

        central = QWidget()
        self.setCentralWidget(central)

        # 水平布局：左侧栏 + 右侧主区域
        main_row = QHBoxLayout(central)
        main_row.setContentsMargins(0, 0, 0, 0)
        main_row.setSpacing(0)

        # ============================================================
        # 左侧分类栏
        # ============================================================
        sidebar = QWidget()
        sidebar.setObjectName("categorySidebar")
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(8, 12, 8, 12)
        sidebar_layout.setSpacing(6)

        # 分类标题行
        cat_header_row = QHBoxLayout()
        cat_header_row.setContentsMargins(4, 0, 0, 0)
        cat_header = QLabel("📂 分类")
        cat_header.setObjectName("categoryHeader")
        cat_header_row.addWidget(cat_header, stretch=1)

        add_cat_btn = QPushButton("＋")
        add_cat_btn.setObjectName("catHeaderAddBtn")
        add_cat_btn.setFixedSize(22, 22)
        add_cat_btn.setToolTip("新建分类")
        add_cat_btn.setCursor(Qt.PointingHandCursor)
        add_cat_btn.clicked.connect(self._on_add_category)
        cat_header_row.addWidget(add_cat_btn)

        sidebar_layout.addLayout(cat_header_row)

        # 分类列表
        self._category_list = QListWidget()
        self._category_list.setObjectName("categoryList")
        self._category_list.setCursor(Qt.PointingHandCursor)
        self._category_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self._category_list.customContextMenuRequested.connect(
            self._on_category_context_menu
        )
        self._category_list.currentRowChanged.connect(self._on_category_changed)
        sidebar_layout.addWidget(self._category_list, stretch=1)

        # 分类操作按钮
        cat_btn_row = QHBoxLayout()
        cat_btn_row.setSpacing(4)

        add_btn = QPushButton("＋")
        add_btn.setObjectName("catAddBtn")
        add_btn.setToolTip("新建分类")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.clicked.connect(self._on_add_category)
        cat_btn_row.addWidget(add_btn)

        rename_btn = QPushButton("✎")
        rename_btn.setObjectName("catRenameBtn")
        rename_btn.setToolTip("重命名分类")
        rename_btn.setCursor(Qt.PointingHandCursor)
        rename_btn.clicked.connect(self._on_rename_category)
        cat_btn_row.addWidget(rename_btn)

        del_btn = QPushButton("🗑")
        del_btn.setObjectName("catDelBtn")
        del_btn.setToolTip("删除分类")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.clicked.connect(self._on_delete_category)
        cat_btn_row.addWidget(del_btn)

        sidebar_layout.addLayout(cat_btn_row)
        main_row.addWidget(sidebar)

        # ============================================================
        # 右侧主区域
        # ============================================================
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(12, 12, 12, 12)
        right_layout.setSpacing(10)

        # --- 顶部工具栏 ---
        tool_layout = QHBoxLayout()
        tool_layout.setSpacing(8)

        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("搜索标题或内容...")
        self._search_edit.setObjectName("listSearchEdit")
        self._search_edit.setFixedWidth(180)
        self._search_edit.textChanged.connect(self._on_search_text_changed)
        tool_layout.addWidget(self._search_edit)

        tool_layout.addWidget(QLabel("从"))

        self._date_from = QDateEdit()
        self._date_from.setCalendarPopup(True)
        self._date_from.setDate(QDate.currentDate().addMonths(-1))
        self._date_from.setDisplayFormat("yyyy-MM-dd")
        self._date_from.setObjectName("listDateEdit")
        tool_layout.addWidget(self._date_from)

        tool_layout.addWidget(QLabel("到"))

        self._date_to = QDateEdit()
        self._date_to.setCalendarPopup(True)
        self._date_to.setDate(QDate.currentDate())
        self._date_to.setDisplayFormat("yyyy-MM-dd")
        self._date_to.setObjectName("listDateEdit")
        tool_layout.addWidget(self._date_to)

        filter_btn = QPushButton("筛选")
        filter_btn.setObjectName("listFilterBtn")
        filter_btn.setCursor(Qt.PointingHandCursor)
        filter_btn.clicked.connect(self._do_search)
        tool_layout.addWidget(filter_btn)

        reset_btn = QPushButton("重置")
        reset_btn.setObjectName("listResetBtn")
        reset_btn.setProperty("cssClass", "secondary")
        reset_btn.setStyleSheet("")
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.clicked.connect(self._on_reset)
        tool_layout.addWidget(reset_btn)

        tool_layout.addStretch()

        self._count_label = QLabel("共 0 条")
        self._count_label.setObjectName("listCountLabel")
        tool_layout.addWidget(self._count_label)

        right_layout.addLayout(tool_layout)

        # --- 表格 ---
        self._table = QTableWidget()
        self._table.setObjectName("noteTable")
        self._table.setColumnCount(7)
        self._table.setHorizontalHeaderLabels(
            ["序号", "时间", "类型", "缩略图", "标题", "备注", "操作"]
        )
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.doubleClicked.connect(self._on_row_double_clicked)
        self._table.setContextMenuPolicy(Qt.CustomContextMenu)
        self._table.customContextMenuRequested.connect(
            self._on_table_context_menu
        )

        # 列宽
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(COL_INDEX, QHeaderView.Fixed)
        header.setSectionResizeMode(COL_TIME, QHeaderView.Fixed)
        header.setSectionResizeMode(COL_TYPE, QHeaderView.Fixed)
        header.setSectionResizeMode(COL_THUMB, QHeaderView.Fixed)
        header.setSectionResizeMode(COL_TITLE, QHeaderView.Stretch)
        header.setSectionResizeMode(COL_PREVIEW, QHeaderView.Stretch)
        header.setSectionResizeMode(COL_ACTION, QHeaderView.Fixed)

        self._table.setColumnWidth(COL_INDEX, 50)
        self._table.setColumnWidth(COL_TIME, 110)
        self._table.setColumnWidth(COL_TYPE, 80)
        self._table.setColumnWidth(COL_THUMB, THUMB_WIDTH + 10)
        self._table.setColumnWidth(COL_ACTION, 240)

        right_layout.addWidget(self._table, stretch=1)

        # --- 状态栏 ---
        self._status_bar = QStatusBar()
        self._status_bar.setObjectName("listStatusBar")
        self.setStatusBar(self._status_bar)

        # --- 底部按钮行 ---
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)
        bottom_layout.addStretch()

        export_all_btn = QPushButton("导出全部")
        export_all_btn.setObjectName("listExportAllBtn")
        export_all_btn.setProperty("cssClass", "secondary")
        export_all_btn.setStyleSheet("")
        export_all_btn.setCursor(Qt.PointingHandCursor)
        export_all_btn.clicked.connect(self._on_export_all)
        bottom_layout.addWidget(export_all_btn)

        right_layout.addLayout(bottom_layout)
        main_row.addWidget(right_widget, stretch=1)

    def _center_on_screen(self):
        screen = QApplication.primaryScreen()
        if screen:
            geom = screen.availableGeometry()
            x = (geom.width() - self.WINDOW_WIDTH) // 2 + geom.left()
            y = (geom.height() - self.WINDOW_HEIGHT) // 2 + geom.top()
            self.move(x, y)

    # ============================================================
    # 分类管理
    # ============================================================
    def _get_db(self):
        return QApplication.instance().property("database")

    def _load_categories(self):
        """加载分类列表到侧边栏"""
        self._category_list.blockSignals(True)
        self._category_list.clear()

        # "全部" 作为默认项
        all_item = QListWidgetItem("📂 全部")
        all_item.setData(Qt.UserRole, None)  # None = 全部笔记
        self._category_list.addItem(all_item)

        db = self._get_db()
        if db:
            for cat in db.get_all_categories():
                item = QListWidgetItem(f"📂 {cat['name']}")
                item.setData(Qt.UserRole, cat["id"])
                self._category_list.addItem(item)

        # 恢复选中
        self._category_list.setCurrentRow(0)
        self._category_list.blockSignals(False)

    def _on_category_changed(self, row: int):
        """切换分类筛选"""
        if row < 0:
            return
        item = self._category_list.item(row)
        if item:
            self._current_category_id = item.data(Qt.UserRole)
            self.refresh_notes(
                keyword=self._search_edit.text().strip(),
                date_from=self._date_from.date().toString("yyyy-MM-dd"),
                date_to=self._date_to.date().toString("yyyy-MM-dd") + "T23:59:59",
            )

    def _on_category_context_menu(self, pos: QPoint):
        """右键分类 → 重命名 / 删除"""
        item = self._category_list.itemAt(pos)
        if item is None:
            return
        cat_id = item.data(Qt.UserRole)
        if cat_id is None:  # "全部" 不可操作
            return

        menu = QMenu(self)
        rename_action = QAction("重命名", self)
        rename_action.triggered.connect(self._on_rename_category)
        delete_action = QAction("删除", self)
        delete_action.triggered.connect(self._on_delete_category)
        menu.addAction(rename_action)
        menu.addAction(delete_action)
        menu.exec_(self._category_list.viewport().mapToGlobal(pos))

    def _selected_category_id(self) -> int | None:
        """获取当前选中的分类 id（None = 全部或未选中）"""
        item = self._category_list.currentItem()
        if item is None:
            return None
        return item.data(Qt.UserRole)

    def _on_add_category(self):
        """新建分类"""
        name, ok = QInputDialog.getText(
            self, "新建分类", "输入分类名称："
        )
        if not ok or not name.strip():
            return
        db = self._get_db()
        if db is None:
            return
        cid = db.add_category(name.strip())
        if cid:
            self._load_categories()
            # 选中新建的分类
            for i in range(self._category_list.count()):
                item = self._category_list.item(i)
                if item and item.data(Qt.UserRole) == cid:
                    self._category_list.setCurrentRow(i)
                    break
        else:
            QMessageBox.warning(self, "错误", "分类名重复或创建失败。")

    def _on_rename_category(self):
        """重命名当前选中的分类"""
        cat_id = self._selected_category_id()
        if cat_id is None:
            QMessageBox.information(self, "提示", "请先选中一个分类。")
            return
        item = self._category_list.currentItem()
        old_name = item.text().replace("📂 ", "")
        name, ok = QInputDialog.getText(
            self, "重命名分类", "输入新名称：", text=old_name
        )
        if not ok or not name.strip():
            return
        db = self._get_db()
        if db and db.rename_category(cat_id, name.strip()):
            self._load_categories()

    def _on_delete_category(self):
        """删除当前选中的分类"""
        cat_id = self._selected_category_id()
        if cat_id is None:
            QMessageBox.information(self, "提示", "请先选中一个分类。")
            return
        item = self._category_list.currentItem()
        cat_name = item.text().replace("📂 ", "")
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除分类「{cat_name}」吗？\n分类下的笔记将变为『无分类』。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        db = self._get_db()
        if db and db.delete_category(cat_id):
            self._load_categories()

    # ============================================================
    # 窗口事件
    # ============================================================
    def showEvent(self, event):
        """每次显示时自动刷新列表"""
        super().showEvent(event)
        self._load_categories()
        self.refresh_notes()

    def closeEvent(self, event):
        """关闭窗口时仅隐藏，不销毁"""
        self.hide()
        event.ignore()

    # ============================================================
    # 数据刷新
    # ============================================================
    def refresh_notes(
        self,
        keyword: str = "",
        date_from: str = "",
        date_to: str = "",
    ):
        """从数据库读取笔记并填充表格"""
        db = self._get_db()
        if db is None:
            return

        notes = db.get_all_notes(
            keyword=keyword,
            date_from=date_from,
            date_to=date_to,
            category_id=self._current_category_id,
        )

        self._table.setRowCount(len(notes))

        for i, note in enumerate(notes):
            self._fill_row(i, note)

        self._count_label.setText(f"共 {len(notes)} 条")

        # 状态栏
        parts = []
        if self._current_category_id is not None:
            item = self._category_list.currentItem()
            if item:
                parts.append(f"分类: {item.text().replace('📂 ', '')}")
        if keyword:
            parts.append(f"搜索: {keyword}")
        if date_from:
            parts.append(f"从 {date_from}")
        if date_to:
            parts.append(f"到 {date_to}")
        filter_text = ", ".join(parts) if parts else "全部笔记"
        self._status_bar.showMessage(
            f"{filter_text}  |  共 {len(notes)} 条"
        )

    def _fill_row(self, row: int, note: dict):
        """填充一行数据"""
        note_id = note["id"]

        # 序号
        self._set_cell(row, COL_INDEX, str(row + 1), Qt.AlignCenter)

        # 时间
        created = note.get("created_at", "")
        time_str = self._format_time(created)
        self._set_cell(row, COL_TIME, time_str, Qt.AlignCenter)

        # 类型
        shot_type = note.get("shot_type", "none")
        type_text = SHOT_TYPE_MAP.get(shot_type, "📝 纯文字")
        self._set_cell(row, COL_TYPE, type_text, Qt.AlignCenter)

        # 缩略图
        screenshot = note.get("screenshot", "")
        if screenshot:
            widget = self._create_thumbnail_widget(screenshot)
            self._table.setCellWidget(row, COL_THUMB, widget)
        else:
            self._set_cell(row, COL_THUMB, "—", Qt.AlignCenter)

        # 标题
        title = note.get("title", "") or "(无标题)"
        self._set_cell(row, COL_TITLE, title, Qt.AlignLeft | Qt.AlignVCenter)

        # 备注（前30字）
        content = note.get("content", "") or ""
        preview = content[:30] + ("..." if len(content) > 30 else "")
        if not preview:
            preview = "—"
        self._set_cell(
            row, COL_PREVIEW, preview, Qt.AlignLeft | Qt.AlignVCenter
        )

        # 操作按钮
        category_id = note.get("category_id")
        action_widget = self._create_action_widget(note_id, category_id)
        self._table.setCellWidget(row, COL_ACTION, action_widget)

        # 行高和斑马纹
        self._table.setRowHeight(row, ROW_HEIGHT)

        # 存储 note_id 到序号列
        item = self._table.item(row, COL_INDEX)
        if item:
            item.setData(Qt.UserRole, note_id)

    # ============================================================
    # 辅助
    # ============================================================
    def _set_cell(self, row: int, col: int, text: str, align: int):
        item = QTableWidgetItem(text)
        item.setTextAlignment(align)
        self._table.setItem(row, col, item)

    @staticmethod
    def _format_time(iso_str: str) -> str:
        """ISO 时间 → 'MM-DD HH:MM'"""
        if not iso_str:
            return ""
        try:
            dt = datetime.fromisoformat(iso_str)
            return dt.strftime("%m-%d %H:%M")
        except ValueError:
            return iso_str[:16]

    def _create_thumbnail_widget(self, path: str) -> QLabel:
        """创建缩略图 QLabel"""
        label = QLabel()
        label.setFixedSize(THUMB_WIDTH, THUMB_HEIGHT)
        label.setAlignment(Qt.AlignCenter)
        label.setObjectName("listThumbnail")

        pixmap = QPixmap(path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                THUMB_WIDTH, THUMB_HEIGHT,
                Qt.KeepAspectRatio, Qt.SmoothTransformation,
            )
            label.setPixmap(scaled)
        else:
            label.setText("—")

        return label

    def _create_action_widget(self, note_id: int, category_id: int | None) -> QWidget:
        """创建操作按钮组 [查看] [编辑] [分类/移动] [删除]"""
        widget = QWidget()
        widget.setObjectName("actionWidget")
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(2, 0, 2, 0)
        layout.setSpacing(4)

        view_btn = QPushButton("查看")
        view_btn.setObjectName("actionViewBtn")
        view_btn.setCursor(Qt.PointingHandCursor)
        view_btn.clicked.connect(lambda: self._on_view(note_id))
        layout.addWidget(view_btn)

        edit_btn = QPushButton("编辑")
        edit_btn.setObjectName("actionEditBtn")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.clicked.connect(lambda: self._on_edit(note_id))
        layout.addWidget(edit_btn)

        if category_id is not None:
            # 已分类 → 显示分类名，点击可更改
            cat_name = self._get_category_name(category_id) or "未知"
            cat_btn = QPushButton(f"📂 {cat_name}")
            cat_btn.setObjectName("actionCatBtn")
            cat_btn.setCursor(Qt.PointingHandCursor)
            cat_btn.setToolTip("点击更改分类")
            cat_btn.clicked.connect(
                lambda checked, nid=note_id, btn=cat_btn: self._show_move_menu(btn, nid)
            )
            layout.addWidget(cat_btn)
        else:
            # 未分类 → 显示移动按钮
            move_btn = QPushButton("移动 ▾")
            move_btn.setObjectName("actionMoveBtn")
            move_btn.setCursor(Qt.PointingHandCursor)
            move_btn.clicked.connect(
                lambda checked, nid=note_id, btn=move_btn: self._show_move_menu(btn, nid)
            )
            layout.addWidget(move_btn)

        del_btn = QPushButton("删除")
        del_btn.setObjectName("actionDelBtn")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.clicked.connect(lambda: self._on_delete(note_id))
        layout.addWidget(del_btn)

        return widget

    def _get_category_name(self, category_id: int) -> str | None:
        """根据分类 id 获取分类名"""
        db = self._get_db()
        if db:
            for cat in db.get_all_categories():
                if cat["id"] == category_id:
                    return cat["name"]
        return None

    def _show_move_menu(self, btn: QPushButton, note_id: int):
        """点击移动按钮 → 弹出分类选择菜单"""
        db = self._get_db()
        if db is None:
            return

        menu = QMenu(self)

        none_action = QAction("（无分类）", self)
        none_action.triggered.connect(
            lambda: self._move_note_to_category(note_id, None)
        )
        menu.addAction(none_action)
        menu.addSeparator()

        for cat in db.get_all_categories():
            action = QAction(f"📂 {cat['name']}", self)
            action.triggered.connect(
                lambda checked, cid=cat["id"]: self._move_note_to_category(note_id, cid)
            )
            menu.addAction(action)

        menu.addSeparator()
        new_cat_action = QAction("＋ 新增分类", self)
        new_cat_action.triggered.connect(
            lambda: self._new_category_and_move(note_id)
        )
        menu.addAction(new_cat_action)

        menu.exec_(btn.mapToGlobal(btn.rect().bottomLeft()))

    def _new_category_and_move(self, note_id: int):
        """新建分类并将笔记移入"""
        name, ok = QInputDialog.getText(
            self, "新建分类", "输入分类名称："
        )
        if not ok or not name.strip():
            return
        db = self._get_db()
        if db is None:
            return
        cid = db.add_category(name.strip())
        if cid:
            db.update_note_category(note_id, cid)
            self._load_categories()
            self._do_search()
        else:
            QMessageBox.warning(self, "错误", "分类名重复或创建失败。")

    # ============================================================
    # 搜索 / 筛选
    # ============================================================
    def _on_search_text_changed(self):
        """搜索框文字变化 → 300ms 防抖"""
        self._debounce_timer.start()

    def _do_search(self):
        """执行搜索"""
        keyword = self._search_edit.text().strip()
        date_from = self._date_from.date().toString("yyyy-MM-dd")
        date_to = self._date_to.date().toString("yyyy-MM-dd")
        date_to_full = date_to + "T23:59:59"
        self.refresh_notes(
            keyword=keyword, date_from=date_from, date_to=date_to_full
        )

    def _on_reset(self):
        """重置筛选条件"""
        self._search_edit.clear()
        self._date_from.setDate(QDate.currentDate().addMonths(-1))
        self._date_to.setDate(QDate.currentDate())
        self._category_list.setCurrentRow(0)
        self.refresh_notes()

    # ============================================================
    # 操作
    # ============================================================
    def _on_row_double_clicked(self, index):
        """双击行 → 查看"""
        note_id = self._get_note_id_from_row(index.row())
        if note_id:
            self._on_view(note_id)

    def _get_note_id_from_row(self, row: int) -> int | None:
        item = self._table.item(row, COL_INDEX)
        if item:
            return item.data(Qt.UserRole)
        return None

    def _on_table_context_menu(self, pos: QPoint):
        """右键表格行 → 移动到分类"""
        row = self._table.rowAt(pos.y())
        if row < 0:
            return
        note_id = self._get_note_id_from_row(row)
        if note_id is None:
            return

        db = self._get_db()
        if db is None:
            return

        menu = QMenu(self)
        move_menu = menu.addMenu("移动到分类")

        none_action = QAction("（无分类）", self)
        none_action.triggered.connect(
            lambda: self._move_note_to_category(note_id, None)
        )
        move_menu.addAction(none_action)
        move_menu.addSeparator()

        for cat in db.get_all_categories():
            action = QAction(f"📂 {cat['name']}", self)
            action.triggered.connect(
                lambda checked, cid=cat["id"]: self._move_note_to_category(note_id, cid)
            )
            move_menu.addAction(action)

        menu.exec_(self._table.viewport().mapToGlobal(pos))

    def _move_note_to_category(self, note_id: int, category_id: int | None):
        """将笔记移动到指定分类"""
        db = self._get_db()
        if db:
            db.update_note_category(note_id, category_id)
            self._do_search()

    def _on_view(self, note_id: int):
        """打开查看器"""
        note = self._get_note(note_id)
        if note:
            from ui.viewer import NoteViewer
            viewer = NoteViewer(note, parent=self)
            viewer.note_updated.connect(
                lambda: self.refresh_notes(
                    self._search_edit.text().strip(),
                    self._date_from.date().toString("yyyy-MM-dd"),
                    self._date_to.date().toString("yyyy-MM-dd") + "T23:59:59",
                )
            )
            viewer.exec_()

    def _on_edit(self, note_id: int):
        """打开编辑弹窗（编辑模式）"""
        note = self._get_note(note_id)
        if note:
            from ui.note_dialog import NoteDialog
            dialog = NoteDialog(
                parent=self,
                note_id=note_id,
                title=note.get("title", ""),
                content=note.get("content", ""),
                category_id=note.get("category_id"),
            )
            dialog.note_saved.connect(
                lambda nid: self._do_search()
            )
            dialog.exec_()

    def _on_export_all(self):
        """批量导出全部笔记为 HTML"""
        db = self._get_db()
        if not db:
            return
        notes = db.get_all_notes()
        if not notes:
            QMessageBox.information(self, "提示", "没有可导出的笔记。")
            return

        folder = QFileDialog.getExistingDirectory(
            self, "选择导出文件夹"
        )
        if not folder:
            return

        try:
            export_all_html(notes, folder)
            QMessageBox.information(
                self, "导出成功",
                f"已导出 {len(notes)} 条笔记到:\n{folder}"
            )
        except Exception as e:
            QMessageBox.warning(self, "导出失败", str(e))

    def _on_delete(self, note_id: int):
        """删除笔记"""
        note = self._get_note(note_id)
        if not note:
            return

        title = note.get("title") or "无标题"
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除笔记「{title}」吗？\n关联的截图也会被删除。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            db = self._get_db()
            if db:
                db.delete_note(note_id)
            self._do_search()

    def _get_note(self, note_id: int) -> dict | None:
        db = self._get_db()
        if db:
            return db.get_note(note_id)
        return None
