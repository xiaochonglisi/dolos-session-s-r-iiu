# V1.2 试标记录

## 样本

| Session | 代表性 |
| --- | --- |
| CLAIM_SESS_0001 | Home Truths 开场陈述 + 连续追问 |
| CLAIM_SESS_0002 | 同一主张涉及多人 |
| CLAIM_SESS_0003 | This is My 多人交互 |
| CLAIM_SESS_0004 | Quick-Fire |
| CLAIM_SESS_0005 | 开场后细节展开 |
| CLAIM_SESS_0007 | 叙事型回答 |
| CLAIM_SESS_0030 | Quick-Fire，邻近正式层边界修订 |
| PARTIAL_CLAIM_SESS_0001 | 开场缺失的部分 Session |

## 试标轮次

1. auto_v1：发现 Purpose / Condition / 问题边界 / 信息点状态误伤，见版本历史。
2. auto_v2：按试标问题修订规则后重跑。

## 修订后仍保留的限制

- 本试标样本未出现显式 Exemplification / Restatement / Purpose drLink。全库其他 Session 存在 `for example`、`in order to` 等线索，覆盖不足主要来自样本，而不是类别删除。
- 信息状态在试标中未出现 restatement / correction。自动规则仍保留这两类，全量后再检查。
- 隐式 Expansion / Elaboration 一律 low，必须复核。
- 无独立双人一致性实验。当前一致性检查是规则复查，不是人工 IAA。
