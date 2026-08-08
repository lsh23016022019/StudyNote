"""
StudyNote 截图引擎

全屏截图：使用 mss 截取主显示器，保存为 PNG。
区域截图：弹出全屏遮罩，用户拖动选择区域后保存。
"""

import os
import mss
from datetime import datetime
from PIL import Image

from PyQt5.QtCore import QEventLoop

from config import SCREENSHOT_DIR


def capture_fullscreen() -> str:
    """
    截取主显示器全屏，保存为 PNG，返回文件路径。

    文件名格式：YYYYMMDD_HHMMSS_{3 位序号}.png
    序号通过扫描 SCREENSHOT_DIR 中同时间戳前缀的文件数量确定，
    确保同一秒内的多次截图不会相互覆盖。
    """
    # 生成时间戳前缀
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 扫描目录确定序号（从 001 开始）
    existing = [
        f for f in os.listdir(SCREENSHOT_DIR)
        if f.startswith(timestamp) and f.endswith(".png")
    ]
    seq = len(existing) + 1
    filename = f"{timestamp}_{seq:03d}.png"
    filepath = os.path.join(SCREENSHOT_DIR, filename)

    # 截取主显示器（monitors[0] = 所有显示器合集，monitors[1] = 主显示器）
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        screenshot = sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        img.save(filepath, "PNG")

    return filepath


def capture_region() -> str | None:
    """区域截图：弹出全屏遮罩，用户拖动选择区域，返回保存路径或 None"""
    from core.region_overlay import RegionOverlay

    result: list = []
    loop = QEventLoop()

    overlay = RegionOverlay()

    def on_captured(filepath):
        result.append(filepath)
        loop.quit()

    overlay.region_captured.connect(on_captured)
    overlay.show()

    loop.exec_()

    return result[0] if result else None


class ScreenshotEngine:
    """截图引擎 —— 提供统一的截图接口"""

    def capture_fullscreen(self) -> str:
        """全屏截图 → 返回保存路径"""
        return capture_fullscreen()

    def capture_region(self) -> str | None:
        """区域截图 → 返回保存路径或 None"""
        return capture_region()
