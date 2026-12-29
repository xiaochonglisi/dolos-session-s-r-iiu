# DOLOS 当前资源总览

更新时间：2026-12-21

## 基础范围

- DOLOS 样本：1,678
- YouTube 视频：75
- 映射到 WILTY 节目：65 个实际节目条目
- 已确认映射修正：DOLOS 原编码 `08x08` 对应实际节目 `08x09`

## 来源与覆盖

| 来源 | 节目覆盖 | DOLOS 样本覆盖 | 当前可用信息 | 主要限制 |
| --- | ---: | ---: | --- | --- |
| DOLOS 映射表 | 65/65 | 1,678/1,678 | YouTube ID、EP 编号、嘉宾组合、样本数 | 本身不含节目字幕 |
| Subsaga ASS/SRT | 47/65 | 1,231/1,678，73.36% | 24,549 条字幕事件、开始/结束时间、ASS 样式和颜色 | `actor` 全为空；颜色不能直接当作说话人身份；18 集缺失 |
| Forever Dreaming | 63/65 | 1,607/1,678，95.77% | 42,700 行完整转录文本、舞台说明、140 条明确人物线索 | 无时间戳；41,563 行仍无明确说话人；缺少 `04x01`、`04x02` |
| WILTY Wiki 条目页 | 65/65 | 1,678/1,678，100% | 节目日期、嘉宾和队伍、轮次、630 条节目条目、597 条具名条目、比分、revision 信息 | 不是完整逐轮对话；无节目时间戳 |
| YouTube oEmbed 审计 | 75/75 视频返回元数据 | 1,678/1,678 | 视频 ID 的元数据可用性 | 不代表所有地区都能播放，也不能排除版权、登录或年龄限制 |
| DecepBench | 无公开文本数据包 | 不适用 | 论文方法说明：Whisper 转录及人工抽查 | 未发现作者公开的转录语料或处理代码 |

## 当前文件资产

### 1. 节目映射与覆盖

- `DOLOS_WILTY_resource_manifest.csv`：65 集的 DOLOS、YouTube、Subsaga 和 Wiki 映射。
- `DOLOS_WILTY_episode_mapping_corrections.csv`：已确认的 `08x08 → 08x09` 修正。
- `DOLOS_YouTube_75_video_availability_audit.csv`：75 个 YouTube ID 的元数据审计。

### 2. Subsaga

- `DOLOS_Subsaga_dialogue_full.csv`：24,549 条带时间戳字幕事件。
- `DOLOS_Subsaga_ASS_styles.csv`：188 条“节目－样式”定义。
- `work/resources/subsaga/raw/`：47 个 ASS 和 47 个 SRT。
- 已保留 4 种主要字幕颜色及 3,944 条行内颜色覆盖，但这些样式尚不能直接证明人物身份。

### 3. Forever Dreaming

- `DOLOS_ForeverDreaming_dialogue_63episodes.csv`：42,700 行节目转录。
- `DOLOS_ForeverDreaming_explicit_speaker_cues.csv`：115 条 `NAME:` 提示和 25 条人物动作提示。
- `DOLOS_ForeverDreaming_parse_summary.csv`：63 集解析统计。
- `ForeverDreaming_manual_save_kit/saved_html/`：63 个原始保存页面。

### 4. WILTY Wiki

- `DOLOS_WILTY_Wiki_overview_pages.csv`：65 个实际节目条目的节目级信息。
- `DOLOS_WILTY_Wiki_overview_named_items.csv`：630 条轮次、陈述和 Connections 信息。
- `DOLOS_WILTY_Wiki_overview_guests.csv`：279 条嘉宾及队伍记录。
- `DOLOS_WILTY_Wiki_overview_raw_manifest.csv`：原始文件及 Wiki revision 信息。
- `work/resources/wilty_wiki/overview_api_raw/`：65 个选定页和 1 个用于映射核查的 `08x08` 对照页。
- `DOLOS_WILTY_Wiki_overview_resources_complete.zip`：Wiki 条目资源完整包。

### 5. 研究参考和诊断

- `DecepBench_text_resource_findings.md`：DecepBench 公开文本资源调查。
- `DOLOS_04x01_04x02_source_gap_diagnosis.csv`：两集字幕源缺口诊断。
- `WILTY_Wiki_overview_README.md`：Wiki 条目资源说明。

## 各来源最适合的用途

- 节目时间戳：优先使用 Subsaga。
- 完整节目措辞和舞台说明：优先使用 Forever Dreaming。
- 嘉宾身份、队伍、轮次、具名陈述及节目结构：优先使用 WILTY Wiki。
- 视频 ID 是否仍返回公开元数据：使用 YouTube oEmbed 审计。
- DecepBench：仅作为方法参考，不能作为可下载文本来源。

## 仍未解决的问题

1. `04x01` 和 `04x02` 仍没有 Forever Dreaming 或 Subsaga 的完整字幕资源。
2. 目前没有单一来源同时提供“完整对话、准确时间戳、逐轮明确说话人”。
3. Forever Dreaming 的大部分文本没有明确说话人标签。
4. Subsaga 的颜色和样式可用于辅助分段，但不能直接强制映射到人物。
5. WILTY Wiki 的 True/Lie 只保留为来源元数据，不用于对话恢复。
6. YouTube oEmbed 成功不等价于实际播放可用。
