# DOLOS v10 与历史 Session、IIU、S–R 差异交接 v11

本轮只登记差异，没有修改历史 Session、IIU、S–R、PECL 或 v10。真假标签没有用于匹配或判断。

给人工复核助手的完整目标、判定规则与操作步骤见 `ASSISTANT_TASK_BRIEF_v11.md`。应先阅读该任务书，再打开 A 级清单；不能只依据差异表直接改数据。

## 对比范围

- 共同正式 clip：1,479
- 历史私有 Session：613
- 历史话题 Session：459
- 正式 IIU：2,271 个单元、518 个问题、1,479 个 clip
- 历史 S–R sidecar：1,479 个 clip
- v10 中覆盖正式 clip 的主张 Session：357

## Session 结构差异

历史 613 个私有 Session：

- 607 个全部 clip 落入同一个 v10 主张 Session。
- 5 个被分到两个或以上 v10 Session。
- 1 个的全部 clip 在 v10 中未映射。

从 v10 方向看：

- 272 个 v10 Session 对应一个历史私有 Session。
- 85 个 v10 Session 合并了多个历史私有 Session。

主要变化是 v10 把同一主张轮中被人物变化或 clip 间隔切开的旧 Session 合并，而不是大规模拆分旧 Session。需要特别检查的 5 个拆分项中包含 Partial Session 与完整 Session 同时出现的情况，不能直接认定旧版或新版错误。

## 话题边界与文本

459 个历史话题 Session：

- 432 个映射到一个 v10 Session。
- 26 个跨越多个 v10 Session。
- 1 个未映射。

边界变化：

- 249 个主要是 v10 结束更晚。
- 170 个是 v10 开始更早且结束更晚。
- 11 个是 v10 开始更晚且结束更晚，需检查是否漏掉开场主张。
- 27 个因拆分、未映射或缺时间而无法直接比较。

文本变化：

- 387 个主要是 v10 增加完整盘问上下文。
- 25 个历史文本在 v10 中只有部分覆盖。
- 8 个有较多历史文本未在 v10 中找到。
- 1 个历史话题缺少可比较文本。

因此，“结束更晚”和“增加上下文”通常是新版完整 Session 设计的预期结果，不应直接作为错误处理。

## 说话人差异

- 147 个 turn：历史标为主角，v10 明确指向另一个说话人。优先人工核对。
- 1,159 个 turn：历史标为其他人，v10 按 clip 或主张证据指向主角。需要结合混合字幕和 clip 边界复核。
- 2,241 个 turn：历史标为主角，但 v10 没有足够证据确认到个人。这是证据不足，不是确认冲突。

## IIU 影响

历史 IIU Session：

- 260 个与 v10 一对一。
- 172 个被合并到更大的 v10 主张 Session。
- 26 个跨越多个 v10 Session。
- 1 个未映射。

共有 1,063 个 IIU 位于发生合并、拆分或未映射的历史 Session 中。这些 IIU 的 L1、L2、Operation、Task 不应自动修改；优先复核依赖 Session 的 `session_id`、`related_question_id`、`related_unit_id` 及关系字段。

518 个历史问题与 v10 最近问题比较：

- 202 个文本高度一致。
- 70 个部分一致，需复核。
- 237 个问题文本或关联位置不同。
- 8 个在 v10 中没有最近问题候选。
- 1 个对应 clip 未映射。

v10 最近问题是时间邻近候选，不是自动正确答案。所有问题差异均需查看完整定时对话。

## S–R 与 PECL 影响

S–R 差异原因可重叠：

- 1,087 个历史事件缺少 stimulus 文本，但 v10 提供了最近问题候选。
- 638 个涉及 v10 合并多个历史 S–R Session。
- 18 个历史 S–R Session 跨越多个 v10 Session。
- 10 个哈希 ID 无法可靠回映射到原 clip。
- 3 个原 clip 在 v10 中未映射。

“v10 有问题候选”只表示可补充证据，不表示应自动写入 stimulus。

PECL 有 640 行位于 Session 分组发生变化的样本中。现有目标文本 span 本身没有被判错；只需检查使用旧 Session 关系的下游流程。

## 助手处理顺序

1. 先处理 `DOLOS_legacy_comparison_priority_A_v11.csv` 中的 6 个历史 Session 结构项、36 个话题 Session 项和 147 个明确说话人冲突。
2. 再处理 27 个 IIU Session 结构项；确定 Session 后再看 246 个 A 级问题关联项。
3. 处理 31 个 A 级 S–R 项，包括拆分、未映射和哈希桥接失败。
4. B 级主要是合并、边界扩大、部分问题匹配和可补 stimulus，应逐项确认，不批量覆盖。
5. C 级全部是说话人证据不足；除非找到新来源，不应改成确定身份。

## 主要文件

- `DOLOS_legacy_comparison_priority_A_v11.csv`：493 条优先复核项。
- `DOLOS_legacy_comparison_action_queue_v11.csv`：完整 A/B/C 队列，共 5,390 个唯一复核任务（从 5,414 条候选入口中去除 24 条重复项）。
- `DOLOS_legacy_session_to_v10_crosswalk_v11.csv`：历史私有 Session 到 v10。
- `DOLOS_v10_to_legacy_session_crosswalk_v11.csv`：v10 到历史私有 Session。
- `DOLOS_v10_vs_legacy_topic_session_differences_v11.csv`：话题结构、边界及文本差异。
- `DOLOS_v10_vs_legacy_speaker_differences_v11.csv`：说话人差异及证据类型。
- `DOLOS_IIU_session_to_v10_crosswalk_v11.csv`：IIU Session 分组差异。
- `DOLOS_IIU_units_session_review_v11.csv`：受 Session 变化影响的 IIU。
- `DOLOS_IIU_question_differences_v11.csv`：历史问题与 v10 最近问题差异。
- `DOLOS_SR_session_stimulus_differences_v11.csv`：S–R 分组、stimulus 和哈希桥接问题。
- `DOLOS_PECL_session_reassignment_review_v11.csv`：Session 变化涉及的 PECL 行。

断点：`../work/legacy_comparison_checkpoint_v11.json` 和 `../work/legacy_diff_handoff_checkpoint_v11.json`。
