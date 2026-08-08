"""
StudyNote 区域截图遮罩

全屏无边框置顶窗口，覆盖所有显示器：
- 显示全屏截图 + 半透明遮罩
- 鼠标拖动选择截取区域
- ESC 取消
"""

import os
from datetime import datetime

import mss
from PIL import Image

from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtCore import Qt, QRect, QPoint, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QColor, QPixmap, QBrush, QImage

from config import SCREENSHOT_DIR


class RegionOverlay(QWidget):
    """全屏遮罩，鼠标拖动选择截图区域"""

    # 截图完成信号：str = 保存路径, None = 取消
    region_captured = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self._start_point: QPoint | None = None
        self._end_point: QPoint | None = None
        self._fullscreen_pixmap: QPixmap | None = None

        self._init_ui()
        self._capture_fullscreen_bg()

    # ============================================================
    # 初始化
    # ============================================================
    def _init_ui(self):
        """设置为全屏无边框置顶窗口"""
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setCursor(Qt.CrossCursor)

        # 覆盖所有显示器的虚拟桌面区域
        virtual_geo = self._get_virtual_geometry()
        self.setGeometry(virtual_geo)

    @staticmethod
    def _get_virtual_geometry() -> QRect:
        """获取所有屏幕的包围矩形（虚拟桌面）"""
        screens = QApplication.screens()
        if not screens:
            return QRect(0, 0, 1920, 1080)
        rect = screens[0].geometry()
        for screen in screens[1:]:
            rect = rect.united(screen.geometry())
        return rect

    def _capture_fullscreen_bg(self):
        """使用 mss 截取全屏作为背景底图"""
        with mss.mss() as sct:
            # monitors[0] = 所有显示器的虚拟组合
            monitor = sct.monitors[0]
            screenshot = sct.grab(monitor)
            img = Image.frombytes(
                "RGB", screenshot.size, screenshot.bgra, "raw", "BGRX"
            )
            # PIL → QPixmap
            img_rgba = img.convert("RGBA")
            data = img_rgba.tobytes("raw", "RGBA")
            qimage = QImage(
                data, img.width, img.height, QImage.Format_RGBA8888
            )
            self._fullscreen_pixmap = QPixmap.fromImage(qimage)

    # ============================================================
    # 绘制
    # ============================================================
    def paintEvent(self, event):
        painter = QPainter(self)

        # 1. 绘制全屏截图作为背景
        if self._fullscreen_pixmap:
            painter.drawPixmap(self.rect(), self._fullscreen_pixmap)

        # 2. 半透明遮罩（alpha ≈ 128 ≈ 0.5）
        overlay_color = QColor(0, 0, 0, 128)
        painter.setBrush(QBrush(overlay_color))
        painter.setPen(Qt.NoPen)

        if self._start_point and self._end_point:
            sel = QRect(self._start_point, self._end_point).normalized()

            # 在选区外绘制遮罩（上、下、左、右四块）
            painter.drawRect(0, 0, self.width(), sel.top())               # 上
            painter.drawRect(
                0, sel.bottom() + 1,
                self.width(), self.height() - sel.bottom() - 1
            )                                                              # 下
            painter.drawRect(
                0, sel.top(),
                sel.left(), sel.height()
            )                                                              # 左
            painter.drawRect(
                sel.right() + 1, sel.top(),
                self.width() - sel.right() - 1, sel.height()
            )                                                              # 右

            # 选区边框 — 蓝色虚线
            pen = QPen(QColor(0, 120, 215), 2, Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(sel)
        else:
            # 尚未选择 → 全屏遮罩
            painter.drawRect(self.rect())

        painter.end()

    # ============================================================
    # 鼠标事件
    # ============================================================
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._start_point = event.pos()
            self._end_point = event.pos()
            self.update()

    def mouseMoveEvent(self, event):
        if self._start_point is not None:
            self._end_point = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._start_point and self._end_point:
            sel = QRect(self._start_point, self._end_point).normalized()
            if sel.width() > 5 and sel.height() > 5:
                filepath = self._crop_and_save(sel)
                self.region_captured.emit(filepath)
            else:
                # 选区太小，视为取消
                self.region_captured.emit(None)
            self.close()

    # ============================================================
    # 键盘事件
    # ============================================================
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.region_captured.emit(None)
            self.close()

    # ============================================================
    # 裁剪保存
    # ============================================================
    def _crop_and_save(self, rect: QRect) -> str:
        """裁剪选区并保存为 PNG，返回文件路径"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        existing = [
            f for f in os.listdir(SCREENSHOT_DIR)
            if f.startswith(timestamp) and f.endswith(".png")
        ]
        seq = len(existing) + 1
        filename = f"{timestamp}_{seq:03d}.png"
        filepath = os.path.join(SCREENSHOT_DIR, filename)

        cropped = self._fullscreen_pixmap.copy(rect)
        cropped.save(filepath, "PNG")

        return filepath
