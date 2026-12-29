# DOLOS 新版本对比分析交接

## 一、助手要完成的两项独立任务

### 任务 A：Session 划分对比

比较历史 Session 与新 v10 claim Session，回答：

1. 同一个 DOLOS clip 在新旧版本中属于哪个 Session；
2. 旧 Session 是否被 v10 合并、拆分或未映射；
3. v10 是否补入主张前情、他人提问和目标人物回答；
4. Session 起止时间、文本覆盖和说话人范围有何变化；
5. 哪些差异属于组织方式改善，哪些是确认的边界错误。

### 任务 B：划分后的标注对比

在 v10 Session 上下文确定后，比较历史 IIU/S–R 与新的 ISO/DIT++ 兼容标注，回答：

1. Clip 内目标人物文本是否一致；
2. 新旧 functional unit/IIU 分段是否一致；
3. stimulus 或 related question 是否一致；
4. response 与问题之间的功能依赖是否一致；
5. 旧标签是否能够映射到新的 dialogue act，或两者本来不可直接比较；
6. 差异属于旧版错误、新版自动预标注错误、组织差异，还是无法确认。

两项任务必须分开统计。Session 划分变化不能直接计为 dialogue act 标注错误。

## 二、新版本 Session 文件

根目录：

```text
C:\Users\HRH\Documents\Codex\2026-12-17\dolos-session-session-s-r-iiu
```

### 1. Session 汇总

```text
outputs\DOLOS_claim_sessions_v10_team_qa_enriched.csv
```

- 379 个 claim-centered Sessions；
- 一行一个 Session；
- 主键：`claim_session_id`；
- 包含节目、主张人物、主张文本、Session 起止时间、Clip 列表、队伍和来源置信度。

### 2. Session 完整对话

```text
outputs\DOLOS_claim_session_turns_v10_team_qa_enriched.csv
```

- 31,622 个定时 turns；
- 主键建议：`claim_session_id + turn_index`；
- 包含文本、时间、原说话人、v10 说话人、队伍、角色、问题候选和重叠 Clip。

这是检查 Session 边界、提问、回答和说话人的主要证据表。

### 3. Clip 到 Session 映射

```text
outputs\DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv
```

- 1,678 个 DOLOS 锚点记录；
- 主键：`anchor_id`，不要单独使用 `clip_id`，因为有一个 `clip_id` 重复；
- 1,579 行映射到 v10 claim Session，99 行未映射；
- 包含目标人物、Clip 时间、Clip 文本、Session、队伍和最近问题候选。

注意：字段名 `v9_claim_session_id` 沿用了前一阶段命名，但在该 v10 文件中承载当前 claim Session 映射。

### 4. 说话人冲突表

```text
outputs\DOLOS_claim_session_v10_speaker_conflicts.csv
```

当前为 0 条显式冲突。这不表示所有 turn 都有个人级说话人证据；大量 turn 仍可能只有队伍级或 unknown 证据。

### 5. Session 方法说明与断点

```text
outputs\DOLOS_claim_sessions_v10_team_qa_README.md
work\claim_sessions_checkpoint_v10.json
```

v10 在 v9.1 claim-anchored 边界上增加队伍和问题信息，没有重新改变 v9.1 的 Session 边界。

## 三、新版本标注文件

### 1. 人工查看工作簿

```text
outputs\DOLOS_ISO24617_clip_annotations_v1.xlsx
```

包含 Summary、Clip annotations、Review queue 和 Label guide。适合筛选和人工浏览，不是最完整的程序输入。

### 2. Clip 级标注汇总

```text
outputs\DOLOS_ISO_clip_annotations_v1.csv
```

- 1,678 行；
- 主键：`anchor_id`；
- 汇总 stimulus、response、功能、certainty、依赖 antecedent、置信度和复核原因。

### 3. Functional segments

```text
outputs\DOLOS_ISO_functional_segments_v1.csv
```

- 4,750 个功能片段；
- 主键：`unit_id`；
- 保存 stimulus/response 角色、时间、speaker、addressee、文本、来源和分段置信度。

与旧 IIU 比较文本分段时，主要使用这张表。

### 4. Dialogue acts

```text
outputs\DOLOS_ISO_dialogue_acts_v1.csv
```

- 4,968 个 dialogue acts；
- 主键：`dialogue_act_id`；
- 外键：`unit_id`；
- 保存 dimension、communicative function、certainty、conditionality、sentiment 和标注依据。

一个 functional segment 可以对应多个不同维度的 dialogue acts，因此 act 数量可以大于 unit 数量。

### 5. Dependence links

```text
outputs\DOLOS_ISO_dependence_links_v1.csv
```

- 2,896 条依赖关系；
- 主键：`link_id`；
- 连接 dependent dialogue act 与 antecedent dialogue act；
- 包含 `functionalDependence` 和 `feedbackDependence`。

与旧 `related_question_id`、S–R stimulus-response 关系比较时使用这张表。

### 6. 人工复核队列

```text
outputs\DOLOS_ISO_review_queue_v1.csv
```

