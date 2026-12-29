# DOLOS 独立 Session 重建 v1

## 口径

本版本只以 `Dolos.xlsx`/`dolos_timestamps.csv` 的 clip、人物、YouTube 视频和时间为锚点。生成过程中没有读取旧 Session、S–R 或 IIU 标注；旧资产留到独立版本固定后再做差异比较。

原始 YouTube ASR 可以作为节目文本来源使用，但不会继承以前基于它生成的边界、问答或说话人判断。

## 当前结果

- DOLOS 锚点：1,678 行，1,677 个唯一 clip ID；`YW_WILTY_EP46_truth1` 在原表重复出现一次，两个锚点均被保留。
- 独立候选 Session：691 个。
- 对话行：41,231 行。
- Session 置信度：高 174、中 452、低 36、未解决 29。
- 文本来源：442 个 Session 使用高置信时间对齐的 Subsaga ASS；184 个使用 YouTube 原始 ASR；36 个仅保留未验证同钟的 Subsaga 候选；29 个目前没有可安全定位的定时文本。
- 47 个视频完成 ASR–Subsaga 独立 5-gram 时间对齐，全部达到高置信；覆盖 1,077 个 DOLOS 锚点。

## 文件

- `DOLOS_independent_session_anchor_index_v1.csv`：1,678 个 DOLOS 锚点及节目、来源和对齐状态。
- `DOLOS_independent_timeline_alignment_v1.csv`：每个 YouTube 视频与 Subsaga 完整节目时间轴的偏移和置信度。
- `DOLOS_independent_sessions_v1.csv`：每个候选 Session 的边界、目标人物、clip 集合、来源和置信度。
- `DOLOS_independent_session_turns_v1.csv`：完整时间窗内的逐行对话候选，包含前情、问题候选、目标 clip 重叠文本、追问和后续语境。
- `DOLOS_independent_clip_to_session_v1.csv`：每个 DOLOS 锚点到独立 Session 的映射。
- `DOLOS_independent_session_issues_v1.csv`：边界、时间轴和缺失来源问题。

## 仍需完成后才能称为“可靠最终版”

1. 用 WILTY Wiki 的轮次/人物资料和 ForeverDreaming 的显式说话人提示，解析 `OTHER_UNKNOWN`。
2. 对 461 个含启发式边界的 Session 进一步寻找主张开始、裁决/揭晓结束等节目结构证据。
3. 处理 36 个未验证同钟 Session 和 29 个没有定时文本的 Session。
4. 固定独立版后，才加载旧 Session/S–R/IIU，生成差异统计；旧标注不会反向影响独立版。

## 重要限制

`target_clip_overlap` 只表示字幕时间与目标人物的 DOLOS clip 重叠，不自动等同于“这句话一定由目标人物说”。因为画面中的目标人物可能正在听别人提问，所以该字段的说话人置信度最高只标为中等，等待后续人物来源校验。
