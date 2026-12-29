# WILTY Wiki 手工获取工具包

## 推荐操作

### 优先尝试：一键批量API

1. 双击 `02_浏览器一键批量获取.html`。
2. 点击“获取条目页 + 探测Transcript”。
3. 完成后点击“下载JSON结果”。
4. 把 `WILTY_Wiki_65episodes_API_bundle.json` 放回工具包目录或直接告诉Codex文件位置。
5. Codex运行 `parse_wilty_wiki_api_bundle.py`，自动生成页面覆盖表和人物记录表。

如果浏览器API请求失败，再使用下面的逐页保存方式。

### 备用：逐页保存

1. 双击 `01_打开WILTY_Wiki导航页.html`。
2. 点击某集的“打开节目条目页”。
3. 页面通常包含嘉宾、轮次和带人物名的陈述；按 `Ctrl+S` 保存。
4. 保存类型选择“网页，仅 HTML”或“网页，完整”。
5. 保存到本目录的 `saved_html` 文件夹。节目条目页推荐 `03x01_overview.html`，逐轮稿推荐 `03x01_transcript.html`；浏览器生成且带 Transcript 的长文件名也可以。
6. 回到导航页，把该集状态改为“已保存”。
7. 如果节目条目页不存在，把状态改成“页面不存在”。

## 复制正文备用方案

如果页面能看见但无法正常另存：

1. 复制正文。
2. 使用记事本保存为 UTF-8 文本。
3. 文件名使用集数代码，例如 `03x01.txt`。
4. 放入 `saved_text` 文件夹。

## 文件说明

- `01_打开WILTY_Wiki导航页.html`：65集候选字幕页及节目简介页。
- `saved_html/`：浏览器另存的HTML。
- `saved_text/`：无法另存HTML时手工复制的正文。
- `parse_wilty_wiki_saved.py`：单页HTML/TXT解析器。
- `batch_parse_saved_pages.py`：批量解析并生成覆盖统计。
- `DOLOS_WILTY_Wiki_manual_links.csv`：65集候选链接与DOLOS覆盖信息。

## 解析原则

- 优先读取Fandom正文区域 `mw-parser-output`。
- 节目条目页的 `NAME: statement` 作为明确人物陈述或连接说明。
- Transcript页的 `NAME: dialogue` 作为逐轮人物台词；带问号的姓名标签保留为低置信度，不强行修正。
- 嘉宾表格属于人物元数据，不会误当成逐轮台词。
- 没有明确姓名的内容不强行分配人物。
- 页面不存在、访问被拦截和解析失败分别记录；True/Lie只作为Wiki原始字段保存，不参与对话恢复。

