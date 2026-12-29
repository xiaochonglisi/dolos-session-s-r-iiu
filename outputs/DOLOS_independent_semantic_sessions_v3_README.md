# DOLOS 独立语义 Session v3

## 生成原则

- 不读取旧 Session、S–R 或 IIU 作为生成依据。
- 不使用 DOLOS 或 Wiki 的真假结果参与对话恢复。
- 依据 DOLOS 时间和人物、clip-local ASR、完整节目定时文本以及 WILTY Wiki 的人物—主张文本进行语义重分组。
- v1/v2 文件均保留，v3 不覆盖旧输出。

## 从 v1 到 v3 的变化

- v1 时间候选 Session：691。
- v3 语义候选 Session：610。
- 75 个 v3 Session 合并了两个或更多 v1 时间组。
- 302 个 clip 直接匹配到 Wiki 主张文本。
- 563 个后续 clip 根据同一人物、时间连续性以及前一个直接匹配主张传播到相同故事。
- 没有保留任何缺乏证据的自动拆分；一次由异常倒置时间造成的假拆分已修正。

## 当前质量

- 语义证据：高 233、中 52、仅时间关系 258、缺少 clip 文本 67。
- 综合 Session 置信度：高 55、中 230、低 296、未解决 29。
- 仍有 401 个 Session 至少一侧边界使用固定上下文扩展，而不是明确节目结构信号。

## 主要文件

- `DOLOS_independent_sessions_v3_semantic.csv`：语义重分组后的 Session 主表。
- `DOLOS_independent_session_turns_v3_semantic.csv`：重新切分的完整对话行。
- `DOLOS_independent_clip_to_session_v3_semantic.csv`：1,678 个锚点的新 Session 映射及 clip 文本角色。
- `DOLOS_independent_semantic_clip_assignments_v3.csv`：每个 clip 的直接/传播主张归属证据。
- `DOLOS_independent_semantic_regroup_decisions_v3.csv`：v1 到 v3 的合并关系。
- `DOLOS_independent_session_issues_v3_semantic.csv`：仍需校验的语义、边界和文本缺失问题。

## 状态说明

v3 已经从纯时间聚类升级为内容感知 Session，但高/中置信部分仍应做抽样复核，低置信和未解决部分不能直接作为最终金标准。
