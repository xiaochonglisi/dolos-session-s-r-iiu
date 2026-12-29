# DOLOS 正式可用对比发布层 v12

本目录是对比后的正式可用层。它不覆盖 v10 Session、ISO 自动预标注、历史 Session、IIU 或 S–R 源文件。所有改判只写在本目录和审计日志中。

生成时间：2026-12-23 12:17 +08:00  
脚本：`scripts/compare_sessions_v12.py`、`scripts/compare_annotations_v12.py`、`scripts/build_formal_release_v12.py`

## 使用原则

- 任务 A（Session）和任务 B（标注）分开使用，分开统计。
- Session 合并、边界变长，不自动算标注错误。
- 旧版和新版都不默认正确。
- ISO 结果是自动预标注 baseline，不是人工金标。
- 时间最近的问题不是真实 stimulus 金标。
- 真假标签不参与匹配或功能判断。
- 无法确认的记录保持 blocked 或 caveat，不强行补全。

## 正式可用文件

| 文件 | 用途 |
|---|---|
| `DOLOS_formal_clip_session_assignment_v12.csv` | 1,678 个锚点的正式 Session 建议。主键 `anchor_id`。 |
| `DOLOS_formal_usable_clip_sessions_v12.csv` | 可进入后续 Session 使用的锚点。 |
| `DOLOS_formal_blocked_clip_sessions_v12.csv` | 暂不可用的 Session 锚点。 |
| `DOLOS_formal_clip_annotation_usability_v12.csv` | 标注可用性总表。 |
| `DOLOS_formal_usable_clip_annotations_v12.csv` | 可作为自动 baseline 或带保留使用的标注。 |
| `DOLOS_formal_blocked_clip_annotations_v12.csv` | 因 Session、时间轴、跨主张 clip 或文本缺失而阻断的标注。 |
| `DOLOS_contradiction_audit_log_v12.csv` | 矛盾点裁定留痕。每条有 `decision_id`、证据、时间戳、置信度和未确认原因。 |
| `DOLOS_formal_release_stats_v12.json` | 本发布层统计。 |

比较底稿仍在 `outputs/` 的 `*_v12.csv` / `*_v12.json`，不要和本正式层混用为“已修订源数据”。

## 可用性状态

Session：

- `usable`：已映射，且没有确认矛盾。
- `usable_with_caveat`：可用，但有 ASR 窗口差、Partial/canonical 并存、缺 clip 文本、This is My 人物范围差等保留。
- `usable_after_formal_reassignment`：确认 v10 把 clip 放进相邻主张 Session；正式层给出建议 Session，源 v10 未改。
- `blocked`：未映射，或 DOLOS/IIU 文本与 v10/ISO 定时文本不是同一故事。
- `blocked_for_single_session_annotation`：clip 跨越两个主张 Session。

标注：

- `usable_as_automatic_baseline`：高置信 ISO，且 Session 可用、无确认矛盾。仍不是金标。
- `usable_with_caveat`：中低置信、刺激分歧、分段冲突或 Session 保留项。
- `blocked`：不得进入正式标注使用。

## 已确认并留痕的主要矛盾

1. `DOLOS_1245` / `BRI_WILTY_EP58_lie_30`：Lee Mack 伴娘主张开场被放进上一轮 `CLAIM_SESS_0029`。正式建议 `CLAIM_SESS_0030`。
2. `DOLOS_1000` / `LS_WILTY_EP7_lie7`：Robert Webb 介绍 Viva 被放进上一轮 `CLAIM_SESS_0075`。正式建议 `CLAIM_SESS_0076`。
3. `DOLOS_0118` / `AN_WILTY_EP20_lie5`：主持人已把发言权交给 Omid，炸弹句发生在其主张轮，但 v10 锚点从 wiki 主张句才开始。正式建议 `CLAIM_SESS_0183`。
4. `YW_WILTY_EP56_*` 与部分 `LS_WILTY_EP75_*`：clip/IIU 文本与 v10 定时字幕、wiki 主张不是同一故事。这些锚点阻断，不把 ISO 文本写成正式 response。
5. `BRI_WILTY_EP61_lie_36`：41 秒 clip 同时覆盖上一主张裁决和下一 Possession 开场，阻断单 Session 标注使用。
6. ISO 有 2 条正式 clip 缺 response；7 条把问句混进 response 并标成 Question；3 条 ISO stimulus 不像问题。这些只在正式层撤回或降级，不回写 ISO 源文件。

## 明确不算错误的变化

- 613 个历史私有 Session 中，绝大多数被 v10 保持或合并到同一主张轮。
- v10 补入主张前情、他人提问和目标人物回答，属于组织方式改善。
- Partial Session 与 canonical Session 并存，按同一主张的不同剪辑处理。
- IIU 的 `L1` / `Operation` / `Task` 与 ISO communicative function 不是同一标签空间，不能按字符串相同计算准确率。

## 下游建议

1. Session 下游先读 `DOLOS_formal_usable_clip_sessions_v12.csv`，用 `recommended_claim_session_id`。
2. 标注下游先读 `DOLOS_formal_usable_clip_annotations_v12.csv`，并按 `iso_annotation_confidence` 分层。
3. 所有 blocked 记录只进入人工复核，不自动修补。
4. 任何回写源文件的动作都需要另开修订层，不能直接改 v10 或 ISO v1。
