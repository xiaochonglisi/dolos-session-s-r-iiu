# V1.2 字段与来源追溯矩阵

| 字段/类别 | 采用方式 | 来源 | 说明 |
| --- | --- | --- | --- |
| drLink 结构 | 直接采用 | R06 ISO 24617-2:2020 论文 §6.2.2；R07 DIT++ 5.2 | 保存 arg1, arg2, rel, argRole, evidence, confidence |
| Cause / Condition / Purpose / Contrast / Exemplification / Elaboration / Restatement / Expansion | 直接采用定义 | R01 ISO 24617-8 | 角色方向按正式标准文本 |
| Evaluation | 不纳入本轮强制集 | R07 DIT++ 增补 | 不是 ISO 24617-8 核心 18/20 类 |
| Functional dependence | 沿用 V1.1 | R05 / R16 | 不在 V1.2 重标为语义关系金标 |
| person | 调整采用 | R08 HUMAN.individual | 映射到 DOLOS 子集 |
| time | 调整采用 | R08 NUMERIC.date/period | 含 when / how long |
| place | 调整采用 | R08 LOCATION | where |
| quantity | 调整采用 | R08 NUMERIC；R10 Quantification | how many / how much |
| cause | 调整采用 | R08 DESCRIPTION.reason；R10 Causal antecedent；R09 Causal Antecedent | why / how come |
| manner | 调整采用 | R08 DESCRIPTION.manner；R10 Instrumental/procedural | how |
| purpose | 调整采用 | R10 Goal orientation；R09 Goal Orientation | 不是 Li & Roth 原类 |
| evidence | 项目扩展 | 任务要求；无直接标准类 | 要求证明、展示、依据 |
| verification | 项目扩展 | R10 Verification；ISO PropositionalQuestion | 覆盖 yes/no |
| other | 项目扩展 | 残差类 | 无法稳定归入上述类别 |
| 信息点切分 | 项目扩展 | R01 situation 论元；R16 功能片段 | 不要求精确时间戳 |
| first_mention | 项目扩展 | 近似 R12/R13 discourse-new | 不等于 Nissim new |
| restatement | 调整采用 | R01 Restatement | 同一信息再次表述 |
| added_detail | 调整采用 | R01 Elaboration | 同一信息增加细节 |
| correction | 调整采用 | R05/R16 Correction | 以新信息替换先前信息 |
| 置信度与复核队列 | 项目扩展 | R16 V1.1 方法 | 自动层不是金标 |
