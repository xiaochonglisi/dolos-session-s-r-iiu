# DOLOS Profile V1.2 标注准则

版本：V1.2-draft-2  
每条规则后标注来源编号，编号见 `01_references/REFERENCE_INDEX.md`。未标注来源的操作规则属于项目设计。

## A. 话语语义关系

### A.1 标注对象

对两个可识别的 situation 建立局部 drLink。situation 可由功能片段、话轮、或片段内小句实现。来源：R01, R02。

允许：

- 同一功能片段内部
- 跨功能片段
- 跨话轮
- 跨 clip，只要仍在同一 claim Session

不要求建立 Session 全局修辞树。来源：R01。

### A.2 通用判定

1. 先找显式连接词或替代词汇化。来源：R01, R04。
2. 无连接词时，只有在关系可稳定插入或由定义直接支持时才标隐式关系。
3. 不对称关系按语义角色分配 Arg1/Arg2，不按谁先说话。来源：R01。
4. 同一对论元若同时满足功能依赖和语义关系，两层分别保存。
5. 最近问题不是语义关系金标。若回答只是在履行 Answer，而没有额外 Cause/Elaboration 等证据，不自动补语义 drLink。

### A.3 各类别

#### Elaboration

- 定义：Arg1 与 Arg2 是同一 situation，Arg2 更具体。来源：R01。
- 适用：补充时间、地点、数量、过程细节，且没有改换事件。
- 排除：只是换一种说法 → Restatement；引入下一件不同的事 → Expansion。
- 正例：Arg1 “I have a three-part ritual.” Arg2 “First I have a cup of tea.”
- 反例：Arg1 “I bought the shorts.” Arg2 “Then I went on holiday.” 这是 Expansion 或 Asynchrony。
- 歧义：细节既可看作 Elaboration 也可看作 Expansion 时，若仍描述同一事件，取 Elaboration。

#### Cause

- 定义：Arg2 (Reason) 解释 Arg1 (Result)。来源：R01；角色方向亦见 R06 示例。
- 适用：because / that's why / 明确因果。
- 排除：目的关系用 Purpose；单纯时间先后用 Asynchrony。
- 正例：Arg1 “I still wear them.” Arg2 “because we have such a strong bond.”
- 反例：Arg1 “I wore them.” Arg2 “so that I wouldn't be cold.” 这是 Purpose。
- 歧义：`so` 可表结果、话语推进或口头禅。只有因果可恢复时标 Cause，否则不标或标低置信度。

#### Purpose

- 定义：Arg2 (Goal) 是 Arg1 (Enablement) 的目的。来源：R01。
- 适用：so that + 主语、in order to / to + 意图动词。
- 排除：已实现的原因用 Cause。`so that was 12 years` 中的 `so that` 是话语推进加复述，不是 Purpose。
- 正例：Arg1 “I called the school.” Arg2 “to ask them to keep the snake.”
- 反例：Arg1 “The snake calmed down.” Arg2 “because I sang to it.” 这是 Cause。

#### Exemplification

- 定义：Arg1 为集合，Arg2 为实例。来源：R01。
- 适用：for example / for instance / such as。
- 排除：仅列举下一项而无集合-实例关系时，不标 Exemplification。
- 正例：Arg1 “They offered themed funerals.” Arg2 “For example, one family wanted a cowboy funeral.”

#### Restatement

- 定义：同一 situation 的不同表述。来源：R01。
- 适用：in other words / that is / 明显同义改写。
- 排除：增加新细节 → Elaboration；否定并替换 → Correction，不标 Restatement。
- 正例：Arg1 “I got them when I was 18.” Arg2 “So I've had them 12 years.” 若后者只是换算同一事实，可标 Restatement 或 Elaboration；优先看是否增加新信息。若 12 years 是新计算出的细节，取 Elaboration。

#### Expansion

- 定义：Arg2 是与 Arg1 不同的 situation，并推进叙事或补充背景。来源：R01。
- 适用：同一说话人连续叙述下一事件。
- 排除：同一事件加细节 → Elaboration。
- 注意：ISO 指出 Expansion 常为隐式。自动层默认低置信度。

#### Contrast

- 定义：突出双方差异。来源：R01。
- 适用：but / however / whereas，且差异是语义核心。
- 排除：预期被取消时更接近 Concession；本轮 Concession 不在优先自动集，遇到时进入复核，不强制改标 Contrast。
- 正例：Arg1 “They've seen better days.” Arg2 “but I still wear them.”

#### Condition

- 定义：Arg2 (Antecedent) 实现后会导致 Arg1 (Consequent)。来源：R01。
- 适用：条件从句 if / unless / as long as。
- 排除：纯时间 when 从句不自动标 Condition。`know if` / `said if` / `what if` 属于嵌入问句，不标 Condition。
- 正例：Arg1 “I would want to dust with those.” Arg2 “if I was your girlfriend.”

### A.4 不自动强制覆盖的 ISO 关系

Manner, Concession, Negative condition, Exception, Similarity, Substitution, Conjunction, Disjunction, Synchrony, Asynchrony 仍属 ISO 核心集。本轮人工复核可以补标；自动层仅在连接词非常明确时给出低到中置信度候选。

