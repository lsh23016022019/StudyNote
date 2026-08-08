"""
StudyNote - 学习笔记记录桌面软件
入口文件
"""

import sys
import os

from PyQt5.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QAction
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon

from ui.toolbar import FloatingToolbar
from core.database import NoteDatabase

from config import APP_NAME, ASSETS_DIR, DATABASE_PATH, ensure_dirs


def load_stylesheet(app: QApplication) -> None:
    """加载全局 QSS 样式表"""
    qss_path = os.path.join(ASSETS_DIR, "style.qss")
    if os.path.exists(qss_path):
        with open(qss_path, "r", encoding="utf-8") as f:
            qss = f.read()
        app.setStyleSheet(qss)
    else:
        print(f"[警告] 样式文件不存在: {qss_path}")


def create_tray_icon(app: QApplication, toolbar: FloatingToolbar):
    """创建系统托盘图标"""
    tray = QSystemTrayIcon(app)
    tray.setToolTip(APP_NAME)

    # 使用内置图标（找不到 .ico 时用空白 pixmap）
    icon_path = os.path.join(ASSETS_DIR, "icon.png")
    if os.path.exists(icon_path):
        tray.setIcon(QIcon(icon_path))
    else:
        # fallback: 生成一个简单图标
        from PyQt5.QtGui import QPixmap, QPainter, QColor, QBrush
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(QColor(84, 110, 122)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(2, 2, 28, 28)
        painter.setBrush(QBrush(QColor(255, 255, 255, 200)))
        painter.drawEllipse(10, 10, 12, 12)
        painter.end()
        tray.setIcon(QIcon(pixmap))

    tray.setVisible(True)

    # 右键菜单
    menu = QMenu()

    show_action = QAction("显示工具栏")
    show_action.triggered.connect(lambda: (
        toolbar.show(),
        toolbar.raise_(),
        toolbar.activateWindow(),
    ))
    menu.addAction(show_action)

    list_action = QAction("笔记列表")
    list_action.triggered.connect(toolbar._on_note_list)
    menu.addAction(list_action)

    settings_action = QAction("设置")
    settings_action.triggered.connect(toolbar._on_settings)
    menu.addAction(settings_action)

    about_action = QAction("关于")
    about_action.triggered.connect(toolbar._on_about)
    menu.addAction(about_action)

    quit_action = QAction("退出")
    quit_action.triggered.connect(app.quit)
    menu.addAction(quit_action)

    tray.setContextMenu(menu)

    # 双击托盘 → 恢复工具栏
    tray.activated.connect(
        lambda reason: (
            toolbar.show(),
            toolbar.raise_(),
            toolbar.activateWindow(),
        )
        if reason == QSystemTrayIcon.DoubleClick
        else None
    )

    return tray


def main():
    # 高 DPI 支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)

    # 确保必要目录存在
    ensure_dirs()

    # 加载样式
    load_stylesheet(app)

    # 初始化数据库
    db = NoteDatabase(DATABASE_PATH)
    app.setProperty("database", db)

    # 创建并显示悬浮工具栏
    toolbar = FloatingToolbar()

    # 系统托盘
    tray = create_tray_icon(app, toolbar)

    toolbar.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
