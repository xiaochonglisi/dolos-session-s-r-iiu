# DOLOS ISO 24617 Profile V1.2

状态：准则已冻结为 Profile V1.2。自动预标注版本为 auto_v2。版本变化见 `08_version_history/`。  
基线：V1.1 功能片段、对话行为、functional/feedback dependence、clip anchor 全部保留，本 Profile 只增加三层。

## 1. 定位

V1.2 是 V1.1 的增量扩展，不是替换。输入仍是 v10 claim Session 与 V1.1 自动标注。输出新增：

1. discourse semantic drLink
2. question information need
3. information point and information status

本轮自动结果是预标注，不是金标。不使用 truth/lie、MUMIN、旧 IIU 或旧 S–R 生成标签。

## 2. 原标准直接采用

### 2.1 drLink 对象

直接采用 ISO 24617-2:2020 论文所述结构：两个论元、关系名、argRole、可选 relDomain。  
来源：R06 §6.2.2 示例 (10)；R07 DIT++ 5.2。

每条 drLink 至少保存：

- arg1_id, arg2_id
- relation_type
- arg1_role, arg2_role
- realization: explicit / implicit / altlex
- evidence
- confidence
- 是否跨片段、是否跨话轮

### 2.2 优先关系定义

定义与角色按 ISO 24617-8 正式文本，不按 DIT++ Table 2 的相反顺序。

| 关系 | 对称性 | Arg1 角色 | Arg2 角色 | 定义摘要 |
| --- | --- | --- | --- | --- |
| Cause | 非对称 | Result | Reason | Arg2 解释 Arg1 为何发生或成立 |
| Condition | 非对称 | Consequent | Antecedent | Arg2 是未实现情境，实现后会导致 Arg1 |
| Purpose | 非对称 | Enablement | Goal | Arg2 是 Arg1 的目标或目的 |
| Contrast | 对称 | Arg1 | Arg2 | 突出双方差异 |
| Exemplification | 非对称 | Set | Instance | Arg2 是 Arg1 所述集合中的一例 |
| Elaboration | 非对称 | Broad | Specific | 同一 situation，Arg2 更具体 |
| Restatement | 对称 | Arg1 | Arg2 | 同一 situation，不同视角 |
| Expansion | 非对称 | Narrative | Expander | 不同 situation，Arg2 推进叙事或补充背景 |

## 3. 根据 DOLOS 调整的类别

- 问题信息需求不采用 Li & Roth 全部 50 类，只保留与任务对应的子集，并补 purpose。
- 信息状态不采用 Nissim NP 级 old/mediated/new，而采用信息点级四状态。
- 关系实现允许跨 V1.1 功能片段和跨 Session 话轮，因为 WILTY 的原因、补充和纠正经常跨 clip。

## 4. 项目扩展

- evidence, verification, procedural, other：问题信息需求扩展类。
- information point：从回答或陈述中切出的命题单位。
- first_mention：该信息点在当前 Session 前文中尚未出现。
- confidence / review_required：沿用 V1.1 自动预标注管理字段。

## 5. 与 V1.1 的关系

- V1.1 的 Question / SetQuestion / Answer / Inform 等保持不变。
- 信息需求是问题的内容层，不替换对话行为功能。
- functional dependence 继续表示“回答依赖哪个问题”；drLink 表示内容之间的语义关系。二者可以同时存在。
