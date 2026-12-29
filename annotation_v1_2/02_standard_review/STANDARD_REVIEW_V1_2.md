# DOLOS Profile V1.2 标准调研与选用依据

版本：V1.2-draft-review-1  
日期：2026-12-29  
对应索引：`01_references/REFERENCE_INDEX.md`

## 1. 调研范围

本轮只深化三类增量标注，不重做 V1.1 对话行为：

1. 话语语义关系 drLink
2. 问题信息需求
3. 信息点切分及信息状态

每项都先查国际标准、正式论文、公开数据集和标注手册，再决定采用、调整或扩展。

## 2. 话语语义关系

### 2.1 候选体系比较

| 体系 | 类型 | 结构 | 论元标记 | 是否采用 |
| --- | --- | --- | --- | --- |
| ISO 24617-8:2016 DR-core | 国际标准 | 局部二元关系，不建全局树 | 语义角色 Arg1/Arg2 | 主标准 |
| ISO 24617-2:2020 | 国际标准 | drLink + argRole + relDomain | 角色由 plug-in 给出 | 表示框架 |
| DIT++ 5.2 | 原作者公开体系 | drLink plug-in，DR-core + Evaluation | 角色表与 ISO 正式文本存在方向差异 | 参考，不覆盖 ISO 角色方向 |
| PDTB-3 | 公开数据集与手册 | Explicit/Implicit/AltLex | 线性/句法 Arg1/Arg2 | 对照实现与连接词证据 |
| RST | 理论与树库 | 全局核-卫星树 | 核/卫星 | 不采用全局树 |

### 2.2 选用结论

- 关系定义采用 ISO 24617-8 的局部语义关系。
- 数据结构采用 ISO 24617-2:2020 / DIT++ 的 drLink，保存两个对象 ID、关系类型、论元角色、证据和置信度。
- 优先覆盖：Elaboration, Cause, Purpose, Exemplification, Restatement, Expansion, Contrast, Condition。
- 其余 ISO 核心关系保留为可标注扩展，不作为本轮自动预标注的强制覆盖目标。
- Functional dependence 继续使用 V1.1 已有层，不把最近问题自动当成语义关系金标。

### 2.3 必须记录的来源差异

1. ISO 24617-8 正式文本：Cause 中 Arg2 = Reason，Arg1 = Result。
2. LREC 2020 示例同样把 cause 的 arg1 标为 result、arg2 标为 reason。
3. DIT++ 5.2 Table 2 把 Cause 的 first argument 标为 reason。
4. Bunt & Prasad 作者稿 ISA-12 Table 1 的部分 Arg1/Arg2 方向也与正式标准文本不一致。

DOLOS 采用 ISO 24617-8 正式定义和 ISO 24617-2 论文示例的角色方向。DIT++ 与作者稿只作为对照，不表述为“标准规定了相反顺序”。

### 2.4 对 DOLOS 的适用性与限制

适用：WILTY 问答中大量出现原因、目的、举例、补充细节、改口重述和转折。  
限制：字幕常混合说话人；隐式关系依赖推断；ISO 不要求建立整场 Session 的修辞树。自动层因此把隐式关系标为低置信度并进入复核。

## 3. 问题信息需求

### 3.1 候选体系比较

| 体系 | 分类依据 | 与任务要求的对应 | 是否整套采用 |
| --- | --- | --- | --- |
| Li & Roth 2002 | 答案语义类型，6 粗类 / 50 细类 | person, time, place, quantity, cause, manner | 不整套采用 |
| Lehnert 1977/1978 | 概念问题类型 | cause vs purpose vs manner | 采用区分原则 |
| Graesser & Person 1994 | 所寻求信息内容 | cause, purpose, manner, quantity | 采用内容定义 |
| ISO 24617-2 问题功能 | Set/Propositional/Check/Choice | 问句形式，不是信息需求 | 保留为 V1.1 层，不替代信息需求 |

### 3.2 选用结论

任务要求区分 person, time, place, quantity, cause, purpose, manner, evidence。  
成熟体系中没有一套标签与这 8 类完全重合，因此：

- person/time/place/quantity/cause/manner：分别追溯到 Li & Roth 与 Graesser/Lehnert；
- purpose：Li & Roth 无独立 purpose 类，采用 Graesser Goal orientation 与 Lehnert Goal Orientation；
- evidence：上述体系均无直接对应类，定为项目扩展；
- verification、procedural、other：项目为覆盖 yes/no 与无法归入 8 类的问句而增设，不写成原标准类别。

判定只根据问题本身及其前文，不根据随后回答反推问题需求。这与 Lehnert “Context Affects Conceptual Categorization” 一致。

## 4. 信息点与信息状态

### 4.1 候选体系比较

| 体系 | 标注对象 | 状态值 | 是否直接采用 |
| --- | --- | --- | --- |
| Prince 1981/1992 | 实体 givenness | hearer/discourse old-new, inferrable | 理论参考 |
| Nissim et al. Switchboard | NP | old / mediated / new | 不直接采用 |
| ISO 24617-9 RAF | 指称与共指链接 | 实体与链接结构 | 后续可选，本轮不执行 NP 共指 |
| ISO 24617-8 Elaboration / Restatement | 命题/情境关系 | 关系类型 | 作为信息点状态的关系依据 |

### 4.2 选用结论

任务要求的信息状态是 first mention, restatement, added detail, correction。这是命题/信息点级组织，不是 Nissim 的 NP old/mediated/new。

因此：

- 信息点切分是项目设计，依据 ISO 24617-8 以 situation 为关系论元的做法，以及 V1.1 功能片段；
- restatement 追溯到 ISO Restatement；
- added detail 追溯到 ISO Elaboration；
- correction 追溯到 ISO 24617-2 Correction 对话行为，并作为信息点状态扩展；
- first mention 是项目状态，近似 discourse-new，但不等于 Nissim `new`。

本轮不要求精确到信息点时间戳。陈述场景与回答场景都保留。

## 5. 禁止事项

- 不把项目扩展写成 ISO 或 Li & Roth 原类别。
- 不用 truth/lie、MUMIN、旧 IIU 生成新标注。
- 不把最近问题默认当作金标准刺激。
- 不因 Session 合并或变长而自动记为对话行为错误。
