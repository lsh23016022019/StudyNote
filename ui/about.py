"""
StudyNote 关于对话框

展示应用名称、版本、作者、简介和版权信息。
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QPushButton, QWidget,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from config import APP_NAME, APP_VERSION, APP_AUTHOR, APP_CONTACT, APP_DESCRIPTION, APP_COPYRIGHT


class AboutDialog(QDialog):
    """关于对话框"""

    DIALOG_WIDTH = 380
    DIALOG_HEIGHT = 300

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    # ============================================================
    # UI
    # ============================================================
    def _init_ui(self):
        self.setWindowTitle(f"{APP_NAME} — 关于")
        self.setFixedSize(self.DIALOG_WIDTH, self.DIALOG_HEIGHT)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowContextHelpButtonHint
        )
        self.setAttribute(Qt.WA_DeleteOnClose, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 24)
        layout.setSpacing(8)

        # --- 应用名称 ---
        name_label = QLabel(APP_NAME)
        name_label.setObjectName("aboutAppName")
        name_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(18)
        font.setBold(True)
        name_label.setFont(font)
        layout.addWidget(name_label)

        # --- 版本 ---
        version_label = QLabel(f"版本 {APP_VERSION}")
        version_label.setObjectName("aboutVersion")
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)

        layout.addSpacing(4)

        # --- 作者 ---
        author_label = QLabel(f"作者：{APP_AUTHOR}")
        author_label.setObjectName("aboutAuthor")
        author_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(author_label)

        # --- 联系方式 ---
        contact_label = QLabel(APP_CONTACT)
        contact_label.setObjectName("aboutContact")
        contact_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(contact_label)

        layout.addSpacing(8)

        # --- 简介 ---
        desc_label = QLabel(APP_DESCRIPTION)
        desc_label.setObjectName("aboutDesc")
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        layout.addSpacing(8)

        # --- 版权 ---
        copyright_label = QLabel(APP_COPYRIGHT)
        copyright_label.setObjectName("aboutCopyright")
        copyright_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(copyright_label)

        layout.addStretch()

        # --- 关闭按钮 ---
        close_btn = QPushButton("关闭")
        close_btn.setObjectName("aboutCloseBtn")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn, alignment=Qt.AlignCenter)
