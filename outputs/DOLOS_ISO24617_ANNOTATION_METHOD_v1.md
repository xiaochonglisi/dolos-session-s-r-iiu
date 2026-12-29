# DOLOS ISO 24617-2 情境标注方法档案 V1

## 1. 方法定位

本方法用于以 DOLOS clip 为锚点、以 v10 claim Session 为历史上下文，对目标人物接收到的刺激和目标人物在 clip 内的表达进行 ISO 24617-2 / DIT++ 兼容标注。

本版本属于自动预标注与人工复核结合的方法，不把自动结果称为人工金标。旧 IIU、旧 S–R 和 truth/lie 标签不作为新标注答案。

## 2. 标准依据

- ISO 24617-2:2020：对话行为标注框架、维度、交互功能、限定符和行为间关系；
- DIT++ Release 5.2：ISO 第二版相关功能定义、层级、DiAML 数据结构和公开实例；
- DOLOS V1.1 Profile：本项目从完整体系中选择的 coherent subset 及扩展字段。

参考地址：

- https://www.iso.org/standard/76443.html
- https://dit.uvt.nl/

## 3. 输入数据及优先级

### 3.1 主输入

1. `DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv`
   - Clip、目标人物、时间、v10 Session、主张人物和队伍关系。
2. `DOLOS_claim_session_turns_v10_team_qa_enriched.csv`
   - v10 Session 内完整定时对话、说话人证据和 Clip 重叠关系。
3. DOLOS clip Whisper 转录
   - 当 v10 没有恢复目标人物文本时作为补充，不优先于已分说话人的完整节目字幕。

### 3.2 证据优先级

1. 明确姓名的节目 transcript 或 Wiki 逐轮对话；
2. v10 中具有明确说话人证据的完整节目字幕；
3. v10 队伍方向、主张人物及 Clip 重叠证据；
4. Clip Whisper 文本；
5. 无姓名或混合说话人的字幕文本。

不同来源冲突时保留冲突和置信度，不按来源数量多数表决。

## 4. 标注对象

### 4.1 Clip anchor

每个 `anchor_id` 对应 Dolos.xlsx 中的一条样本记录。`clip_id` 可能重复，因此数据主键使用 `anchor_id`，不用 `clip_id` 单独充当主键。

### 4.2 Functional segment

具有一个或多个独立交互功能的最小可解释文本片段。保存：

- `unit_id`
- Clip 与 Session ID
- `unit_role`：stimulus 或 response
- 开始、结束时间
- speaker、addressee
- 原文
- 来源和分段置信度

一个字幕 turn 可以拆成多个 functional segments。例如：

```text
- 你在哪里养的？ - 在伦敦。
```

拆为一个 stimulus unit 和一个 response unit。

### 4.3 Dialogue act

每个 dialogue act 指向一个 functional segment，并保存：

- `dimension`
- `communicative_function`
- `certainty`
- `conditionality`
- `sentiment`
- 标注置信度及依据

同一个 functional segment 可以在不同维度产生多个 dialogue acts。

### 4.4 Dependence link

- `functionalDependence`：Answer、Confirm、Disconfirm 等响应行为到其前序问题；
- `feedbackDependence`：反馈行为到被处理的前序行为或片段。

一个响应允许依赖一个或多个 antecedents。数据结构不得限制为单一前序 ID。

## 5. Clip 文本恢复方法

1. 在 v10 Session 中找到 `overlapping_clip_ids` 包含当前 `clip_id` 的 turns。
2. 根据目标人物姓名、v10 speaker、原 speaker 及角色证据筛选目标人物表达。
3. 对以连字符混合多名说话人的字幕进行功能片段拆分。
4. 问句片段优先作为外部 stimulus 候选，非问句片段优先作为目标 response 候选。
5. 如果 v10 无目标人物文本，才使用 clip Whisper 文本作为 fallback，并降低置信度。
6. 无法恢复文本时保留空值并进入复核队列，不使用旧 IIU 文本自动补齐。

## 6. Stimulus 恢复方法

### 6.1 主动主张

当目标人物正在主动陈述本轮主张，且没有功能上依赖的前序信息请求时：

```text
stimulus_status = no_applicable_external_stimulus
response_function = Inform
```

不得为形成 S–R 对而虚构问题。

### 6.2 回答或回应

1. 从目标 response 开始时间向前检查同一 v10 Session；
2. 优先选择非目标人物说出的、语义上能够约束当前 response 的问题；
3. 时间最近只作为候选排序，不等于功能依赖成立；
4. 同一混合字幕中的前置问句可以成为 stimulus；
5. 五秒范围内存在多个合理问题时标记为 `ambiguous_multiple_candidates`；
6. 预期存在问题但无法找到时标记为 `unknown_unrecoverable`。

### 6.3 Stimulus status

- `identified`
- `no_applicable_external_stimulus`
- `unknown_unrecoverable`
- `ambiguous_multiple_candidates`

## 7. Task 功能判定

