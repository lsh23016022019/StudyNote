# 学习笔记记录软件 — Claude Code 制作指南

> 本文档为使用 Claude Code 逐步构建该软件的完整指南。按 Phase 0 → Phase 6 顺序执行，每个 Phase 包含可直接粘贴的提示词。

---

## 项目总览

| 项 | 值 |
|----|-----|
| 软件名称 | StudyNote（学习笔记记录器） |
| 技术栈 | Python 3.14 + PyQt5 + mss + SQLite |
| 截图方式 | 全屏截图 + 区域截图 |
| 界面风格 | 简洁现代（浅色、圆角、留白） |
| 打包 | PyInstaller 单文件 exe |
| 项目目录 | `D:\WorkBuddy\StudyNote\` |

### 项目文件结构（最终形态）

```
D:\WorkBuddy\StudyNote\
├── main.py                  # 程序入口
├── config.py                # 全局配置（路径、常量、作者信息）
├── core/
│   ├── __init__.py
│   ├── database.py          # SQLite 数据层（笔记 + 分类）
│   ├── screenshot.py        # 截图引擎（全屏 + 区域）
│   ├── region_overlay.py    # 区域截图选区遮罩层
│   └── export.py            # HTML 导出（单条 + 批量）
├── ui/
│   ├── __init__.py
│   ├── toolbar.py           # 悬浮置顶工具栏
│   ├── note_dialog.py       # 截图后备注输入弹窗（含分类选择）
│   ├── note_list.py         # 笔记列表窗口（左侧分类栏 + 右侧表格）
│   ├── viewer.py            # 截图大图查看器（含全屏查看）
│   ├── settings.py          # 设置窗口
│   └── about.py             # 关于对话框
├── assets/
│   └── style.qss            # 全局样式表
├── requirements.txt
└── build.bat                # PyInstaller 打包脚本
```

### 数据库结构

```sql
-- 笔记表
CREATE TABLE IF NOT EXISTS notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT DEFAULT '',
    content     TEXT DEFAULT '',
    screenshot  TEXT DEFAULT '',
    shot_type   TEXT DEFAULT 'none',
    category_id INTEGER DEFAULT NULL,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

-- 分类表
CREATE TABLE IF NOT EXISTS categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
```

---

## Phase 0 — 项目初始化

### 目标
创建项目骨架、虚拟环境、安装依赖。

### 提示词

```
我要用 Python + PyQt5 开发一个学习笔记记录桌面软件。请在 D:\WorkBuddy\StudyNote\ 下创建项目结构。

请执行以下操作：

1. 创建项目目录结构：
   D:\WorkBuddy\StudyNote\
   ├── ui/        (UI 模块)
   ├── core/      (核心逻辑模块)
   ├── assets/    (样式表等资源)
   每个目录创建 __init__.py

2. 创建 config.py，包含以下配置：
   - APP_NAME = "StudyNote"
   - 截图默认保存路径：D:\WorkBuddy\StudyNote\screenshots\
   - 数据库路径：D:\WorkBuddy\StudyNote\notes.db
   - 窗口默认尺寸和位置常量
   - 一个 ensure_dirs() 函数确保目录存在

3. 创建 requirements.txt，包含：
   PyQt5>=5.15
   mss>=9.0
   Pillow>=10.0

4. 创建 main.py 入口文件，暂时只写一个空的 QApplication 启动框架，留好注释占位。

5. 创建 assets/style.qss，写一套简洁现代的浅色主题 QSS：
   - 圆角 8px
   - 主色调蓝灰
   - 按钮有 hover 效果
   - 表格行高 36px，有斑马纹
   - 输入框有 focus 高亮

