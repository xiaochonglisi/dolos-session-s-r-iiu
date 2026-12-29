# DOLOS Profile V1.2 字段字典

## 1. drLink 表 `DOLOS_ISO_drlinks_v1_2.csv`

| 字段 | 含义 |
| --- | --- |
| link_id | 关系唯一 ID |
| claim_session_id | v10 Session |
| anchor_id | 相关 DOLOS 锚点，可空 |
| clip_id | 相关 clip，可空 |
| arg1_id / arg2_id | 论元对象 ID |
| arg1_text / arg2_text | 论元文本 |
| relation_type | ISO 关系名，小写存储 |
| arg1_role / arg2_role | ISO 语义角色 |
| rel_domain | semantic / pragmatic / unspecified |
| realization | explicit / implicit / altlex |
| connective_or_cue | 连接词或判定线索 |
| evidence | 判定依据 |
| confidence | high / medium / low |
| cross_segment | yes / no |
| cross_turn | yes / no |
| review_required | yes / no |
| annotation_version | 版本号 |
| source_rule | 准则条款号 |

## 2. 问题信息需求表 `DOLOS_ISO_question_needs_v1_2.csv`

| 字段 | 含义 |
| --- | --- |
| question_id | 问题唯一 ID |
| claim_session_id | Session |
| unit_id | V1.1 片段或 Session 话轮 ID |
| anchor_id | 若该问题是某 clip 的 stimulus |
| question_text | 问题文本 |
| prior_context | 用于判定的前文摘录 |
| information_need | 主类 |
| secondary_need | 歧义时的次类 |
| iso_question_function | V1.1 对话行为功能，若有 |
| judgment_basis | question_only / question_plus_prior_context |
| confidence | high / medium / low |
| review_required | yes / no |
| evidence | 判定依据 |
| annotation_version | 版本号 |

## 3. 信息点表 `DOLOS_ISO_information_points_v1_2.csv`

| 字段 | 含义 |
| --- | --- |
| point_id | 信息点 ID |
| claim_session_id | Session |
| anchor_id | clip 锚点 |
| clip_id | clip |
| scene_type | statement / answer |
| unit_id | 来源功能片段 |
| point_index | 片段内序号 |
| point_text | 信息点文本 |
| information_status | first_mention / restatement / added_detail / correction / uncertain |
| antecedent_point_id | 所承接的先前信息点，可空 |
| evidence | 判定依据 |
| confidence | high / medium / low |
| review_required | yes / no |
| annotation_version | 版本号 |

## 4. 版本字段

所有 V1.2 表使用 `DOLOS_ISO24617_PROFILE_v1.2_auto_v1` 或后续冻结版本号。不得覆盖 `*_v1.csv`。
