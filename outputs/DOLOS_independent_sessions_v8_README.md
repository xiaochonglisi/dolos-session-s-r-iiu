# DOLOS 独立 Session v8（语义补强与保守合并）

本版本不使用旧 Session、S–R、IIU 标注，也不使用真假标签。它以 DOLOS clip 为锚点，结合完整定时字幕、DOLOS 主角规则、WILTY Wiki 主张文本及 A/B 队伍信息生成。

## 本轮结果

- v7 输入 Session：610
- v8 输出 Session：596
- 低语义置信 Session 中，通过整段对话和人物一致性新确认：139（高 113、中 26；合并后对应 125 个 Session）
- 同一主张被拆分的候选：17 组
  - 自动合并：14 组（同视频、同主角、同 Wiki 主张、相邻核心时间差不超过 120 秒）
  - 保留人工复核：3 组（时间差 177–286 秒）
- 唯一 DOLOS clip：1,677；全部保留，且没有 clip 跨多个 Session
- 合并去重后的完整对话 turn：38,900

## 主要文件

- `DOLOS_independent_sessions_v8_semantic_merged.csv`：Session 主表；含主角、核心时间、完整 Session 时间、Wiki 主张、队伍、语义/时间线置信度和 v8 合并谱系。
- `DOLOS_independent_session_turns_v8_semantic_merged.csv`：Session 内完整定时对话；含说话人、说话人置信度、队伍、提问候选、与 clip 的重叠关系和来源样式。
- `DOLOS_independent_clip_to_session_v8_semantic_merged.csv`：每个 DOLOS 数据行到 v8 Session 的映射；保留 v6 原 Session ID，便于追溯。
- `DOLOS_independent_semantic_merge_plan_v8.csv`：17 组重复主张候选及自动合并/人工复核决定。
- `DOLOS_independent_sessions_v8_open_issues.csv`：所有仍需复核或等待更强来源的 Session；包含候选 Wiki 主张、得分、问题类型与建议动作。
- `DOLOS_low_semantic_session_resolutions_v7.csv`：此前 258 个低语义置信 Session 的逐项匹配证据和分数。

## 尚未完全确定

开放问题表共有 192 个 Session（问题类型可重叠）：

- 85：存在 Wiki 候选，但分数或候选间差距不足，不能强行确认。
- 34：完整对话仍没有可靠 Wiki 主张匹配。
- 67：缺少可用 clip 文本，无法建立可靠语义锚点。
- 36：时间线置信度低。
- 29：没有可用定时来源（集中在 02x02、04x09、08x09）。
- 6：属于 3 组长间隔的“可能同一主张拆分”，仅列为人工复核，未自动合并。

这里的语义问题、时间线问题和长间隔候选可能发生在同一 Session，因此不能直接相加。`final_session_confidence` 是 v5 时的旧综合字段；当前判断应优先查看 `semantic_confidence_v7`、`timeline_confidence`、`v8_merge_status` 和开放问题表，不应把旧综合字段当作 v8 的最终结论。

## 断点

断点记录位于 `../work/semantic_merge_checkpoint_v8.json`。重跑入口为 `../scripts/merge_resolved_semantic_sessions_v8.py`。
