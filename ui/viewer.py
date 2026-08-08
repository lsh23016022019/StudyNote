"""
StudyNote 截图大图查看器

展示笔记详情 + 截图大图，支持编辑、删除、导出。
"""

import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit,
    QScrollArea, QMessageBox, QFileDialog,
    QWidget, QFrame, QApplication,
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QPixmap, QFont, QPainter, QColor, QPen

from core.export import export_note_html


SHOT_TYPE_MAP = {
    "fullscreen": "📷 全屏",
    "region": "✂ 区域",
    "none": "📝 纯文字",
}


class FullscreenViewer(QWidget):
    """全屏图片查看器 — 点击或 ESC 关闭"""

    def __init__(self, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self._pixmap = pixmap
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setCursor(Qt.BlankCursor)
        self.setStyleSheet("background: black;")
        # 覆盖所有屏幕
        self._set_full_geometry()
        # 3 秒后隐藏提示文字
        self._hint_timer = QTimer(self)
        self._hint_timer.setSingleShot(True)
        self._hint_timer.timeout.connect(self.update)
        self._hint_timer.start(3000)
        self.showFullScreen()

    def _set_full_geometry(self):
        """覆盖虚拟桌面全部区域"""
        from PyQt5.QtWidgets import QApplication
        screens = QApplication.screens()
        if not screens:
            self.setGeometry(0, 0, 1920, 1080)
            return
        rect = screens[0].geometry()
        for s in screens[1:]:
            rect = rect.united(s.geometry())
        self.setGeometry(rect)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 黑色背景
        painter.fillRect(self.rect(), QColor(0, 0, 0))

        # 居中绘制图片，等比缩放适配屏幕
        if not self._pixmap.isNull():
            avail_w = self.width() - 80
            avail_h = self.height() - 80
            scaled = self._pixmap.scaled(
                avail_w, avail_h,
                Qt.KeepAspectRatio, Qt.SmoothTransformation,
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)

        # 底部提示文字（前 3 秒显示）
        if self._hint_timer.isActive():
            hint = "按 ESC 或点击鼠标关闭"
            painter.setPen(QPen(QColor(255, 255, 255, 100)))
            font = painter.font()
            font.setPointSize(12)
            painter.setFont(font)
            painter.drawText(
                0, self.height() - 40,
                self.width(), 30,
                Qt.AlignCenter, hint,
            )

        painter.end()

    def mousePressEvent(self, event):
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()


class NoteViewer(QDialog):
    """截图大图查看器"""

    note_updated = pyqtSignal()

    DIALOG_WIDTH = 720
    DIALOG_HEIGHT = 640
    IMAGE_MAX_HEIGHT = 400

    def __init__(self, note: dict, parent=None):
        super().__init__(parent)
        self._note = note
        self._init_ui()

    # ============================================================
    # UI
    # ============================================================
    def _init_ui(self):
        self.setWindowTitle("StudyNote — 查看笔记")
        self.resize(self.DIALOG_WIDTH, self.DIALOG_HEIGHT)
        self.setMinimumSize(500, 400)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowContextHelpButtonHint
        )
        self.setAttribute(Qt.WA_DeleteOnClose, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # --- 头部信息 ---
        header = self._build_header()
        layout.addWidget(header)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("viewerSeparator")
        layout.addWidget(line)

        # --- 截图区域 ---
        screenshot = self._note.get("screenshot", "")
        if screenshot and os.path.exists(screenshot):
            img_widget = self._build_screenshot_view(screenshot)
            layout.addWidget(img_widget, stretch=1)
        else:
            placeholder = QLabel("此笔记无截图")
            placeholder.setAlignment(Qt.AlignCenter)
            placeholder.setObjectName("viewerNoImage")
            placeholder.setMinimumHeight(100)
            layout.addWidget(placeholder, stretch=1)

        # --- 笔记内容 ---
        content = self._note.get("content", "")
        if content.strip():
            content_label = QLabel("笔记内容：")
            content_label.setObjectName("viewerContentLabel")
            layout.addWidget(content_label)

            content_edit = QTextEdit()
            content_edit.setPlainText(content)
            content_edit.setReadOnly(True)
            content_edit.setObjectName("viewerContentEdit")
            content_edit.setMinimumHeight(80)
            content_edit.setMaximumHeight(150)
            layout.addWidget(content_edit)

        # --- 底部按钮 ---
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        edit_btn = QPushButton("编辑")
        edit_btn.setObjectName("viewerEditBtn")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.clicked.connect(self._on_edit)
        btn_layout.addWidget(edit_btn)

        # 仅当有截图时显示全屏按钮
        screenshot = self._note.get("screenshot", "")
        if screenshot and os.path.exists(screenshot):
            fullscreen_btn = QPushButton("🔍 全屏")
            fullscreen_btn.setObjectName("viewerFullscreenBtn")
            fullscreen_btn.setProperty("cssClass", "secondary")
            fullscreen_btn.setStyleSheet("")
            fullscreen_btn.setCursor(Qt.PointingHandCursor)
            fullscreen_btn.clicked.connect(self._on_fullscreen)
            btn_layout.addWidget(fullscreen_btn)

        delete_btn = QPushButton("删除")
        delete_btn.setObjectName("viewerDeleteBtn")
        delete_btn.setProperty("cssClass", "danger")
        delete_btn.setStyleSheet("")
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.clicked.connect(self._on_delete)
        btn_layout.addWidget(delete_btn)

        export_btn = QPushButton("导出")
        export_btn.setObjectName("viewerExportBtn")
        export_btn.setProperty("cssClass", "secondary")
        export_btn.setStyleSheet("")
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.clicked.connect(self._on_export)
        btn_layout.addWidget(export_btn)

        btn_layout.addStretch()

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("viewerCloseBtn")
        close_btn.setProperty("cssClass", "secondary")
        close_btn.setStyleSheet("")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)

    def _build_header(self) -> QWidget:
        """构建头部信息 widget"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # 左侧：标题 + 时间 + 类型
        left = QVBoxLayout()
        left.setSpacing(4)

        title = self._note.get("title") or "(无标题)"
        title_label = QLabel(title)
        title_label.setObjectName("viewerTitle")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        left.addWidget(title_label)

        created = self._note.get("created_at", "")
        time_str = self._format_time(created)
        shot_type = self._note.get("shot_type", "none")
        type_str = SHOT_TYPE_MAP.get(shot_type, "📝 纯文字")

        # 分类
        cat_name = self._get_category_name()
        if cat_name:
            meta_text = f"{time_str}  |  {type_str}  |  📂 {cat_name}"
        else:
            meta_text = f"{time_str}  |  {type_str}"

        meta_label = QLabel(meta_text)
        meta_label.setObjectName("viewerMeta")
        left.addWidget(meta_label)

        layout.addLayout(left, stretch=1)

        return widget

    def _build_screenshot_view(self, path: str) -> QWidget:
        """构建带滚动条的截图显示区域"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("viewerScrollArea")
        scroll.setFrameShape(QFrame.NoFrame)

        pixmap = QPixmap(path)
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        label.setObjectName("viewerImageLabel")

        if not pixmap.isNull():
            # 缩放到可用宽度
            scaled = pixmap.scaledToWidth(
                self.DIALOG_WIDTH - 60, Qt.SmoothTransformation
            )
            label.setPixmap(scaled)

        scroll.setWidget(label)
        return scroll

    @staticmethod
    def _format_time(iso_str: str) -> str:
        if not iso_str:
            return ""
        try:
            dt = datetime.fromisoformat(iso_str)
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return iso_str[:16]

    def _get_category_name(self) -> str | None:
        """获取当前笔记的分类名称"""
        cat_id = self._note.get("category_id")
        if cat_id is None:
            return None
        app = QApplication.instance()
        db = app.property("database") if app else None
        if db:
            cats = db.get_all_categories()
            for c in cats:
                if c["id"] == cat_id:
                    return c["name"]
        return None

    # ============================================================
    # 操作回调
    # ============================================================
    def _on_edit(self):
        """打开编辑弹窗（编辑模式）"""
        from ui.note_dialog import NoteDialog

        dialog = NoteDialog(
            parent=self,
            note_id=self._note["id"],
            title=self._note.get("title", ""),
            content=self._note.get("content", ""),
            category_id=self._note.get("category_id"),
        )
        dialog.note_saved.connect(self._on_note_updated)
        dialog.exec_()

    def _on_fullscreen(self):
        """全屏查看截图"""
        screenshot = self._note.get("screenshot", "")
        if screenshot and os.path.exists(screenshot):
            pixmap = QPixmap(screenshot)
            if not pixmap.isNull():
                self._fullscreen = FullscreenViewer(pixmap, parent=self)
                self._fullscreen.show()

    def _on_note_updated(self, note_id: int):
        """编辑保存后刷新查看器"""
        db = QApplication.instance().property("database")
        if db:
            updated = db.get_note(note_id)
            if updated:
                self._note = updated
                self._rebuild_ui()
                self.note_updated.emit()

    def _rebuild_ui(self):
        """重建 UI 内容（编辑后刷新）"""
        # 清除旧布局内容
        layout = self.layout()
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._init_ui()

    def _on_delete(self):
        """删除笔记"""
        title = self._note.get("title") or "无标题"
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除笔记「{title}」吗？\n关联的截图也会被删除。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            db = QApplication.instance().property("database")
            if db:
                db.delete_note(self._note["id"])
            self.note_updated.emit()
            self.close()

    def _on_export(self):
        """导出笔记为 HTML 文件（截图 base64 内嵌）"""
        title = self._note.get("title") or "无标题"
        created = self._note.get("created_at", "")[:10]
        default_name = f"StudyNote_{title}_{created}.html"
        # 过滤非法文件名字符
        default_name = default_name.replace("/", "_").replace("\\", "_")

        dest, _ = QFileDialog.getSaveFileName(
            self, "导出笔记", default_name,
            "HTML 文件 (*.html);;所有文件 (*)",
        )
        if dest:
            try:
                export_note_html(self._note, dest)
                print(f"[导出] 笔记已导出到: {dest}")
            except Exception as e:
                QMessageBox.warning(self, "导出失败", str(e))