请直接创建所有文件。
```

### 验证标准
- 目录结构完整创建
- `python main.py` 能启动一个空白窗口不报错
- QSS 样式文件存在且有内容

---

## Phase 1 — 悬浮置顶工具栏 + 全屏截图

### 目标
实现核心交互：常驻置顶小窗口，点一下就全屏截图保存到文件夹。

### 前置知识（Claude Code 需要知道的关键点）

```
关键技术提醒：
1. 置顶窗口：setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
2. 无边框窗口拖动：重写 mousePressEvent / mouseMoveEvent，用 globalPos 计算
3. mss 截图：with mss() as sct: sct.shot(output=filepath) — 注意 mss 的 shot() 方法在多显示器时只截主屏
4. 截图前需要隐藏工具栏窗口（否则工具栏会出现在截图里），截图后再 show()
5. 用 QTimer.singleShot(200, ...) 延迟截图，确保窗口完全隐藏
6. 截图命名格式：20260804_203015_001.png（日期_时间_序号）
```

### 提示词

```
现在实现悬浮置顶工具栏和全屏截图功能。

### 1. core/screenshot.py — 截图引擎

实现 ScreenshotEngine 类：
- capture_fullscreen() -> str：全屏截图，返回保存的文件路径
  - 使用 mss 库截取所有显示器（monitors=1 表示主屏）
  - 用 mss 的 grab + Pillow 保存为 PNG
  - 文件名格式：YYYYMMDD_HHMMSS_{3位序号}.png
  - 序号通过扫描目录中同时间戳文件数确定
  - 保存到 config.py 中配置的 screenshots 目录
- capture_region() -> str | None：区域截图（本 Phase 先写占位，Phase 1.5 实现）

### 2. ui/toolbar.py — 悬浮置顶工具栏

实现 FloatingToolbar(QMainWindow)：
- 无边框 + 置顶：Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
- 尺寸约 420x52，初始位置屏幕右上角（距顶部 20px，距右侧 20px）
- 5 个按钮（用 QToolButton 或 QPushButton）：
  [📷 全屏] [✂ 区域] [📝 记笔记] [📋 列表] [⚙ 设置]
- 按钮图标用文字 + emoji 即可，不用外部图标文件
- 实现无边框窗口拖动（mousePress + mouseMove）
- 右上角加一个最小化按钮（隐藏为小圆点悬浮）
- 全屏截图流程：
  1. self.hide()
  2. QTimer.singleShot(200, 实际截图)
  3. 截图保存后 self.show()
  4. 弹出备注输入对话框（Phase 2 实现，这里先 print 路径）

### 3. 修改 main.py

实例化 FloatingToolbar 并显示，加载 style.qss。

注意：
- 截图前必须隐藏工具栏，延迟 200ms 确保完全隐藏
- mss 的 monitors[0] 是所有显示器合集，monitors[1] 是主显示器
- 全屏截图用 monitors[1] 截主屏即可
```

### 验证标准
- 启动后右上角出现置顶小工具栏
- 点击「全屏」→ 工具栏消失 → 截图保存 → 工具栏回来
- 截图文件出现在 screenshots 目录，内容正确
- 工具栏可以鼠标拖动

---

## Phase 1.5 — 区域截图

### 目标
点击「区域」按钮后，屏幕变暗，鼠标拖框选区，松开保存截图。

### 前置知识

```
关键技术提醒：
1. 区域截图用一个全屏半透明 QWidget 遮罩覆盖整个屏幕
2. 遮罩背景：先截一张全屏图作为背景，上面盖半透明黑色遮罩
3. 鼠标拖动时用 QRubberBand 或自绘矩形框显示选区
4. 选区内显示原图亮度，选区外保持半暗
5. 松开鼠标 → 裁剪选区图片 → 保存
6. 按 ESC 取消
7. 多显示器：遮罩需要覆盖所有屏幕（虚拟桌面区域）
```

### 提示词

```
实现区域截图功能。

### core/region_overlay.py — 区域截图遮罩

实现 RegionOverlay(QWidget)：
- 全屏无边框置顶窗口，覆盖所有显示器
  - 使用 QScreen.availableVirtualGeometry() 获取虚拟桌面区域
- __init__ 中先用 mss 截一张完整全屏图存为 QPixmap
- paintEvent：
  - 先画全屏截图作为背景
  - 再画半透明黑色遮罩（透明度约 0.5）覆盖全屏
  - 鼠标拖动选中的矩形区域内不画遮罩（即显示原始亮度）
  - 选区边框画蓝色虚线
