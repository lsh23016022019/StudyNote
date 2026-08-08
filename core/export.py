"""
StudyNote 笔记导出

支持单条导出为 HTML（截图 base64 内嵌），
以及批量导出为文件夹（index.html + screenshots/）。
"""

import os
import base64
import shutil
from datetime import datetime

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family:"Microsoft YaHei","Segoe UI",sans-serif;
       color:#2c3e50; background:#f5f6fa; padding:40px 20px; }}
.container {{ max-width:800px; margin:0 auto; background:#fff;
             border-radius:12px; padding:32px; box-shadow:0 2px 12px rgba(0,0,0,.08); }}
h1 {{ font-size:24px; margin-bottom:8px; color:#2c3e50; }}
.meta {{ color:#90a4ae; font-size:14px; margin-bottom:24px;
         padding-bottom:16px; border-bottom:1px solid #eceff1; }}
.screenshot {{ text-align:center; margin:20px 0; }}
.screenshot img {{ max-width:100%; border-radius:8px; border:1px solid #eceff1; }}
.content {{ font-size:15px; line-height:1.8; white-space:pre-wrap;
           color:#34495e; margin-top:20px; }}
.type-tag {{ display:inline-block; padding:2px 10px; border-radius:12px;
            font-size:12px; background:#e8ecf1; color:#546e7a; }}
@media print {{ body {{ background:#fff; padding:0; }}
               .container {{ box-shadow:none; border-radius:0; }} }}
</style>
</head>
<body>
<div class="container">
<h1>{title}</h1>
<div class="meta">
  <span class="type-tag">{shot_type_label}</span>
  &nbsp; {created_at}
</div>
{screenshot_html}
<div class="content">{content}</div>
</div>
</body>
</html>"""

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StudyNote 笔记导出</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family:"Microsoft YaHei","Segoe UI",sans-serif;
       color:#2c3e50; background:#f5f6fa; padding:40px 20px; }}
.container {{ max-width:900px; margin:0 auto; }}
h1 {{ font-size:22px; margin-bottom:24px; color:#2c3e50; text-align:center; }}
.note-card {{ background:#fff; border-radius:10px; padding:20px 24px;
              margin-bottom:16px; box-shadow:0 1px 6px rgba(0,0,0,.06);
              display:flex; gap:16px; align-items:flex-start; }}
.note-card:hover {{ box-shadow:0 2px 12px rgba(0,0,0,.1); }}
.thumb {{ width:120px; height:80px; border-radius:6px; background:#f5f6fa;
          border:1px solid #eceff1; object-fit:cover; flex-shrink:0; }}
.no-thumb {{ width:120px; height:80px; border-radius:6px; background:#f5f6fa;
            border:1px dashed #dcdde1; flex-shrink:0; display:flex;
            align-items:center; justify-content:center; color:#b0bec5; font-size:13px; }}
.info {{ flex:1; min-width:0; }}
.info h2 {{ font-size:16px; margin-bottom:6px; }}
.info h2 a {{ color:#2c3e50; text-decoration:none; }}
.info h2 a:hover {{ color:#546e7a; }}
.meta {{ color:#90a4ae; font-size:13px; margin-bottom:4px; }}
.preview {{ color:#78909c; font-size:14px; white-space:nowrap;
            overflow:hidden; text-overflow:ellipsis; }}
.type-tag {{ display:inline-block; padding:1px 8px; border-radius:10px;
            font-size:12px; background:#e8ecf1; color:#546e7a; }}
.footer {{ text-align:center; color:#b0bec5; font-size:13px; margin-top:32px; }}
@media print {{ body {{ background:#fff; padding:0; }}
               .note-card {{ box-shadow:none; border:1px solid #eceff1;
                             break-inside:avoid; }} }}
</style>
</head>
<body>
<div class="container">
<h1>📚 StudyNote 笔记导出</h1>
{note_cards}
<div class="footer">导出时间: {export_time} &nbsp;|&nbsp; 共 {total} 条笔记</div>
</div>
</body>
</html>"""

SHOT_TYPE_MAP = {
    "fullscreen": "📷 全屏",
    "region": "✂ 区域",
    "none": "📝 纯文字",
}


def _format_time(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return iso_str[:16]


def _img_to_base64(path: str) -> str:
    """将图片文件转为 base64 data URI"""
    if not path or not os.path.exists(path):
        return ""
    ext = os.path.splitext(path)[1].lower()
    mime = "image/png" if ext == ".png" else "image/jpeg"
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{data}"


def export_note_html(note: dict, dest_path: str):
    """导出单条笔记为 HTML 文件（截图 base64 内嵌）"""
    title = note.get("title") or "无标题"
    content = note.get("content") or ""
    created = _format_time(note.get("created_at", ""))
    shot_type = note.get("shot_type", "none")
    shot_label = SHOT_TYPE_MAP.get(shot_type, "📝 纯文字")

    screenshot_html = ""
    screenshot = note.get("screenshot", "")
    if screenshot and os.path.exists(screenshot):
        b64 = _img_to_base64(screenshot)
        if b64:
            screenshot_html = (
                '<div class="screenshot">'
                f'<img src="{b64}" alt="截图">'
                '</div>'
            )

    html = HTML_TEMPLATE.format(
        title=title,
        shot_type_label=shot_label,
        created_at=created,
        screenshot_html=screenshot_html,
        content=content,
    )

    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(html)


def export_all_html(notes: list[dict], folder: str):
    """批量导出全部笔记到文件夹"""
    screenshots_dir = os.path.join(folder, "screenshots")
    os.makedirs(screenshots_dir, exist_ok=True)

    cards = []
    for note in notes:
        note_id = note["id"]
        title = note.get("title") or "无标题"
        content = note.get("content") or ""
        created = _format_time(note.get("created_at", ""))
        shot_type = note.get("shot_type", "none")
        shot_label = SHOT_TYPE_MAP.get(shot_type, "📝 纯文字")
        preview = content[:50] + ("..." if len(content) > 50 else "")
        if not preview.strip():
            preview = "（无内容）"

        # 缩略图处理
        thumb_html = ""
        screenshot = note.get("screenshot", "")
        if screenshot and os.path.exists(screenshot):
            dest_img = os.path.join(
                screenshots_dir, os.path.basename(screenshot)
            )
            shutil.copy2(screenshot, dest_img)
            rel_path = f"screenshots/{os.path.basename(screenshot)}"
            thumb_html = (
                f'<img class="thumb" src="{rel_path}" alt="缩略图">'
            )
        else:
            thumb_html = '<div class="no-thumb">无截图</div>'

        cards.append(
            f'<div class="note-card">'
            f'{thumb_html}'
            f'<div class="info">'
            f'<h2>{title}</h2>'
            f'<div class="meta">'
            f'<span class="type-tag">{shot_label}</span>'
            f' &nbsp; {created}'
            f'</div>'
            f'<div class="preview">{preview}</div>'
            f'</div>'
            f'</div>'
        )

    export_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    html = INDEX_TEMPLATE.format(
        note_cards="\n".join(cards),
        export_time=export_time,
        total=len(notes),
    )

    index_path = os.path.join(folder, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)
