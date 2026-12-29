# DOLOS ISO 24617-2 / DIT++ 标注 Profile V1.1

完整的输入优先级、分段、刺激恢复、功能判定、置信度和复核流程见 `DOLOS_ISO24617_ANNOTATION_METHOD_v1.md`。后续标注和修订应以该方法档案为操作依据。

## 1. 定位

本 Profile 采用 ISO 24617-2:2020 / DiAML 的基本对象结构，以 DOLOS clip 为锚点，以 v10 claim Session 为上下文。它不是把每个 clip 压缩成一对字符串，而是分别保存：

1. functional segment：具有交互功能的文本和时间片段；
2. dialogue act：片段的 sender、addressee、dimension、communicative function 和 qualifier；
3. dependence link：响应行为与一个或多个前序行为之间的 functional 或 feedback dependence；
4. clip anchor：DOLOS clip 与目标人物 response segments 的对应关系。

本轮不使用 truth/lie 标签，不使用旧 IIU 或 S–R 标签作为自动标注答案。

## 2. ISO 对象在本项目中的表示

### Functional segment

每个功能片段具有唯一 `unit_id`，保存时间、speaker、addressee、文本、来源和分段置信度。同一个原始字幕 turn 可以拆成多个片段；同一个片段也可以承载不同维度的多个 dialogue acts。

### Dialogue act

每个 `dialogue_act_id` 指向一个 `unit_id`，至少包含：

- sender 和 addressee：保存在 functional segment；
- dimension；
- communicative function；
- certainty、conditionality、sentiment 等可选 qualifier；
- annotation confidence 和 evidence basis。

### Dependence

- `functionalDependence` 用于 Answer、Confirm、Disconfirm 等响应型行为与其前序问题之间的依赖；
- `feedbackDependence` 用于反馈行为与其处理对象之间的依赖；
- 一个响应可以连接一个或多个 antecedent，数据结构不限制为单个 ID。

## 3. 维度范围

ISO/DIT++ 是多维体系。完整体系包含 Task、Auto-Feedback、Allo-Feedback、Turn Management、Time Management、Contact Management、Own Communication Management、Partner Communication Management、Discourse Structuring 和 Social Obligations Management 等维度。

DOLOS 本轮的主要标注目标是 Task 维度的信息传递行为，同时保留下列在 clip 中较常见的多维候选：

- Auto-Feedback：如无法找到问题答案时的 ExecNegativeAutoFeedback；
- Time Management：如 `well`、`um`、`let me see` 表达的 Stalling；
- Own Communication Management：如显式 SelfCorrection。

Turn Management 等高度依赖声学、重叠和停顿证据的维度不根据纯文本批量确定，应在人工或音视频复核时补充。

## 4. Task 功能集

信息寻求：

- Question：能够确定是信息请求，但不足以细分；
- SetQuestion：要求从开放集合中提供值，通常是 WH 问题；
- PropositionalQuestion：询问命题是否成立；
- CheckQuestion：提问者带有命题为真的预期；
- ChoiceQuestion：在显式候选项中选择。

信息提供：

- Inform：主动提供信息；
- Answer：为满足前序信息请求而提供信息；
- Confirm / Disconfirm：对命题问题给出肯定或否定回应；
- Agreement / Disagreement：接受或拒绝对方表达的观点；
- Correction：以新信息替代被认为错误的信息。

行动讨论功能只在明确涉及行动请求时使用 Request、AcceptRequest、DeclineRequest 或 AddressRequest。

## 5. Qualifier

`certainty` 只在话语明确表达 certain 或 uncertain 时赋值。普通陈述保持空值。汇总表中显示的 `unmarked` 只是数据库展示编码，表示 ISO 属性未出现，不是新的 ISO qualifier。

## 6. Stimulus 状态

- `identified`：找到明确的前序刺激；
- `no_applicable_external_stimulus`：主动主张，没有需要构造的外部刺激；
- `unknown_unrecoverable`：应有前序刺激，但当前 v10 或文本无法恢复；
- `ambiguous_multiple_candidates`：存在多个相近候选，无法自动决定真实依赖。

## 7. 自动标注与人工标注边界

自动标注根据 v10 定时 Session、目标人物、字幕问句形态和局部语义规则生成。它是可审计 baseline，不是金标。以下情况必须进入复核队列：

- clip 未映射到 v10 claim Session；
- 只能使用未分说话人的 clip 转录；
- 一个字幕 turn 混合多个说话人的问答；
- 有多个相近 stimulus 候选；
- 预期存在问题但无法恢复；
- 检出多维 feedback 或 self-correction 候选；
- 功能分类置信度为 low。

人工修改只能写入新的 review/correction 层，不覆盖 v10 Session 或原始 DOLOS 数据。

## 8. 主要参考

- ISO 24617-2:2020: https://www.iso.org/standard/76443.html
- DIT++ Release 5.2 taxonomy and DiAML: https://dit.uvt.nl/