- mousePressEvent：记录起点
- mouseMouseMoveEvent：更新终点，update()
- mouseReleaseEvent：
  - 裁剪选区 QPixmap → 保存为 PNG
  - emit signal region_captured(str filepath)
  - self.close()
- keyPressEvent：ESC 键取消，emit region_captured(None)

### 修改 ui/toolbar.py

「区域」按钮点击流程：
1. self.hide()
2. QTimer.singleShot(200) 后创建 RegionOverlay
3. 连接 region_captured 信号
4. 截图成功 → self.show() → 弹出备注对话框（Phase 2）
5. 取消 → self.show()

### 修改 core/screenshot.py

实现 capture_region() 的完整逻辑：
- 创建 RegionOverlay 实例
- 等待信号返回（用 QEventLoop 阻塞）
- 返回文件路径或 None
```

### 验证标准
- 点击「区域」→ 屏幕变暗 → 拖框选区 → 松开 → 保存选区截图
- ESC 可取消
- 截图内容是选区部分，清晰无变形

---

## Phase 2 — 数据库 + 备注输入弹窗

### 目标
截图后弹出备注输入框，保存到 SQLite。纯文字笔记也能存。

### 提示词

```
实现数据库层和截图后备注输入弹窗。

### 1. database.py — SQLite 数据层

实现 NoteDatabase 类：
- __init__(self, db_path)：连接数据库，建表
- insert_note(self, title, content, screenshot, shot_type) -> int：插入笔记，返回 id
- update_note(self, note_id, title, content) -> bool
- delete_note(self, note_id) -> bool：同时删除截图文件
- get_note(self, note_id) -> dict：查单条
- get_all_notes(self, keyword='', date_from='', date_to='') -> list[dict]：查询列表
  - keyword 模糊匹配 title 和 content
  - date_from / date_to 过滤 created_at
  - 按 created_at DESC 排序
- get_note_count(self) -> int
- close(self)

注意：
- 使用 sqlite3 标准库
- 每次操作后 commit
- created_at / updated_at 用 datetime.now().isoformat()
- 异常捕获，失败返回 False / None / []

### 2. ui/note_dialog.py — 备注输入弹窗

实现 NoteDialog(QDialog)：
- 固定宽度 420px，自适应高度
- 如果有关联截图：顶部显示截图缩略图（等比缩放，最大高度 200px）
- 标题输入框（QLineEdit，可选，placeholder "标题（可选）"）
- 内容输入框（QPlainTextEdit，placeholder "输入笔记内容..."）
- 底部按钮：[保存] [跳过截图保存] [取消]
  - 保存：存标题+内容+截图路径
  - 跳过截图保存：如果是截图触发的，丢弃截图文件，只存文字
  - 取消：丢弃截图文件，不存任何东西
- emit signal: note_saved(int note_id)
- 窗口样式圆角，继承全局 QSS

### 3. 修改 ui/toolbar.py

全屏截图 / 区域截图成功后：
1. 弹出 NoteDialog，传入截图路径
2. 连接 note_saved 信号
3. 「记笔记」按钮也弹出 NoteDialog（无截图路径，shot_type='none'）

### 4. 修改 main.py

初始化时创建 NoteDatabase 实例，全局共享（可放在 QApplication 的属性上，或用单例模式）。
```

### 验证标准
- 截图后弹出备注框，能看到截图缩略图
- 输入内容点保存 → 数据库有记录，截图文件保留
- 点跳过 → 数据库有记录，截图文件删除
- 点取消 → 无记录，截图文件删除
- 「记笔记」按钮可创建纯文字笔记

---

## Phase 3 — 笔记列表窗口 + 大图查看

### 目标
完整的笔记列表，点击查看截图大图。

### 前置知识

```
关键技术提醒：
1. 表格用 QTableWidget，自定义缩略图列：QTableWidgetItem 不能直接放图片
   → 用 setCellWidget(row, col, QLabel) 放缩略图 QLabel
