# DOLOS 对应 WILTY Wiki 节目条目资源

## 本轮结果

- DOLOS 映射目标：65 个实际节目条目。
- MediaWiki API 成功：65 / 65，覆盖率 100%。
- 结构化轮次条目：630 条，其中 597 条含明确人物名称。
- 嘉宾/队伍记录：279 条；`04x09` 是汇编集，包含 22 位跨集嘉宾。
- True/Lie 仅保存在 `wiki_outcome_raw`，用途固定为 `source_metadata_only`，不参与对话恢复。

## 文件组织

- `DOLOS_WILTY_Wiki_overview_pages.csv`：每集一行，包括实际季集号、DOLOS 原映射号、播出日期、队长、嘉宾、节目结果、最终比分、Liar of the Week、来源版本号。
- `DOLOS_WILTY_Wiki_overview_named_items.csv`：按节目轮次展开的陈述、Connections、This is My 嘉宾身份及无人物名题目。
- `DOLOS_WILTY_Wiki_overview_guests.csv`：逐人记录队伍归属；`08x06` 正确保留 Greg Davies 代替 Lee Mack 担任客席队长的情况。
- `DOLOS_WILTY_Wiki_overview_raw_manifest.csv`：65 个实际目标页的原始文件、Wiki revision ID 和 revision timestamp。
- `DOLOS_WILTY_episode_mapping_corrections.csv`：旧映射与实际节目集号的修正证据。
- `../work/resources/wilty_wiki/overview_api_raw/`：逐集 MediaWiki API 原始 JSON，保留原始 wikitext。
- `../work/wilty_wiki_overview_checkpoint.json`：机器可读断点。

## 已确认的映射修正

DOLOS 原映射 `08x08` 对应的 YouTube 视频 `r_EYquoGsK0`，其 oEmbed 标题明确为 `Would I Lie To You Season 8 Episode 9 (S08E09)`；嘉宾 Adrian Chiles、Seann Walsh、Aisling Bea、June Brown 也与 Wiki `Series 8, Episode 9` 完全一致。因此 Wiki 资源输出使用实际集号 `08x09`，同时用 `dolos_episode_code=08x08` 保留可追溯性。

## 来源差异与边界

- Wiki 原文在 `06x02` 将 `Sanjeev Bhaskar` 拼为 `Sanjeev Bhaska`。结构化数据保留 Wiki 原文；DOLOS/官方嘉宾字段可作为规范名称参考。
- `04x09` 是 compilation，原页没有标准胜负及最终比分；空值是来源事实，不是解析失败。
- Wiki 条目页提供节目结构、人物陈述和结果，但不是逐轮完整对话，也没有节目时间戳。
- 原始目录中还保留了曾用于核查错误映射的 `08x08.json`；它不在 65 个选定目标页清单中，正式输出使用 `08x09.json`。
