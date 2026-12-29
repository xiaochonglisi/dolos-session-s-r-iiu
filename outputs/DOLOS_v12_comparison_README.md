# DOLOS 新旧版本对比结果 v12

本轮完成两项独立任务，并另建正式可用层。源文件未修改。真假标签未用于匹配或功能判断。

## 任务 A：Session 划分对比

底稿：

- `DOLOS_clip_session_assignment_comparison_v12.csv`
- `DOLOS_legacy_private_session_to_v10_crosswalk_v12.csv`
- `DOLOS_v10_to_legacy_private_session_crosswalk_v12.csv`
- `DOLOS_legacy_topic_session_to_v10_comparison_v12.csv`
- `DOLOS_session_confirmed_boundary_issues_v12.csv`
- `DOLOS_session_organization_differences_v12.csv`
- `DOLOS_session_unresolved_v12.csv`
- `DOLOS_session_speaker_review_v12.csv`
- `DOLOS_session_comparison_stats_v12.json`

主要结果：

- v10 锚点 1,678；正式历史 clip 1,479。
- 正式 clip 中 1,477 条映射到 v10，3 条未映射。
- 历史私有 Session 613：多数一对一或被合并；2 条 Partial/canonical 并存；3 条拆分后仍需结合 clip 看；1 条全部未映射。
- v10 覆盖正式 clip 的 Session 中，85 个合并了多个历史私有 Session。这是主张轮组织方式，不自动算错误。
- 历史话题 Session 459：432 条映射到一个 v10 Session。v10 普遍补入提问、回答和前情。
- 自动层确认的 v10 边界错误先收紧为 2 条；正式裁定后又根据 turn 证据确认第 3 条 Omid 主张轮起点过晚。
- EP56 / 部分 EP75 的文本对不上，按时间轴或剪辑错位处理，不把“v10 更长”当成原因。

说话人差异沿用 v11 的 3,547 条，全部保持未确认：147 条明确冲突、1,159 条旧“其他人”对 v10 主角、2,241 条证据不足。证据不足不算确认冲突。

## 任务 B：划分后的标注对比

开始前已阅读 ISO 方法档案和 Profile v1.1。Session 变化没有计入 dialogue act 错误。

底稿：

- `DOLOS_ISO_vs_IIU_clip_comparison_v12.csv`
- `DOLOS_IIU_to_ISO_functional_act_crosswalk_v12.csv`
- `DOLOS_IIU_question_to_ISO_stimulus_crosswalk_v12.csv`
- `DOLOS_SR_to_ISO_stimulus_dependence_crosswalk_v12.csv`
- `DOLOS_IIU_ISO_label_definition_map_v12.csv`
- `DOLOS_annotation_comparison_stats_v12.json`

主要结果（正式 1,479 clip）：

- 目标人物全部一致。
- response 文本：一致 808，部分一致 562，分歧 107，ISO 缺失 2。
- 分段：粒度不同 988，数量相同且对齐 451，未对齐 40。粒度不同本身不是错误。
- 刺激：双方都无外部刺激 234；ISO 补出历史未存问题 507；文本一致 135；文本分歧 105。ISO 补刺激只表示覆盖变化。
- 依赖：双方都有依赖且刺激一致 133；ISO 有依赖而旧 IIU 无问题链接 717。这与 ISO 恢复了更多 stimulus 一致，不能直接判旧版漏标。
- 标签映射：equivalent 303，compatible_but_different_granularity 1,372，not_comparable 206，conflicting 11，unresolved 379。
- 必须按 ISO High / Medium / Low 分层阅读 `DOLOS_annotation_comparison_stats_v12.json` 的 `by_iso_confidence`。

S–R 哈希桥接：时间桥 1,436，同视频文本桥 33，未桥接 10。

## 正式可用层

见 `outputs/formal_release_v12/README.md`。

- Session 可用 1,540，阻断 138。
- 标注可用 1,538，阻断 140。
- 审计决定 483 条，见 `DOLOS_contradiction_audit_log_v12.csv`。

正式层中的 `recommended_claim_session_id` 只是建议，不是对 v10 源文件的修改。
