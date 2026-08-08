"""
StudyNote 悬浮置顶工具栏

无边框 + 始终置顶的悬浮工具栏，提供快捷操作入口。
支持最小化为悬浮球、自定义绘制圆角阴影。
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout,
    QPushButton, QApplication, QGraphicsDropShadowEffect,
)
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QRectF, QSize
from PyQt5.QtGui import (
    QMouseEvent, QPainter, QBrush, QColor, QPen, QPainterPath,
)

from core.screenshot import ScreenshotEngine


class FloatBall(QWidget):
    """最小化后的悬浮球 — 40x40 蓝色圆点，点击恢复工具栏"""

    BALL_SIZE = 40

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos: QPoint | None = None
        self.setFixedSize(self.BALL_SIZE, self.BALL_SIZE)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("StudyNote — 点击恢复工具栏")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 外圈光晕
        glow = QColor(84, 110, 122, 40)
        painter.setBrush(QBrush(glow))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, self.BALL_SIZE, self.BALL_SIZE)

        # 蓝色圆点
        margin = 4
        ball_color = QColor(84, 110, 122)
        painter.setBrush(QBrush(ball_color))
        painter.drawEllipse(
            margin, margin,
            self.BALL_SIZE - margin * 2,
            self.BALL_SIZE - margin * 2,
        )

        # 内圈白色小点
        inner = 12
        painter.setBrush(QBrush(QColor(255, 255, 255, 180)))
        painter.drawEllipse(
            (self.BALL_SIZE - inner) // 2,
            (self.BALL_SIZE - inner) // 2,
            inner, inner,
        )

        painter.end()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            delta = event.globalPos() - (
                self.frameGeometry().topLeft()
                + QPoint(self._drag_pos or QPoint(0, 0))
            )
            # 几乎没有移动 → 视为点击
            if delta.manhattanLength() < 5:
                self._on_click()

    def _on_click(self):
        """点击 → 通知父级恢复工具栏"""
        parent = self.parent()
        if parent and hasattr(parent, "restore_from_ball"):
            parent.restore_from_ball()


class FloatingToolbar(QMainWindow):
    """悬浮置顶工具栏（圆角 + 阴影自绘）"""

    TOOLBAR_WIDTH = 600
    TOOLBAR_HEIGHT = 44
    MARGIN = 20
    RADIUS = 12

    def __init__(self):
        super().__init__()
        self._screenshot_engine = ScreenshotEngine()
        self._drag_pos: QPoint | None = None
        self._float_ball: FloatBall | None = None
        self._init_ui()

    # ============================================================
    # UI 初始化
    # ============================================================
    def _init_ui(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self.setFixedSize(self.TOOLBAR_WIDTH, self.TOOLBAR_HEIGHT)

        # 初始位置：屏幕右上角
        screen = QApplication.primaryScreen()
        if screen:
            geom = screen.availableGeometry()
            x = geom.right() - self.TOOLBAR_WIDTH - self.MARGIN
            y = geom.top() + self.MARGIN
            self.move(x, y)

        # 中央 widget（承载布局，背景透明由 paintEvent 绘制）
        central = QWidget()
        central.setObjectName("toolbarCentral")
        central.setStyleSheet(
            "#toolbarCentral { background: transparent; }"
        )
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(14, 6, 10, 6)
        layout.setSpacing(4)

        # --- 左侧 logo 圆点 ---
        logo = QWidget()
        logo.setFixedSize(8, 8)
        logo.setObjectName("toolbarLogo")
        logo.setStyleSheet(
            "#toolbarLogo { background: #546e7a; border-radius: 4px; }"
        )
        layout.addWidget(logo)

        # --- 功能按钮 ---
        buttons = [
            ("📷 全屏", self._on_fullscreen),
            ("✂ 区域", self._on_region),
            ("📝 记笔记", self._on_new_note),
            ("📋 列表", self._on_note_list),
            ("⚙ 设置", self._on_settings),
            ("ℹ 关于", self._on_about),
            ("✕ 退出", self._on_quit),
        ]

        for text, callback in buttons:
            btn = QPushButton(text)
            btn.setObjectName("toolbarBtn")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(callback)
            if "退出" in text:
                btn.setProperty("cssClass", "quit")
                btn.setStyleSheet("")
            layout.addWidget(btn)

        # --- 最小化按钮 ---
        min_btn = QPushButton("—")
        min_btn.setObjectName("toolbarMinBtn")
        min_btn.setFixedSize(20, 20)
        min_btn.setCursor(Qt.PointingHandCursor)
        min_btn.setToolTip("最小化为悬浮球")
        min_btn.clicked.connect(self._on_minimize)
        layout.addWidget(min_btn)

        # --- 阴影效果 ---
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 60))
        central.setGraphicsEffect(shadow)

    # ============================================================
    # 自绘圆角背景
    # ============================================================
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 圆角矩形路径
        path = QPainterPath()
        rect = QRectF(0, 0, self.width(), self.height())
        path.addRoundedRect(rect, self.RADIUS, self.RADIUS)

        # 白色填充
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(Qt.NoPen)
        painter.drawPath(path)

        painter.end()

    # ============================================================
    # 无边框窗口拖动
    # ============================================================
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPos() - self._drag_pos)

    # ============================================================
    # 最小化 / 恢复
    # ============================================================
    def _on_minimize(self):
        """隐藏工具栏，显示悬浮球"""
        self.hide()
        self._float_ball = FloatBall(parent=self)
        self._float_ball.move(self.pos())
        self._float_ball.show()

    def restore_from_ball(self):
        """从悬浮球恢复工具栏"""
        if self._float_ball:
            self.move(self._float_ball.pos())
            self._float_ball.close()
            self._float_ball.deleteLater()
            self._float_ball = None
        self.show()
        self.raise_()
        self.activateWindow()

    def move_to_ball_pos(self, pos: QPoint):
        """更新悬浮球位置（拖动后同步）"""
        pass  # 悬浮球自己管理位置

    # ============================================================
    # 按钮回调
    # ============================================================
    def _on_fullscreen(self):
        self.hide()
        QTimer.singleShot(200, self._do_fullscreen_capture)

    def _do_fullscreen_capture(self):
        path = self._screenshot_engine.capture_fullscreen()
        self.show()
        print(f"[全屏截图] 已保存: {path}")
        self._show_note_dialog(path, shot_type="fullscreen")

    def _on_region(self):
        self.hide()
        QTimer.singleShot(200, self._do_region_capture)

    def _do_region_capture(self):
        from core.region_overlay import RegionOverlay

        self._overlay = RegionOverlay()
        self._overlay.region_captured.connect(self._on_region_captured)
        self._overlay.show()

    def _on_region_captured(self, filepath):
        self.show()
        if filepath:
            print(f"[区域截图] 已保存: {filepath}")
            self._show_note_dialog(filepath, shot_type="region")
        else:
            print("[区域截图] 已取消")

    def _on_new_note(self):
        self._show_note_dialog(screenshot_path=None, shot_type="none")

    def _on_note_list(self):
        from ui.note_list import NoteListWindow

        if hasattr(self, "_list_window") and self._list_window is not None:
            try:
                self._list_window.raise_()
                self._list_window.activateWindow()
                self._list_window.show()
                return
            except RuntimeError:
                pass

        self._list_window = NoteListWindow()
        self._list_window.show()

    def _on_settings(self):
        from ui.settings import SettingsDialog
        dialog = SettingsDialog(parent=self)
        dialog.exec_()

    def _on_about(self):
        from ui.about import AboutDialog
        dialog = AboutDialog(parent=self)
        dialog.exec_()

    def _show_note_dialog(
        self, screenshot_path: str | None = None, shot_type: str = "none"
    ):
        from ui.note_dialog import NoteDialog

        dialog = NoteDialog(
            parent=self,
            screenshot_path=screenshot_path,
            shot_type=shot_type,
        )
        dialog.note_saved.connect(
            lambda note_id: print(f"[工具栏] 笔记已保存, id={note_id}")
        )
        dialog.exec_()

    def _on_quit(self):
        QApplication.quit()
