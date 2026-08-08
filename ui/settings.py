"""
StudyNote 设置窗口

截图路径、数据库备份、开机自启、主题色选择。
"""

import os
import shutil
import sys

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton,
    QCheckBox, QFileDialog, QMessageBox,
    QWidget, QFrame, QButtonGroup, QRadioButton,
    QApplication,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPixmap, QPainter, QBrush, QPen

from config import (
    load_user_config, save_user_config,
    get_screenshot_dir, get_theme,
    DEFAULT_SCREENSHOT_DIR, DEFAULT_THEME,
    DATABASE_PATH, ASSETS_DIR, BASE_DIR,
)


# 主题定义
THEMES = {
    "blue_grey": {"name": "蓝灰", "color": "#546e7a", "accent": "#90a4ae"},
    "warm_orange": {"name": "暖橙", "color": "#e67e22", "accent": "#f0c78e"},
    "mint_green": {"name": "薄荷绿", "color": "#27ae60", "accent": "#a3d9b1"},
}


class ColorSwatch(QWidget):
    """主题色块单选控件"""

    def __init__(self, color_hex: str, checked: bool = False):
        super().__init__()
        self._color = QColor(color_hex)
        self._checked = checked
        self.setFixedSize(32, 32)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(color_hex)

    def set_checked(self, checked: bool):
        self._checked = checked
        self.update()

    def is_checked(self) -> bool:
        return self._checked

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 填充颜色
        painter.setBrush(QBrush(self._color))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(2, 2, 28, 28, 6, 6)

        # 选中边框
        if self._checked:
            pen = QPen(self._color.darker(150), 3)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(1, 1, 30, 30, 8, 8)

        painter.end()

    def mouseReleaseEvent(self, event):
        # 通知父级 RadioButton 切换
        btn = self.parent()
        if isinstance(btn, ThemeRadio):
            btn.setChecked(True)


class ThemeRadio(QRadioButton):
    """主题选择 RadioButton（隐藏原生圆圈，使用 ColorSwatch）"""

    def __init__(self, theme_key: str, info: dict, checked: bool = False):
        super().__init__(info["name"])
        self._key = theme_key
        self.setCursor(Qt.PointingHandCursor)

        self._swatch = ColorSwatch(info["color"], checked)
        self._swatch.setParent(self)

    def key(self) -> str:
        return self._key

    def setChecked(self, checked: bool):
        super().setChecked(checked)
        self._swatch.set_checked(checked)