- 808 条；
- 包含 650 个中置信和158个低置信 Clip；
- 主要问题包括多问题候选、混合说话人字幕、未映射 Session、文本缺失和多维候选。

新标注属于自动预标注 baseline，不是人工金标。对比时不得默认新版本一定正确。

### 7. 标注方法、Profile 和断点

```text
outputs\DOLOS_ISO24617_ANNOTATION_METHOD_v1.md
outputs\DOLOS_ISO24617_2_PROFILE_v1_1.md
work\iso24617_clip_annotation_checkpoint_v1.json
scripts\build_iso24617_clip_annotations_v1.py
```

助手开始任务 B 前必须先阅读方法档案和 Profile。

## 四、历史版本位置

### 1. 历史话题 Session

```text
C:\Users\HRH\Desktop\实验\数据\按话题拆开的session文本.csv
C:\Users\HRH\Desktop\实验\数据\按话题拆开的session.csv
```

- 12,749 行历史对话文本；
- 459 个历史话题 Session。

### 2. 历史私有 Session 恢复工程

```text
C:\Users\HRH\Desktop\实验\研究项目\clip_context_and_session_qa
```

主要内容：

```text
private_task_mapping.csv
session_qa_batch_v1\SESS_*.json
```

- 1,479 个正式 Clip；
- 613 个历史私有 `SESS_*` Sessions。

### 3. 历史 IIU

```text
C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1\iiu_units.jsonl
C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1\questions.jsonl
C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1\clips.jsonl
```

- 2,271 个 IIU；
- 518 个问题；
- 1,479 个正式 Clip。

### 4. 历史 S–R

```text
C:\Users\HRH\Desktop\实验\研究项目\dolos_win\cdom_iiu_pavf_v1\external_text_knowledge_transfer_v1\v5\results\event_teacher_sidecar_v1\clip_event_sidecar.jsonl
C:\Users\HRH\Desktop\实验\研究项目\dolos_win\cdom_iiu_pavf_v1\external_text_knowledge_transfer_v1\v5\results\event_teacher_sidecar_v1\teacher_visible_only.jsonl
```

各 1,479 行。

## 五、已有 Session 对比结果

已有 v11 对比可以作为任务 A 的起点，不必重复从零配对：

```text
outputs\DOLOS_legacy_session_to_v10_crosswalk_v11.csv
outputs\DOLOS_v10_to_legacy_session_crosswalk_v11.csv
outputs\DOLOS_v10_vs_legacy_clip_session_differences_v11.csv
outputs\DOLOS_v10_vs_legacy_topic_session_differences_v11.csv
outputs\DOLOS_v10_vs_legacy_speaker_differences_v11.csv
outputs\DOLOS_v10_vs_legacy_handoff_v11_README.md
```

这些文件只记录差异，没有修改旧版或 v10。

## 六、两项对比的连接方法

### A. Session

建议连接顺序：

```text
历史 clip_id
  -> private_task_mapping / 历史话题 Session
  -> v10 Clip mapping 中的 clip_id 或 anchor_id
  -> v10 claim_session_id
```

需要分别标记：

- one-to-one；
- old split in v10；
- old merged in v10；
- unmapped；
- partial/canonical Session 并存；
- 仅边界扩大；
- 文本或说话人发生实质变化。

### B. 划分后的标注

建议连接顺序：

```text
旧 clip_id
  -> 新 Clip annotations.anchor_id / clip_id
  -> Functional segments.unit_id
  -> Dialogue acts.dialogue_act_id
  -> Dependence links
```

比较层次：

1. Clip 覆盖和目标人物；
2. response 文本及时间；
3. unit 分段；
4. stimulus/question 文本及说话人；
5. response 到 stimulus 的依赖；
6. communicative function 和 qualifier。

旧 IIU 的 `L1`、`L2`、`Operation`、`Task` 与 ISO communicative function 不是天然同一标签空间。必须先建立字段定义映射，再报告：

- equivalent；
- compatible_but_different_granularity；
- conflicting；
- not_comparable；
- unresolved。

不得直接按字符串是否相同计算准确率。

## 七、助手应交付的结果

### Session 对比

1. 新旧 Session crosswalk；
2. 合并、拆分、未映射和边界变化统计；
3. 逐 Clip Session 归属差异；
4. 已确认边界错误、组织差异和无法确认清单。

### 标注对比

1. 旧 IIU 到新 functional segments/dialogue acts 的 crosswalk；
2. 旧问题/S–R 到新 stimulus 和 dependence link 的 crosswalk；
3. 文本、说话人、分段、功能、certainty 和依赖差异统计；
4. 分开报告新标注 High、Medium、Low 三个置信度层；
5. 已确认旧版错误、已确认新版错误、仅标准体系差异和 unresolved 清单。

## 八、执行限制

- 两项任务都只生成新对比结果，不覆盖任何源文件；
- 不使用 truth/lie 标签参与对话恢复或功能判断；
- 不默认旧版或新版正确；
- 不把 v10 Session 更长或合并旧 Session 自动算作错误；
- 不把时间最近的问题自动算作真实 stimulus；
- 所有结论保留证据来源、时间戳、置信度和无法确认原因。
