# DOLOS 198 条缺失 Clip 的恢复断点

范围为旧版 1,479 条 Clip 清单与 v10 全量映射的差集。按 `clip_id` 去重后，共 198 条，分布在 8 个 YouTube 视频 ID 下。

| 节目 | 原始 YouTube 视频 ID | 缺失 Clip | 已映射 v10 Session | ISO V1 已有候选片内文本 | 本地节目文本 |
|---|---|---:|---:|---:|---|
| 08x09（DOLOS 旧码 08x08） | r_EYquoGsK0 | 49 | 0 | 0 | 本地 08x08.srt 已核到 Adrian Chiles 蜡烛故事，见下方核查记录 |
| 04x04 | X9LG_kwG9uQ | 43 | 42 | 39 | ASS 与 Forever Dreaming |
| 08x06 | YOw1CSQ1Kro | 25 | 25 | 23 | ASS 与 Forever Dreaming |
| 08x05 | HPlXvaGFJ3I | 21 | 19 | 18 | ASS 与 Forever Dreaming |
| 02x02 | TnL8Ulfl9aM | 18 | 0 | 0 | Forever Dreaming |
| 08x04 | JOqMqNlhLOI | 16 | 16 | 16 | ASS 与 Forever Dreaming |
| 04x09 | 7aahLFGgU4s | 14 | 0 | 0 | Forever Dreaming |
| 04x09 | HpM8HbO6KVQ | 12 | 0 | 0 | Forever Dreaming |
| 合计 | 8 个视频 ID | 198 | 102 | 96 | 7 个节目集次 |

此前的 YouTube 审计记录了这 8 个 ID 返回 HTTP 200 元数据。本轮正文检索中，7 个播放页无法读取，另一个只有历史页面标题。播放、下载及历史版权限制状态均未验证。两个本地 1,480 个媒体文件的集合中，按 Clip ID 和 YouTube ID 检索的命中数为 0。

- 旧版范围来自 `IIU/dolos_iiu_release_v1/clips.jsonl`。
- v10 映射与 ISO 候选来自 `outputs/DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv` 和 `outputs/DOLOS_ISO_clip_annotations_v1.csv`，按 `anchor_id` 连接。
- 本地节目文本在 `work/resources/subsaga/raw/` 和 `outputs/ForeverDreaming_manual_save_kit/parsed/`。
- 节目编号修正见 `outputs/DOLOS_WILTY_episode_mapping_corrections.csv`。7 集均有本地文本线索，08x09 的证据来自 08x08.srt 的实际对白。
- 后续用对应版本的本地媒体或时间锚点核对 Clip 边界。04x09 的两个视频 ID 需要分别对齐；节目文本可以帮助定位话题，节目时间轴与各个 YouTube 版本的时间轴需要单独核实。
