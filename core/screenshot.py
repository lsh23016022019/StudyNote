"""
StudyNote 截图引擎

全屏截图：使用 mss 截取主显示器，保存为 PNG。
区域截图：弹出全屏遮罩，用户拖动选择区域后保存。
"""

import os
import re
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


def rename_screenshot_with_title(filepath: str, title: str) -> str:
    """
    按「标题 + 时间」重命名截图，返回新路径；标题为空或重命名失败时返回原路径。

    时间戳优先从原文件名（YYYYMMDD_HHMMSS_序号.png）中提取，保留捕获时间；
    解析失败时使用当前时间。目标文件名已存在时追加序号，避免覆盖。
    """
    safe_title = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", title).strip()
    if not safe_title or not filepath or not os.path.exists(filepath):
        return filepath

    match = re.search(r"(\d{8}_\d{6})", os.path.basename(filepath))
    timestamp = (
        match.group(1)
        if match
        else datetime.now().strftime("%Y%m%d_%H%M%S")
    )

    directory = os.path.dirname(filepath)
    base = f"{safe_title}_{timestamp}"
    new_path = os.path.join(directory, f"{base}.png")

    seq = 2
    while os.path.exists(new_path):
        new_path = os.path.join(directory, f"{base}_{seq}.png")
        seq += 1

    try:
        os.rename(filepath, new_path)
        return new_path
    except OSError as e:
        print(f"[截图] 重命名失败: {e}")
        return filepath


class ScreenshotEngine:
    """截图引擎 —— 提供统一的截图接口"""

    def capture_fullscreen(self) -> str:
        """全屏截图 → 返回保存路径"""
        return capture_fullscreen()

    def capture_region(self) -> str | None:
        """区域截图 → 返回保存路径或 None"""
        return capture_region()
