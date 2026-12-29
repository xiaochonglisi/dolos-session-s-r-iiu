# Forever Dreaming 手工保存工具包

## 最省事的操作

1. 双击 `01_打开保存导航页.html`。
2. 按集数点击“打开打印版”。
3. 等页面显示完整节目文字后，按 `Ctrl+S`。
4. 保存类型选择“网页，仅 HTML”或“网页，完整”。
5. 文件名使用导航页显示的名称，例如 `03x01.html`。
6. 保存到本目录下的 `saved_html` 文件夹。
7. 保存完成后告诉 Codex；Codex 会运行批量解析并检查遗漏。

## 重要提醒

- 不要保存标题为 `Loading...` 的 Anubis 加载页。
- 页面中只有明确写出的 `NAME:` 或 `NAME ACTION` 才会作为已确认说话人。
- 没有姓名的台词会保留为 `unattributed_text`，不会强行推断。
- 当前 DOLOS 映射有 65 集，Forever Dreaming 找到其中 63 集；缺少 `04x01` 和 `04x02`。

## 文件说明

- `01_打开保存导航页.html`：63 集的可点击导航与保存进度勾选。
- `saved_html/`：把浏览器保存的 HTML 放在这里。
- `DOLOS_ForeverDreaming_transcript_links.csv`：完整链接和资源状态表的副本。
- `parse_foreverdreaming_saved_html.py`：单页解析器副本。
- `batch_parse_saved_pages.py`：批量解析入口。

