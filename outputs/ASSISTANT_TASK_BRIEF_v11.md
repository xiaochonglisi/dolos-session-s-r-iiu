# DOLOS Session 差异人工复核任务书 v11

## 一、任务目标

本任务不是重新生成全部标注，也不是看到差异就修改旧数据。目标是以 DOLOS clip 为锚点，利用完整节目字幕、clip Whisper 转录和 v10 主张型 Session，人工判断历史 Session、说话人、IIU 问答关系及 S–R 刺激项中哪些是确认错误，哪些只是新旧组织方式不同，并形成可执行的修订建议。

原始文件保持只读。所有判断先写入复核结果表，确认后再由负责人决定是否回写。

## 二、当前主要问题

1. **Session 结构不一致**
   - 旧 Session 可能把同一主张及其盘问切成多个小段；v10 会将它们合并。
   - 少数旧 Session 跨越两个主张，或 v10 出现 Partial Session 与完整 Session并存。
   - v10 边界通常更长，因为补入了主张前情、他人提问和主角回答；边界更长本身不是错误。

2. **说话人归属不一致**
   - 147 个 turn 是“旧版标主角、v10 明确指向其他人”，需要最高优先核对。
   - 1,159 个 turn 是“旧版标其他人、v10 指向主角”，需要结合 clip 主角、字幕轮次和音视频边界复核。
   - 2,237 个队列项仅表示 v10 无法确认个人身份，属于证据不足，不能擅自改名。

3. **IIU 问题与回应关系不一致**
   - 历史 `related_question_id` 可能关联到错误问题，或因旧 Session 边界过窄而漏掉真正问题。
   - v10 的 `nearest_prior_question` 只是时间邻近候选，不保证是语义上真正触发该回答的问题。
   - IIU 的 L1、L2、Operation、Task 不在本轮自动修改范围。

4. **S–R stimulus 缺失或分组不一致**
   - 很多历史 S–R 只有 response，没有 stimulus 文本；v10 提供的问题可作为候选证据。
   - 存在 Session 合并、拆分、哈希 clip 无法桥接和 clip 未映射问题。
   - 不得因为 v10 有最近问题就自动填入 stimulus。

5. **无法确认项**
   - 字幕可能没有姓名、节目版本存在时间偏移、clip 被剪辑，或当前来源缺少相应节目。
   - 这类项目应保留 `unresolved` 和原因，不强行推断。

## 三、复核顺序

只从 `DOLOS_legacy_comparison_priority_A_v11.csv` 开始：

1. 先核对 6 个 `legacy_session`、36 个 `legacy_topic_session` 和 147 个 `speaker_turn`。
2. Session 边界确定后，处理 27 个 `iiu_session`。
3. 再处理 246 个 `iiu_question`，防止在错误 Session 内判断问答关系。
4. 最后处理 31 个 `sr_event`。
5. A 级完成并抽检后，才进入 B 级；C 级除非获得新证据，否则维持未确认。

## 四、单条记录怎么处理

每条复核都按以下步骤进行：

1. 用队列中的 `clip_id`、`legacy_session_id`、`v10_claim_session_id` 找到对应记录。
2. 查看完整节目字幕中的主张起点、盘问过程、主角回答和话题结束位置。
3. 用 clip Whisper 文本定位 DOLOS clip 在完整节目中的实际语句；注意不同视频版本的整体时间偏移和局部剪辑。
4. 根据问题类型作判断：
   - Session：是否围绕同一个主张；是否包含必要前情、提问和回答；是否错误混入下一个主张。
   - Speaker：依据明确姓名、上下句轮换、主张所属人物及音视频证据确定；仅靠主角身份不能把所有句子都归给主角。
   - IIU question：判断该问题是否真正引发或约束当前回答，而不只看时间最近或文本相似度。
   - S–R：确认 stimulus 与 response 是否存在语义和轮次上的直接关系。
5. 把结论写入独立复核结果，不直接修改源文件。

## 五、每条复核必须记录的结果

建议结果表至少包含：

- `priority`
- `asset`
- `record_id`
- `review_status`：`confirmed_old_error`、`confirmed_v10_error`、`organization_difference_only`、`unresolved`
- `recommended_session_id`
- `recommended_speaker`
- `recommended_question_id_or_text`
- `recommended_stimulus_text`
- `evidence_source`：Subsaga、WILTY Wiki、Forever Dreaming、Whisper、音视频等
- `evidence_timestamp`
- `evidence_quote`
- `confidence`：high、medium、low
- `reviewer_notes`

只有 `confirmed_old_error` 且证据充分的记录，才进入后续“建议修订清单”。`organization_difference_only` 不应被统计为旧版错误。

## 六、判定原则

- DOLOS clip 的主角应是正在陈述主张、受到提问或作答的人，但这不代表 Session 内所有句子都由主角说。
- Session 应围绕一个主张，尽量包含理解该 clip 所必需的前情、他人提问和主角回答。
- 同一主张下多个旧 Session 被 v10 合并，通常是组织方式改善，不自动算旧版错误。
- 旧 Session 同时覆盖两个独立主张，才倾向判定为边界错误。
- 使用字幕文本和说话人证据，不使用 truth/lie 标签帮助恢复对话。
- 不能确认时必须保留不确定性，记录缺少的证据。

## 七、禁止事项

- 不直接覆盖任何历史 Session、IIU、S–R、PECL 或 v10 文件。
- 不批量接受 v10 的最近问题作为 IIU/S–R 正确关联。
- 不根据真假标签推断说话人、问题或 Session。
- 不把“v10 更长”“v10 合并旧 Session”“无个人说话人证据”直接计为错误。

## 八、输入与交付

- 首要输入：`DOLOS_legacy_comparison_priority_A_v11.csv`
- 完整待办：`DOLOS_legacy_comparison_action_queue_v11.csv`
- 统一结果模板：`DOLOS_manual_review_results_template_v11.csv`
- 各类证据表：本目录下对应的 `*_differences_v11.csv` 和 `*_crosswalk_v11.csv`
- 方法与总体统计：`DOLOS_v10_vs_legacy_handoff_v11_README.md`
- 处理断点：`../work/legacy_diff_handoff_checkpoint_v11.json`

助手的交付应包含：逐条复核结果、确认错误清单、仅组织差异清单、仍无法解决清单，以及按问题类型汇总的数量统计。
