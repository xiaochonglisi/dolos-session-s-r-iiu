# DOLOS ISO 24617 情境标注方法档案 V2

对应 Profile：V1.2  
基线方法：`outputs/DOLOS_ISO24617_ANNOTATION_METHOD_v1.md`  
本文件描述从原始 Session 到 V1.2 三层增量标注的完整过程。V1.1 原文件不被覆盖。

## 1. 数据读取

主输入：

1. `outputs/DOLOS_claim_sessions_v10_team_qa_enriched.csv`
2. `outputs/DOLOS_claim_session_turns_v10_team_qa_enriched.csv`
3. `outputs/DOLOS_ISO_clip_annotations_v1.csv`
4. `outputs/DOLOS_ISO_functional_segments_v1.csv`
5. `outputs/DOLOS_ISO_dialogue_acts_v1.csv`
6. `outputs/DOLOS_ISO_dependence_links_v1.csv`

只读。不读取 truth/lie、IIU、MUMIN、S–R 作为标注答案。

主键：clip 层使用 `anchor_id`。`clip_id` 存在重复值 `YW_WILTY_EP46_truth1`，不得单独作为唯一键。

## 2. 片段切分

- 对话行为层继续使用 V1.1 functional segments。
- drLink 论元可以是功能片段、Session 话轮，或片段内按连接词切开的小句。
- 信息点优先沿用 response 功能片段，再按命题边界细分。
- 本轮不要求信息点精确时间戳。

## 3. 上下文恢复

对每个 clip / 问题 / 信息点：

1. 定位 `claim_session_id`
2. 读取该 Session 全部定时话轮
3. 只使用当前目标之前的话轮作为前文
4. 若 V1.1 stimulus_status 为 `ambiguous_multiple_candidates` 或 `unknown_unrecoverable`，保留该状态，不把最近问题升格为金标

## 4. 关系建立

候选对：

1. 同一 clip 内相邻 response 片段
2. 同一说话人在 Session 中的相邻叙事话轮
3. 片段内显式连接词两侧的小句
4. 开场主张内部相邻话轮

不自动把 stimulus 与 response 建成 Cause/Elaboration，除非存在独立语义证据。问答依赖继续由 V1.1 functional dependence 承担。

## 5. 类别判定

按 `03_annotation_guidelines/DOLOS_V1_2_ANNOTATION_GUIDELINES.md`：

- 显式连接词优先
- 不对称关系按 ISO 语义角色
- 问题信息需求只看问题与前文
- 信息状态回看完整 Session 前文

## 6. 置信度计算

- high：显式、单一线索、边界清楚
- medium：可判但有歧义或字幕混合
- low：隐式推断、边界不清、状态无法确认

降级条件：混合说话人字幕、空文本、时间反转、V1.1 已要求复核、问题多候选。

## 7. 异常处理

| 异常 | 处理 |
| --- | --- |
| 空文本 | 跳过该单位，写入 exception log |
| Session 缺失 | 记录并跳过该 clip 的跨话轮恢复 |
| 未映射 clip | 仍可用 V1.1 片段做 clip 内标注，跨 Session 恢复标 unknown |
| 重复 clip_id | 一律用 anchor_id |
| 时间反转 | 保留原时间，标记 review |
| 连接词多义 | 不强制单类，medium/low + review |

## 8. 人工复核

复核队列来自 `review_required=yes`。  
人工修订写入 `06_annotations/human_revision/`，不覆盖自动预标注。  
最终层只在复核完成后生成。若尚未人工复核，最终层不得称为金标。

## 9. 执行顺序

1. 试标代表性 Session
2. 质量审计并修订准则
3. 冻结准则
4. 仅在试标支持时全量运行
5. 分层存档

## 10. 命令

试标：

```text
python annotation_v1_2/04_processing_pipeline/annotate_dolos_profile_v1_2.py --mode pilot
```

全量：

```text
python annotation_v1_2/04_processing_pipeline/annotate_dolos_profile_v1_2.py --mode full
```

审计：

```text
python annotation_v1_2/04_processing_pipeline/audit_dolos_profile_v1_2.py --mode pilot
```
