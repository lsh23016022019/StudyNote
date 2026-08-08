"""
StudyNote 全局配置文件
"""

import json
import os
import sys

# ============================================================
# 应用信息
# ============================================================
APP_NAME = "StudyNote"
APP_VERSION = "0.1.0"
APP_AUTHOR = "霜初拾."
APP_CONTACT = "V：lsh03081221"
APP_COPYRIGHT = "© 2026-8 StudyNote"
APP_DESCRIPTION = "一款轻量级学习笔记桌面软件，支持全屏/区域截图、笔记管理、HTML 导出。"

# ============================================================
# 路径常量（基于项目根目录 / exe 所在目录）
# ============================================================
def _get_base_dir() -> str:
    """获取应用根目录（兼容 PyInstaller 打包）"""
    if getattr(sys, "frozen", False):
        # 打包成 exe 后，__file__ 指向临时目录，需要用 sys.executable
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = _get_base_dir()

# 用户配置文件
USER_CONFIG_PATH = os.path.join(BASE_DIR, "user_config.json")

# 数据库路径
DATABASE_PATH = os.path.join(BASE_DIR, "notes.db")

# 资源目录（打包后资源在 sys._MEIPASS，数据文件在 exe 旁）
if getattr(sys, "frozen", False):
    ASSETS_DIR = os.path.join(sys._MEIPASS, "assets")
else:
    ASSETS_DIR = os.path.join(BASE_DIR, "assets")

# ============================================================
# 默认值（可被 user_config.json 覆盖）
# ============================================================
DEFAULT_SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")
DEFAULT_THEME = "blue_grey"  # blue_grey | warm_orange | mint_green
DEFAULT_AUTO_START = False

# ============================================================
# 窗口默认尺寸与位置
# ============================================================
WINDOW_DEFAULT_WIDTH = 1200
WINDOW_DEFAULT_HEIGHT = 800
WINDOW_MIN_WIDTH = 800
WINDOW_MIN_HEIGHT = 600

WINDOW_DEFAULT_X = None
WINDOW_DEFAULT_Y = None

# ============================================================
# UI 常量
# ============================================================
SIDEBAR_DEFAULT_WIDTH = 260
SIDEBAR_MIN_WIDTH = 180

EDITOR_FONT_SIZE = 14
EDITOR_FONT_FAMILY = "Microsoft YaHei"

AUTO_SAVE_INTERVAL = 30000  # 30 秒

# ============================================================
# 用户配置读写
# ============================================================
def load_user_config() -> dict:
    """读取用户配置，不存在返回默认值"""
    if os.path.exists(USER_CONFIG_PATH):
        try:
            with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def save_user_config(config: dict):
    """保存用户配置到 JSON 文件"""
    with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def get_screenshot_dir() -> str:
    """获取截图保存目录（优先读取用户配置）"""
    cfg = load_user_config()
    path = cfg.get("screenshot_dir", DEFAULT_SCREENSHOT_DIR)
    os.makedirs(path, exist_ok=True)
    return path


def get_theme() -> str:
    """获取当前主题名"""
    cfg = load_user_config()
    return cfg.get("theme", DEFAULT_THEME)


# 运行时截图路径（模块加载时计算一次）
SCREENSHOT_DIR = get_screenshot_dir()


# ============================================================
# 函数
# ============================================================
def ensure_dirs():
    """确保所有必要的目录存在"""
    dirs_to_check = [
        SCREENSHOT_DIR,
        ASSETS_DIR,
    ]
    for d in dirs_to_check:
        os.makedirs(d, exist_ok=True)
