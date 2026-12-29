# DOLOS 独立语义 Session v4：边界校正

v4 在 v3 的610个语义 Session 基础上，仅用明确节目文本证据校正边界，不读取旧 Session/S–R/IIU，也不使用真假结果。

## 本轮边界证据

- 本故事开场主张之前的主持人/轮次提示；
- `truth or lie`、`please reveal`、`were you telling the truth` 等裁决或揭晓提示；
- 300秒搜索范围内，下一个不同且由 clip 文本直接匹配的 Wiki 主张开始。

## 结果

- 197个 Session 获得新边界：188个只修正结尾，8个只修正开头，1个同时修正两侧。
- 固定结尾从 v3 的较大规模降至119个；固定开头仍有191个。
- 综合高置信 Session 从55个提升至106个。
- 目前高106、中179、低296、未解决29。
- 边界变化已限制在核心 clip 区间之外；不存在新开头晚于核心开始或新结尾早于核心结束的记录。
- 下一主张边界只允许在核心结束后300秒以内使用，避免跨越多段节目内容。

## 文件

- `DOLOS_independent_session_boundary_refinements_v4.csv`：每个 Session 的新旧边界、方法及证据文本。
- `DOLOS_independent_sessions_v4_semantic_boundaries.csv`：应用新边界后的 Session 主表。
- `DOLOS_independent_session_turns_v4_semantic_boundaries.csv`：重新切分的完整对话。
- `DOLOS_independent_clip_to_session_v4_semantic_boundaries.csv`：clip 到 v4 Session 的映射。
- `DOLOS_independent_session_issues_v4_semantic_boundaries.csv`：仍待处理的问题。

低置信和未解决部分仍是候选数据，不能直接视为最终金标准。
