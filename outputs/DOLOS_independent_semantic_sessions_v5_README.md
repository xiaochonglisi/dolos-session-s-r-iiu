# DOLOS 独立语义 Session v5

v5 针对 v4 中仍使用固定扩展的边界，补充了更完整的节目换人及轮次表达，并允许用直接匹配的开场主张文本确定起点。

## 新增证据

- `starting with ...`、`X, you're next`、`X, it is you that is next`；
- `what is X to you`、`how do you know X` 等 This Is My 轮次提示；
- `are you telling the truth`、`tell us the truth`、`reveal your true identity` 等揭晓表达；
- 没有主持人提示时，直接匹配到 Wiki 主张的 clip-local ASR 起点；
- 下一故事或下一轮的强切换语句。

## 结果

- 在 v4 基础上又修正50个 Session：41个开头、9个结尾。
- 固定开头由191个降至150个。
- 固定结尾由119个降至110个。
- 综合置信度：高122、中163、低296、未解决29。
- 所有新边界均通过核心区间完整性检查，没有边界越过所属 DOLOS clips。

## 文件

- `DOLOS_independent_session_boundary_refinements_v5.csv`
- `DOLOS_independent_sessions_v5_semantic_boundaries.csv`
- `DOLOS_independent_session_turns_v5_semantic_boundaries.csv`
- `DOLOS_independent_clip_to_session_v5_semantic_boundaries.csv`
- `DOLOS_independent_session_issues_v5_semantic_boundaries.csv`

剩余固定边界主要属于三类：缺少 clip 文本、一个多人共同故事中目标人物并非开场人物、以及缺少可校准视频时间轴。继续自动收紧需要先解决多人共同故事的共享 Session 归属。
