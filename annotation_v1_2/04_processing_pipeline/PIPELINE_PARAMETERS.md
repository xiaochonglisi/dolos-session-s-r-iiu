# V1.2 处理参数

- annotation_version_draft: DOLOS_ISO24617_PROFILE_v1.2_auto_v1
- session_source: v10 claim Session
- clip_key: anchor_id
- prior_context_window_turns: 全部前文，不截断为最近一问
- implicit_relation_default_confidence: low
- explicit_unique_cue_confidence: high
- ambiguous_cue_confidence: medium
- mixed_speaker_downgrade: yes
- use_truth_labels: no
- use_iiu_labels: no
- use_mumin: no
- nearest_question_as_gold: no
- overwrite_v1_1: no
- require_information_point_timestamps: no

试标 Session：

- CLAIM_SESS_0001：Home Truths 陈述 + 连续追问
- CLAIM_SESS_0002：同一主张涉及多人
- CLAIM_SESS_0003：This is My 多人交互
- CLAIM_SESS_0004：Quick-Fire 首次回答与追问
- CLAIM_SESS_0005：开场陈述后的细节展开
- CLAIM_SESS_0007：叙事型回答
- CLAIM_SESS_0030：Quick-Fire，且邻近正式层边界修订
- PARTIAL_CLAIM_SESS_0001：开场缺失的部分 Session