### 7.1 信息寻求

- `Question`：确定是信息请求，但证据不足以细分；
- `SetQuestion`：要求提供开放集合中的值，典型形式为 WH 问题；
- `PropositionalQuestion`：询问一个命题是否成立；
- `CheckQuestion`：PropositionalQuestion 的子类，提问者预期命题为真；
- `ChoiceQuestion`：要求在明确给出的候选项中选择。

不能只根据问号分类。节目名称或引语内部的问号不使整个片段成为问题；`when I was 18` 等回答片段也不能因为以 WH 词开头而自动标为问题。

### 7.2 信息提供

- `Inform`：主动提供信息或陈述主张；
- `Answer`：提供前序问题所请求的信息；
- `Confirm`：对命题问题作肯定回应；
- `Disconfirm`：对命题问题作否定回应；
- `Agreement`：接受对方的观点或判断；
- `Disagreement`：拒绝对方的观点或判断；
- `Correction`：以新信息替代目标人物认为错误的信息。

普通 `yes/no` 只有在能确定其 antecedent 为命题问题时，才标 Confirm/Disconfirm。否则使用上位标签并降低置信度。

### 7.3 复合表达

复合表达应拆分或允许多行为：

```text
不，是在巴黎。
```

可以拆为：

- `不`：Disconfirm
- `是在巴黎`：Correction 或 Answer，取决于前序问题和语义关系

## 8. 其他维度

当前自动层仅产生少量可由文本明确提示的多维候选：

- AutoFeedback / `ExecNegativeAutoFeedback`：如明确表示不知道或无法回忆答案；
- TimeManagement / `Stalling`：如 `well`、`um`、`let me see`；
- OwnCommunicationManagement / `SelfCorrection`：如明确的 `I mean`、`sorry, not...` 自我修正。

Turn Management、Contact Management、AlloFeedback 等高度依赖语音、停顿、重叠和非语言证据的维度，不根据纯文本批量确定。

## 9. Certainty

- `uncertain`：明确出现 maybe、probably、I think、I suppose、not sure、might 等不确定表达；
- `certain`：明确出现 definitely、certainly、absolutely、for sure 等确定表达；
- 空值：没有显式确定性限定符。

汇总表中的 `unmarked` 只是空 qualifier 的展示编码，不是 ISO 新标签。普通陈述不能默认标为 certain。

## 10. 置信度与复核

### High

- v10 Session 和说话人映射明确；
- response 文本可从目标人物定时 turn 恢复；
- stimulus 唯一且功能关系明确，或属于明确主动主张；
- 不存在已知混合字幕或角色冲突。

### Medium

- 文本基本可恢复，但存在混合字幕拆分、多问题候选、v10 角色重新解释或多维功能候选。

### Low

- Clip 未映射到 v10 Session；
- 只能使用未分说话人的 clip Whisper 文本；
- 应存在 stimulus 但无法恢复；
- response 文本缺失或功能证据不足。

Medium 和 Low 进入人工复核。High 仍是自动预标注，应进行抽样审计后才能升级为人工确认数据。

## 11. 人工复核顺序

1. 首先确认 response 文本和目标说话人；
2. 再确认 functional segmentation；
3. 确认 stimulus 是否实际被目标人物接收；
4. 确认 stimulus function；
5. 确认 response function 和 qualifier；
6. 最后建立或修改 dependence links；
7. 无法确认时保留 unresolved，不强行形成 S–R。

人工修订写入独立 review/correction 层，不直接覆盖 v10、原始 DOLOS 或自动输出。

## 12. 禁止使用的推断

- 不使用 truth/lie 标签推断功能、刺激或依赖；
- 不使用 MUMIN 行为、表情、真假或欺骗信息；
- 不推断人物真实情绪、心理压力或欺骗动机；
- 不把旧 IIU、旧 S–R 当作新标注答案；
- 不把时间最近的问题自动视为真实 stimulus；
- 不因为一个人是 clip 主角，就把 Session 内所有话语归给该人物。

## 13. 当前自动版本和复现入口

自动版本：`DOLOS_ISO24617_2_PROFILE_v1.1_auto_v1`

生成脚本：

```text
scripts/build_iso24617_clip_annotations_v1.py
```

运行脚本会重新生成：

- `DOLOS_ISO_clip_annotations_v1.csv`
- `DOLOS_ISO_functional_segments_v1.csv`
- `DOLOS_ISO_dialogue_acts_v1.csv`
- `DOLOS_ISO_dependence_links_v1.csv`
- `DOLOS_ISO_review_queue_v1.csv`
- `work/iso24617_clip_annotation_checkpoint_v1.json`

所有规则修订必须同时更新本方法档案、Profile 版本号、生成脚本和 checkpoint，避免结果与方法失配。

## 14. 当前结果状态

当前版本是可复现的 ISO/DIT++ 兼容自动预标注，不是人工金标。只有经过人工复核并记录证据、复核者、时间和修改理由的记录，才能进入正式发布层。