class SettingsDialog(QDialog):
    """设置窗口"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cfg = load_user_config()
        self._init_ui()
        self._load_values()

    # ============================================================
    # UI
    # ============================================================
    def _init_ui(self):
        self.setWindowTitle("StudyNote — 设置")
        self.setFixedSize(480, 400)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowContextHelpButtonHint
        )
        self.setAttribute(Qt.WA_DeleteOnClose, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # --- 截图保存路径 ---
        ss_label = QLabel("截图保存路径")
        ss_label.setObjectName("settingsSectionLabel")
        layout.addWidget(ss_label)

        ss_row = QHBoxLayout()
        ss_row.setSpacing(8)
        self._screenshot_edit = QLineEdit()
        self._screenshot_edit.setObjectName("settingsPathEdit")
        ss_row.addWidget(self._screenshot_edit)
        browse_btn = QPushButton("浏览")
        browse_btn.setObjectName("settingsBrowseBtn")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.clicked.connect(self._on_browse_screenshot)
        ss_row.addWidget(browse_btn)
        layout.addLayout(ss_row)

        # --- 数据库 ---
        db_label = QLabel("数据库路径")
        db_label.setObjectName("settingsSectionLabel")
        layout.addWidget(db_label)

        db_row = QHBoxLayout()
        db_row.setSpacing(8)
        self._db_edit = QLineEdit(DATABASE_PATH)
        self._db_edit.setReadOnly(True)
        self._db_edit.setObjectName("settingsPathEdit")
        db_row.addWidget(self._db_edit)
        backup_btn = QPushButton("备份")
        backup_btn.setObjectName("settingsBrowseBtn")
        backup_btn.setCursor(Qt.PointingHandCursor)
        backup_btn.clicked.connect(self._on_backup_db)
        db_row.addWidget(backup_btn)
        layout.addLayout(db_row)

        # --- 开机自启动 ---
        self._autostart_check = QCheckBox("开机自启动（Windows）")
        self._autostart_check.setObjectName("settingsCheck")
        self._autostart_check.setCursor(Qt.PointingHandCursor)
        layout.addWidget(self._autostart_check)

        # --- 主题色 ---
        theme_label = QLabel("主题色")
        theme_label.setObjectName("settingsSectionLabel")
        layout.addWidget(theme_label)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(12)
        self._theme_group = QButtonGroup(self)

        current_theme = self._cfg.get("theme", DEFAULT_THEME)
        self._theme_radios = {}
        for key, info in THEMES.items():
            radio = ThemeRadio(key, info, checked=(key == current_theme))
            self._theme_group.addButton(radio)
            theme_row.addWidget(radio)
            theme_row.addWidget(radio._swatch)
            theme_row.addSpacing(4)
            self._theme_radios[key] = radio

        theme_row.addStretch()
        layout.addLayout(theme_row)

        layout.addStretch()

        # --- 分隔线 ---
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("viewerSeparator")
        layout.addWidget(line)

        # --- 按钮 ---
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("settingsCancelBtn")
        cancel_btn.setProperty("cssClass", "secondary")
        cancel_btn.setStyleSheet("")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        save_btn = QPushButton("保存")
        save_btn.setObjectName("settingsSaveBtn")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(save_btn)

        layout.addLayout(btn_row)

    def _load_values(self):
        """从配置加载当前值"""
        self._screenshot_edit.setText(get_screenshot_dir())
        checked = self._cfg.get("auto_start", False)
        self._autostart_check.setChecked(checked)

    # ============================================================
    # 回调
    # ============================================================
    def _on_browse_screenshot(self):
        folder = QFileDialog.getExistingDirectory(
            self, "选择截图保存目录",
            self._screenshot_edit.text(),
        )
        if folder:
            self._screenshot_edit.setText(folder)

    def _on_backup_db(self):
        """备份数据库到指定位置"""
        dest, _ = QFileDialog.getSaveFileName(
            self, "备份数据库",
            f"notes_backup_{os.path.basename(DATABASE_PATH)}",
            "SQLite 数据库 (*.db);;所有文件 (*)",
        )
        if dest:
            try:
                shutil.copy2(DATABASE_PATH, dest)
                QMessageBox.information(self, "备份成功", f"数据库已备份到:\n{dest}")
            except Exception as e:
                QMessageBox.warning(self, "备份失败", str(e))

    def _on_save(self):
        """保存设置"""
        # 截图路径
        screenshot_dir = self._screenshot_edit.text().strip()
        if screenshot_dir:
            os.makedirs(screenshot_dir, exist_ok=True)
            self._cfg["screenshot_dir"] = screenshot_dir

        # 开机自启
        auto_start = self._autostart_check.isChecked()
        self._cfg["auto_start"] = auto_start
        self._set_autostart(auto_start)

        # 主题
        for key, radio in self._theme_radios.items():
            if radio.isChecked():
                old_theme = self._cfg.get("theme", DEFAULT_THEME)
                self._cfg["theme"] = key
                if key != old_theme:
                    self._apply_theme(key)
                break

        save_user_config(self._cfg)
        QMessageBox.information(
            self, "设置已保存",
            "设置已保存，部分设置重启后生效。"
        )
        self.accept()

    def _set_autostart(self, enable: bool):
        """Windows 注册表设置开机自启"""
        if sys.platform != "win32":
            return
        try:
            import winreg
            key_path = (
                r"Software\Microsoft\Windows\CurrentVersion\Run"
            )
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, key_path, 0,
                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
            )
            if enable:
                exe_path = sys.executable
                script = os.path.join(BASE_DIR, "main.py")
                winreg.SetValueEx(
                    key, "StudyNote", 0, winreg.REG_SZ,
                    f'"{exe_path}" "{script}"'
                )
            else:
                try:
                    winreg.DeleteValue(key, "StudyNote")
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception as e:
            print(f"[设置] 开机自启设置失败: {e}")

    def _apply_theme(self, theme_key: str):
        """实时切换主题（重新加载 QSS）"""
        from PyQt5.QtWidgets import QApplication
        app = QApplication.instance()
        if app is None:
            return

        qss_path = os.path.join(ASSETS_DIR, "style.qss")
        # 根据主题替换 QSS 中的颜色变量
        # 简单方案：重载完整 QSS
        if os.path.exists(qss_path):
            with open(qss_path, "r", encoding="utf-8") as f:
                qss = f.read()

            theme = THEMES.get(theme_key, THEMES["blue_grey"])
            # 替换主色调
            qss = qss.replace("#546e7a", theme["color"])
            qss = qss.replace("#90a4ae", theme["accent"])
            app.setStyleSheet(qss)