2. 缩略图生成：QPixmap(path).scaled(80, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
3. 点击查看：监听 cellDoubleClicked 信号，弹出查看器
4. 时间格式化显示：isoformat → "08-04 20:30" 友好格式
5. 搜索用 QTimer 延迟 300ms 防抖，避免每次按键都查库
```

### 提示词

```
实现笔记列表窗口和截图大图查看器。

### 1. ui/note_list.py — 笔记列表窗口

实现 NoteListWindow(QMainWindow)：
- 尺寸 900x600，居中显示
- 顶部工具栏：
  - 搜索框（QLineEdit，placeholder "搜索标题或内容..."）
  - 日期范围：两个 QDateEdit（从 / 到）
  - [筛选] 按钮 + [重置] 按钮
  - 右侧显示笔记总数标签
- 中间 QTableWidget，列：
  | 序号 | 时间 | 类型 | 缩略图 | 标题 | 备注(前30字) | 操作 |
  - 时间列：友好格式 "08-04 20:30"
  - 类型列：📷全屏 / ✂区域 / 📝纯文字
  - 缩略图列：80x60 缩略图（无截图的显示"—"）
  - 操作列：[查看] [编辑] [删除] 三个小按钮（用 setCellWidget）
- 表格行为：
  - 双击行 → 打开查看器
  - 点击操作列按钮 → 对应操作
  - 斑马纹奇偶行不同背景色
  - 行高 56px（缩略图需要空间）
- 搜索：QLineEdit textChanged 信号 → QTimer 300ms 防抖 → 刷新列表
- 底部状态栏：显示当前筛选条件 + 总条数

refresh_notes(keyword, date_from, date_to) 方法：
- 调用 database.get_all_notes()
- 清空表格重新填充
- 无数据时显示空状态提示

### 2. ui/viewer.py — 截图大图查看器

实现 NoteViewer(QDialog)：
- 接收 note dict（包含所有字段）
- 布局：
  - 顶部：标题（大字）+ 时间 + 类型标签
  - 中间：截图大图（QLabel，可滚动 QScrollArea）
    - 无截图时显示"此笔记无截图"占位
  - 下方：笔记内容（QTextEdit 只读，有内容才显示）
  - 底部：[编辑] [删除] [导出] [关闭] 按钮
- 截图显示：
  - 图片缩放到窗口宽度，保持比例
  - 可用 QScrollArea 滚动查看大图
  - 双击图片可全屏查看（可选）
- 编辑按钮 → 打开 NoteDialog 预填内容 → 保存后刷新查看器
- 删除按钮 → 确认对话框 → 删除 → 关闭查看器 → 刷新列表

### 3. 修改 ui/toolbar.py

「列表」按钮 → 显示 NoteListWindow（如果已存在则 activate，不存在则创建）
```

### 验证标准
- 列表正确显示所有笔记，缩略图清晰
- 搜索输入后 300ms 自动刷新
- 双击记录 → 弹出大图查看器，截图完整可见
- 查看器中编辑/删除功能正常
- 删除有确认提示

---

## Phase 4 — 编辑 / 删除 / 导出 / 设置

### 目标
完善管理功能，加上设置页。

### 提示词

```
实现笔记的编辑、删除、导出功能和设置窗口。

### 1. 编辑功能（完善 NoteDialog）

NoteDialog 支持"编辑模式"：
- __init__ 增加 note_id 参数（可选）
- 传入 note_id 时为编辑模式：预填标题和内容，不显示截图缩略图区域
- 保存时调用 database.update_note() 而非 insert_note()
- 标题改为"编辑笔记"

### 2. 删除功能

在 NoteListWindow 和 NoteViewer 中都接入：
- 弹出 QMessageBox.question 确认："确定删除这条笔记吗？截图文件也会被删除。"
- 确认后调用 database.delete_note()
- 刷新列表

### 3. 导出功能

实现导出单条笔记：
- 点击 NoteViewer 的"导出"按钮
- 弹出 QFileDialog 选择保存路径
- 导出为单个 HTML 文件：
  - 内嵌截图（base64）
  - 标题、时间、内容
  - 简洁排版，可打印为 PDF
- 文件名：StudyNote_{标题}_{日期}.html

实现批量导出（在 NoteListWindow 底部加"导出全部"按钮）：
- 导出为一个文件夹，内含 index.html + screenshots/ 子目录
- index.html 是所有笔记的列表页，点击可查看详情

### 4. ui/settings.py — 设置窗口

实现 SettingsDialog(QDialog)：
- 截图保存路径：QLineEdit + [浏览] 按钮（QFileDialog）
- 数据库路径：只读显示 + [备份] 按钮（复制到指定位置）
- 开机自启动：QCheckBox（通过写注册表实现 Windows 自启）
- 主题色选择：蓝灰（默认）/ 暖橙 / 薄荷绿，三个色块单选
- [保存] [取消] 按钮
- 保存时：
  - 更新 config.py 中的路径（写入一个 user_config.json）
  - 重新加载 QSS 主题
  - 弹提示"设置已保存，部分设置重启后生效"

### 5. config.py 增加 user_config.json 读写

- load_user_config() -> dict：读取用户配置，不存在返回默认值
- save_user_config(config_dict)：保存配置
- 截图路径、主题色等从 user_config 读取，覆盖默认值

### 6. 修改 ui/toolbar.py

「设置」按钮 → 弹出 SettingsDialog
```

### 验证标准
- 编辑笔记后列表刷新，内容更新
- 删除笔记后截图文件同步删除
- 导出 HTML 可在浏览器正常打开，图片内嵌显示
- 设置中修改路径后新截图存到新位置
- 主题色切换后界面刷新

---

## Phase 5 — UI 打磨 + PyInstaller 打包

### 目标
视觉细节打磨，打包成 exe。

### 前置知识

```
关键技术提醒：
1. QSS 无法设置窗口圆角，需要 setAttribute(Qt.WA_TranslucentBackground) + paintEvent 自绘圆角背景
2. 工具栏按钮间距用 QHBoxLayout setSpacing(4)
3. PyInstaller 打包 PyQt5 需要排除不需要的 Qt 模块减小体积
4. mss 库在打包后可能需要 hidden-imports
```

### 提示词

```
进行 UI 视觉打磨和打包。

### 1. 工具栏视觉优化

- 工具栏背景：白色 + 轻微阴影效果（QGraphicsDropShadowEffect）
- 窗口圆角：12px（需要 WA_TranslucentBackground + paintEvent 自绘圆角矩形）
- 按钮样式：
  - 默认：透明背景，灰色文字
  - hover：浅灰圆角背景
  - pressed：深灰圆角背景
  - 按钮间距 4px，内边距 8px
- 工具栏左侧加一个小圆点 logo（蓝色圆点 8px）
- 最小化按钮：点击后工具栏变为一个 40x40 的蓝色圆点，悬浮在原位置
  - 再点击圆点恢复完整工具栏
  - 圆点状态也要置顶

### 2. 全局 QSS 精修

更新 assets/style.qss：
- 所有按钮统一圆角 8px
- 输入框 focus 时蓝色边框
- 表格表头加粗，浅灰背景
- 对话框背景白色，圆角 12px
- 滚动条细线条样式（宽 6px，圆角）
- QScrollBar 样式：
  ```css
  QScrollBar:vertical { border: none; background: transparent; width: 6px; }
  QScrollBar::handle:vertical { background: #ccc; border-radius: 3px; min-height: 30px; }
  QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
  ```

### 3. 系统托盘（可选）

- QSystemTrayIcon：最小化时缩到系统托盘
- 右键菜单：显示工具栏 / 打开笔记列表 / 设置 / 退出
- 双击托盘图标恢复工具栏

### 4. PyInstaller 打包

创建 build.bat：
```bat
@echo off
cd /d D:\WorkBuddy\StudyNote
pyinstaller --noconfirm --onefile --windowed ^
  --name "StudyNote" ^
  --add-data "assets/style.qss;assets" ^
  --hidden-import mss ^
  --hidden-import PyQt5.sip ^
  --hidden-import PyQt5.QtGui ^
  --hidden-import PIL ^
  --hidden-import PIL.Image ^
  --hidden-import sqlite3 ^
  --exclude-module tkinter ^
  --exclude-module matplotlib ^
  --exclude-module numpy ^
  --exclude-module pandas ^
  --clean ^
  main.py
pause
```

注意：
- `--hidden-import PyQt5.QtGui` 确保 QPainter/全屏查看器等 GUI 类打包完整
- `--hidden-import sqlite3` 确保数据库模块正确打包
- `--add-data` 将 style.qss 嵌入 exe，运行时自动释放到临时目录

### 5. 最终测试清单

请逐项验证：
- [ ] 工具栏启动后置顶显示，可拖动
- [ ] 全屏截图：工具栏隐藏 → 截图 → 弹备注框 → 保存
- [ ] 区域截图：遮罩 → 拖框 → 保存 → 弹备注框
- [ ] 记笔记：弹出无截图的备注框
- [ ] 笔记列表：搜索/筛选/排序正常
- [ ] 查看大图：双击打开，图片完整
- [ ] 编辑：修改后列表刷新
- [ ] 删除：确认后删除记录和文件
- [ ] 导出：HTML 文件正常
- [ ] 设置：修改路径生效
- [ ] 最小化到托盘/圆点
- [ ] 打包 exe 可独立运行
```

### 验证标准
- 工具栏有圆角和阴影，视觉干净
- 按钮交互流畅，hover 效果明显
- exe 打包成功，双击可运行
- 所有功能在 exe 中正常工作

---

## Phase 6 — 作者信息 + 分类系统 + 全屏查看 + 打包发布

### 目标
补全软件信息展示、笔记分类管理、全屏图片查看，以及最终打包。

### 前置知识

```
关键技术提醒：
1. QPainterPath.addRoundedRect() 在 PyQt5 5.15 需要 QRectF 而非 QRect
2. QComboBox 用 addItem(text, userData) 绑定分类 id
3. 全屏查看器：FramelessWindowHint + 黑色背景 + 居中缩放 QPixmap
4. 分类侧边栏用 QSplitter 或固定宽度 QWidget + QListWidget
5. PyInstaller 需添加 sqlite3、PyQt5.QtGui 等 hidden-import
6. config.py 中 APP_CONTACT 等字符串含中文，文件需保持 UTF-8 编码
```

### 提示词

```
实现作者/版本信息展示、笔记分类管理、全屏查看，并完成打包。

### 1. 关于对话框 — ui/about.py

新增 AboutDialog(QDialog)：
- 显示应用名称、版本号、作者、联系方式、简介、版权信息
- 固定大小 380x300，样式使用 QSS objectName 控制
- 布局：名称(大字加粗) → 版本(蓝色) → 作者(棕红色) → V号 → 简介 → 版权(粗体) → 关闭按钮
- 从 config.py 读取 APP_NAME, APP_VERSION, APP_AUTHOR, APP_CONTACT, APP_DESCRIPTION, APP_COPYRIGHT

### 2. 修改 config.py

新增常量：
- APP_AUTHOR = "作者名"
- APP_CONTACT = "V：微信号"
- APP_COPYRIGHT = "© 2026 StudyNote"
- APP_DESCRIPTION = "软件简介描述"

### 3. 系统托盘菜单增加"关于"

修改 main.py 的 create_tray_icon()：
- 在菜单中添加"关于"项
- 点击 → 弹出 AboutDialog

### 4. 工具栏增加"关于"按钮

修改 ui/toolbar.py：
- 在按钮列表中添加 ("ℹ 关于", self._on_about)，放在"设置"和"退出"之间
- TOOLBAR_WIDTH 调整为 600px 确保所有按钮可见
- paintEvent 中使用 QRectF 替代 QRect（修复 PyQt5 5.15 兼容性）

### 5. 分类系统

#### 5.1 数据库 — core/database.py

- ALTER TABLE notes ADD COLUMN category_id（兼容已有数据库）
- 新建 categories 表
- 新增方法：
  - get_all_categories() -> list[dict]
  - add_category(name) -> int | None
  - rename_category(cat_id, name) -> bool
  - delete_category(cat_id) -> bool（分类下笔记 category_id 置 NULL）
  - update_note_category(note_id, category_id) -> bool
- insert_note 和 get_all_notes 支持 category_id 参数

#### 5.2 笔记列表 — ui/note_list.py

整体布局改为左侧分类栏 + 右侧表格：
- 左侧：QListWidget 显示分类列表 + 新建/重命名/删除按钮
- "全部"作为默认项（category_id = None）
- 点击分类 → 右侧表格筛选
- 右键分类 → 重命名/删除菜单
- 每行操作列：已分类显示 📂 分类名（蓝色可点击），未分类显示"移动 ▾"（绿色）
- 点击分类名/移动按钮 → 弹出分类菜单 + "＋ 新增分类"选项
- 右键笔记行 → "移动到分类"子菜单

#### 5.3 笔记弹窗 — ui/note_dialog.py

- 标题和内容之间新增分类选择行：[分类下拉框] [＋ 新增]
- 下拉框列出所有分类 + "（无分类）"
- "＋ 新增" → 输入框 → 创建分类 → 自动选中
- 保存时写入 category_id
- 编辑模式预选当前分类

#### 5.4 查看器 — ui/viewer.py

- 头部元信息行显示分类标签：`时间 | 类型 | 📂 分类名`
- _on_edit 传递 category_id

### 6. 全屏查看 — ui/viewer.py

新增 FullscreenViewer(QWidget)：
- 无边框 + 黑色背景，覆盖所有显示器
- 图片居中、等比缩放至屏幕可用区域
- 鼠标光标 3 秒后自动隐藏
- 底部提示 "按 ESC 或点击鼠标关闭"（3 秒后消失）
- 点击或 ESC 关闭

NoteViewer 底部按钮新增"🔍 全屏"（仅当有截图时显示），点击打开全屏查看。

### 7. QSS 样式补充 — assets/style.qss

新增以下样式区域：
- 关于对话框：#aboutAppName, #aboutVersion, #aboutAuthor, #aboutContact, #aboutDesc, #aboutCopyright, #aboutCloseBtn
- 分类侧边栏：#categorySidebar, #categoryHeader, #categoryList, #catAddBtn/RenameBtn/DelBtn
- 分类按钮：#actionMoveBtn(绿色), #actionCatBtn(蓝色)
- 全屏查看按钮：#viewerFullscreenBtn
- 笔记弹窗分类：#noteCatLabel, #noteCatCombo, #noteCatNewBtn

### 8. 打包

更新 build.bat，确保所有 hidden-import 完整：
- PyQt5.QtGui, sqlite3, PIL, PIL.Image, mss
- 运行 pyinstaller 生成 dist/StudyNote.exe
```

### 验证标准
- [ ] 关于对话框完整显示所有信息
- [ ] 分类侧边栏创建/重命名/删除正常
- [ ] 新建笔记可选择分类或新增分类
- [ ] 列表按分类筛选正确
- [ ] 已分类笔记显示分类名，未分类显示移动按钮
- [ ] 移动按钮弹出菜单含"新增分类"
- [ ] 全屏查看图片正常工作，ESC/点击退出
- [ ] exe 打包成功，独立运行所有功能正常

---

## 附录 A — 常见问题排查提示词

如果开发中遇到问题，可以用以下提示词让 Claude Code 排查：

### PyQt5 类型错误：addRoundedRect
```
运行报错：addRoundedRect argument 1 has unexpected type 'QRect'
请将 QPainterPath.addRoundedRect 中的 QRect 改为 QRectF。
同时检查 from PyQt5.QtCore import QRectF 是否已导入。
```

### 截图包含工具栏
```
截图时工具栏出现在了截图里。请检查：
1. 截图前是否调用了 self.hide()
2. 是否用了 QTimer.singleShot 延迟至少 200ms
3. mss 截图是否在延迟回调中执行
```

### 区域截图遮罩不覆盖全屏
```
区域截图遮罩只覆盖了主显示器。请改用：
screen = QApplication.primaryScreen()
geometry = screen.virtualGeometry()
设置遮罩的 geometry 为虚拟桌面区域。
```

### PyInstaller 打包后 mss 报错
```
打包后运行报 mss 相关错误。请在 .spec 文件中添加：
hiddenimports=['mss', 'mss.windows']
并在 datas 中包含 assets 目录。
```

### QSS 样式不生效
```
QSS 样式没有应用到窗口上。请检查：
1. QApplication 实例上是否调用了 setStyleSheet()
2. 样式文件路径在打包后是否正确（用 resource_path 函数处理）
3. 无边框窗口的圆角需要 WA_TranslucentBackground + paintEvent
```

### 表格缩略图模糊
```
表格中缩略图显示模糊。请确保缩放时使用：
Qt.SmoothTransformation 参数
并在 setPixmap 时使用实际设备像素比 setDevicePixelRatio。
```

### 中文引号导致语法错误
```
f-string 中使用了中文引号 "" 导致语法错误。
请将中文引号替换为『』或其他不会与 Python 字符串引号冲突的字符。
```

### 分类列不存在
```
数据库中 category_id 列不存在。请用 ALTER TABLE notes ADD COLUMN category_id 添加列，
并用 try/except 处理列已存在的情况。
```

---

## 附录 A — 常见问题排查提示词

如果开发中遇到问题，可以用以下提示词让 Claude Code 排查：

### 截图包含工具栏
```
截图时工具栏出现在了截图里。请检查：
1. 截图前是否调用了 self.hide()
2. 是否用了 QTimer.singleShot 延迟至少 200ms
3. mss 截图是否在延迟回调中执行
```

### 区域截图遮罩不覆盖全屏
```
区域截图遮罩只覆盖了主显示器。请改用：
screen = QApplication.primaryScreen()
geometry = screen.virtualGeometry()
设置遮罩的 geometry 为虚拟桌面区域。
```

### PyInstaller 打包后 mss 报错
```
打包后运行报 mss 相关错误。请在 .spec 文件中添加：
hiddenimports=['mss', 'mss.windows']
并在 datas 中包含 assets 目录。
```

### QSS 样式不生效
```
QSS 样式没有应用到窗口上。请检查：
1. QApplication 实例上是否调用了 setStyleSheet()
2. 样式文件路径在打包后是否正确（用 resource_path 函数处理）
3. 无边框窗口的圆角需要 WA_TranslucentBackground + paintEvent
```

### 表格缩略图模糊
```
表格中缩略图显示模糊。请确保缩放时使用：
Qt.SmoothTransformation 参数
并在 setPixmap 时使用实际设备像素比 setDevicePixelRatio。
```

---

## 附录 B — 开发顺序速查

| 顺序 | Phase | 核心产出 | 预计交互轮次 |
|------|-------|---------|-------------|
| 1 | Phase 0 | 项目骨架 + 依赖 | 1 轮 |
| 2 | Phase 1 | 工具栏 + 全屏截图 | 1-2 轮 |
| 3 | Phase 1.5 | 区域截图 | 1-2 轮 |
| 4 | Phase 2 | 数据库 + 备注弹窗 | 1-2 轮 |
| 5 | Phase 3 | 列表 + 大图查看 | 2 轮 |
| 6 | Phase 4 | 编辑/删除/导出/设置 | 2 轮 |
| 7 | Phase 5 | UI 打磨 + 打包 | 2-3 轮 |
| 8 | Phase 6 | 作者信息 + 分类系统 + 全屏查看 | 2-3 轮 |

**总计约 12-17 轮 Claude Code 交互。**

---

## 使用建议

1. **逐 Phase 粘贴**：每次只粘贴一个 Phase 的提示词，等 Claude Code 完成并验证后再进入下一个
2. **及时反馈问题**：如果某个功能不正常，直接描述现象让 Claude Code 修复，不用自己猜
3. **验证优先**：每个 Phase 完成后先运行验证，确认功能正常再继续
4. **保留版本**：每个 Phase 完成后可以用 git commit 存一个版本，方便回退
5. **提示词可调整**：提示词中的路径、尺寸、颜色等参数可按需修改后再粘贴