## B. 问题信息需求

### B.1 判定范围

只根据问题文本和该问题之前的 Session 上下文。禁止用随后回答反推。来源：R09 Principle #4；任务要求。

标注单位：V1.1 stimulus 片段，以及试标/全量范围内的 Session 问题候选。程序性主持提示可标 procedural。

### B.2 类别

| 类别 | 定义 | 来源 | 典型形式 |
| --- | --- | --- | --- |
| person | 寻求人物身份或人物指称 | R08 HUMAN | who / which person |
| time | 寻求时间、时长、频率、日期 | R08 NUMERIC.date/period | when / how long / how often |
| place | 寻求地点 | R08 LOCATION | where |
| quantity | 寻求数量、数目、度量 | R08 NUMERIC；R10 | how many / how much |
| cause | 寻求导致某状态或事件的原因 | R08 reason；R10 Causal antecedent | why / how come / what caused |
| purpose | 寻求行为动机或目标 | R10 Goal orientation；R09 | why did you / what for |
| manner | 寻求方式、步骤、做法 | R08 manner；R10 Instrumental/procedural | how did you |
| evidence | 寻求证明、展示、依据或可核验材料 | 项目扩展 | prove / show me / demonstrate / what proof |
| verification | 寻求命题是否成立 | 项目扩展，参考 R10 Verification | yes/no 问句 |
| procedural | 节目流程或话轮管理提示 | 项目扩展 | read the card / shall we |
| other | 以上皆不能稳定判定 | 项目扩展 | 残差 |

### B.3 歧义规则

1. `why`：若问题针对已发生事件的起因，标 cause；若针对施事者为何采取行动，标 purpose。无法区分时标 ambiguous，并同时给出两个候选。
2. `how`：询问做法标 manner；询问如何导致结果且焦点是起因，标 cause。
3. `what`：看焦点名词。what year → time；what place → place；what person → person。
4. 选择问句若给出两个命题，标 verification，并在 notes 记录 choice。
5. 混合说话人字幕导致问题边界不清时，降低置信度并进入复核。
6. 不得因为回答里出现了年份，就把原本的 verification 改成 time。
7. `How do you know Shaylene?` 在本节目中通常询问相识关系，不自动标 evidence。
8. `how many years ago` 标 time，不标 quantity。
9. 无具体焦点的 `what` / `which` 问句标 other，不标 verification。`which village/town/city` 标 place。
10. `How do you know X?` 不自动标 manner 或 evidence，标 other，待人工判断是相识关系还是求证。

### B.4 正反例

- 正例：How long have you had them for? → time。前文已出现 shorts，只用于确认问题焦点，不用于改类。
- 正例：How many pairs would you say? → quantity。
- 正例：Why did you keep them? → purpose，若前文把 keep 作为有意行为。
- 反例：不能因为回答是 “when I was 18” 就把 “Do you still wear them?” 标成 time。该问句本身是 verification。

## C. 信息点与信息状态

### C.1 切分

信息点是目标人物在陈述或回答中给出的一个可独立核验的命题。来源：项目设计，参照 R01 以 situation 为语义对象。

切分依据：

1. V1.1 已切开的 response 功能片段；
2. 片段内明显的命题边界，如并列句、because 从句、数量/时间补语。

本轮不要求信息点级精确时间戳。可继承所属功能片段时间。

陈述场景与回答场景都要切分。opening claim 属于 statement；对问题的回应属于 answer。

### C.2 状态

| 状态 | 定义 | 来源 |
| --- | --- | --- |
| first_mention | 当前 Session 前文尚未给出该信息 | 项目扩展，近似 R12/R13 discourse-new |
| restatement | 同一信息再次表述，无实质新细节 | R01 Restatement |
| added_detail | 针对已出现信息补充细节 | R01 Elaboration |
| correction | 明确替换先前信息 | R05/R16 Correction |

### C.3 判定规则

1. 必须回看完整 Session 前文，不能只看当前 clip。
2. 代词回指已出现实体，但命题本身是新的，仍可标 first_mention 或 added_detail，视命题是否已出现而定。
3. 以 “No,” “I mean” 开头，或出现 “actually, it was” / “not X but Y” 时，优先考虑 correction。单独的 “actually” 或口头禅 “I mean” 不自动标 correction。
4. 同一 clip 内后一信息点相对前一信息点也可以发生 added_detail 或 restatement。
5. 无法判断是否已出现时，标 uncertain，不强制 first_mention。

### C.4 正反例

- 开场 “These are my favourite boxer shorts.” → first_mention，scene=statement。
- 后问 “How long have you had them for?” 后答 “when I was about 18” → added_detail，scene=answer。
- 若后文再说 “I've had them since I was 18.” → restatement。
- “No, I got them at 19.” → correction。

## D. 置信度

- high：显式证据充分，边界清楚，说话人可靠。
- medium：类别可判，但存在连接词歧义、字幕混合或上下文不足。
- low：隐式关系、问题边界不清、信息点是否已出现无法确认。

low 与 medium 中规则冲突的样本进入复核队列。

## E. 人工复核

复核时只改 V1.2 新层，不回写 V1.1 原文件。每条修订记录原值、新值、理由和依据条款。
