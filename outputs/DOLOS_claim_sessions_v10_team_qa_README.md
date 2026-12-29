# DOLOS 主张 Session v10：队伍与问答增强版

v10 以 v9.1 的主张锚定 Session 为唯一权威骨架，不改变其主张归属或边界；仅迁移 v8 中能够按视频、时间和字幕文本精确对齐的说话人、A/B 队伍、主持人及提问方向信息。

## 结果

- Session：379
- 完整定时 turn：31,622
- 已映射 DOLOS 数据行：1,579 / 1,678（94.1%）
- 主张方队伍已确定：375 / 379；其余 4 条 Wiki 条目没有主张者姓名
- 从 v8 迁移的对方队伍问题 turn：5,262
- 从 v8 迁移的主持人提示/转场 turn：552
- ForeverDreaming 明确姓名线索：65
- clip 找到同一主张轮内最近问题：1,367
  - 高置信（问题结束至 clip 开始不超过 10 秒）：1,110
  - 中置信（不超过 30 秒）：229
  - 低置信（不超过 60 秒）：28
- 说话人迁移冲突：0

## 使用原则

- Session 边界、主张者和 `This is My...` 组合轮次以 v9.1 为准。
- v8 只作为说话人/队伍证据来源，不能反向改变 v9.1 的 Session。
- v9.1 已由 Wiki 主张或 DOLOS clip 直接确认的说话人优先，不被 v8 覆盖。
- 多个 v8 证据冲突时保持未知；当前通过队伍和姓名归一化后没有遗留冲突。
- `nearest_prior_question_*_v10` 是同一主张 Session 内、目标 clip 前 60 秒范围内最近的问题候选，不等价于已经完成语义级 S–R 判定；应结合置信度使用。
- 不使用真假标签。

## 文件

- `DOLOS_claim_sessions_v10_team_qa_enriched.csv`：Session 主表，新增主张方队伍、预期提问方和队伍置信度。
- `DOLOS_claim_session_turns_v10_team_qa_enriched.csv`：完整 turn 表，新增 v10 说话人、说话人依据、队伍和互动方向。
- `DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv`：clip 映射表，新增最近问题、问题方队伍、时间差和问答关系置信度。
- `DOLOS_claim_session_v10_speaker_conflicts.csv`：冲突审核表；当前只有表头，无冲突行。
- `../work/claim_sessions_checkpoint_v10.json`：v10 断点。

## 推荐主表

后续恢复 S–R、IIU 或与旧标注比较时，建议以 v10 三张表为输入；v8 仅保留作证据追溯，v9.1 保留作未增强的结构基线。
