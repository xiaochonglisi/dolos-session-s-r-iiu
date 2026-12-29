# DOLOS ISO 24617 标注审计 V2

版本：V1.2 auto_v2  
日期：2026-12-29  
性质：自动预标注质量审计。不是人工金标验收。

## 1. 冻结决定

准则文本冻结为 Profile V1.2。  
全量自动预标注已执行，因为试标后的显式规则可复现，且全量结果覆盖了任务要求的问题信息需求八类和信息点四状态。  
最终金标不发布。人工修订层仍为空。

## 2. 试标结果

试标 Session 见 `05_pilot_annotation/PILOT_NOTES.md`。

修订后试标规模：

- drLink：15
- 问题信息需求：220
- 信息点：67

试标中已纠正的错误包括：`so that was` 误标 Purpose、嵌入 `if` 误标 Condition、回答误标为问题、`how do you know` 误标 manner/evidence。

试标样本未覆盖 Purpose / Exemplification / Restatement drLink，也未覆盖 restatement / correction 信息状态。这些类别保留在准则中，由全量结果检查。

## 3. 全量自动预标注

| 层 | 数量 |
| --- | --- |
| drLink | 1,479 |
| 问题信息需求 | 8,527 |
| 信息点 | 3,416 |
| 异常 | 8 个无 response 片段的锚点 |

### 3.1 关系分布

- contrast 449
- cause 421
- expansion 293
- condition 171
- elaboration 111
- purpose 25
- exemplification 9
- restatement 0

显式 1,075，隐式 404。跨话轮 658。  
置信度：high 481 / medium 569 / low 429。  
复核比例：67.5%。

Restatement 关系在自动层未出现，因为显式线索如 `in other words` 在当前切分中很少形成稳定论元对。该类仍保留给人工复核，不从准则中删除。

### 3.2 问题信息需求分布

- verification 3,322
- other 3,071
- time 464
- manner 413
- place 365
- cause 325
- person 294
- quantity 152
- purpose 92
- evidence 16
- procedural 13

任务要求的 8 类均出现。`other` 和 `verification` 占比较高，符合 WILTY 中大量 yes/no 与 what 问句的分布，但仍需人工抽检。

### 3.3 信息点分布

- first_mention 2,448
- added_detail 816
- correction 76
- restatement 21
- uncertain 55
- statement 821 / answer 2,595

信息点全部进入复核，因为当前状态判定仍是规则近似，不是人工确认。

## 4. 仍需人工处理的问题

1. 隐式 Expansion / Elaboration 只能作为低置信度候选。
2. Contrast 由 `but` 触发，可能把话语标记误当成语义对比。
3. Condition 的相邻话轮配对有时把原因句和 if 从句配在一起，角色虽按 ISO 调整，论元边界仍需复核。
4. `other` 问题类过大。
5. correction / restatement 仍可能漏标或误标。
6. 8 个锚点没有 V1.1 response 片段。
7. 未做双人独立一致性实验。

## 5. 不可当作金标的原因

自动层没有人工逐条确认。V1.1 原标注、v10 Session、旧 IIU 均未被本轮覆盖。正式论文若使用 V1.2，应写明这是 ISO/DIT++ 启发下的自动预标注，并报告复核比例与已知误差类型。
