# DOLOS 主张锚定 Session v9.1

v9.1 改用节目天然结构生成 Session：先在整集字幕中定位 WILTY Wiki 主张，再把后续提问、回答和相关人物插话归入该轮，最后按时间将 DOLOS clip 放回对应主张轮次。DOLOS clip 不再用于决定 Session 的起点或主张者。

## 核心角色

- `claim_owner`：读出或持有主张的人。
- `clip_protagonists`：DOLOS clip 中正在陈述、被询问或回答的人，可以与 `claim_owner` 不同。
- `This is My...`：三条竞争性关系主张及其共享盘问合并为一个组合 Session，不拆成三轮。

例如 Mel Giedroyc 的接吻主张 Session 同时包含 Mel 和后来被询问的 Dermot O'Leary；Dermot 不再因为人物变化被拆成另一个 Session。

## 结果

- 完整主张锚定 Session：374
- 跨视频版本恢复的 Partial Session：5
- 整合后 Session：379
- 完整对话 turn：31,000 余条
- DOLOS 数据行：1,678
  - 直接落入主张区间：1,556
  - 通过同集另一视频版本恢复：23
  - 已映射合计：1,579（94.1%）
  - 尚未映射：99

尚未映射的 99 条中：

- 93 条没有任何可用定时字幕/ASR，集中在 02x02、04x09、08x09。
- 6 条有局部字幕，但目标视频缺少主张开场且跨版本证据不足：04x01 David Mitchell 3 条、08x05 Kelly Hoppen 2 条、04x04 Hugh Dennis 1 条。

## 主要交付文件

- `DOLOS_claim_anchored_sessions_v9_1_consolidated.csv`：当前 Session 主表。完整 Session 与 Partial Session 都保留锚点可用性和生成依据。
- `DOLOS_claim_anchored_session_turns_v9_1_consolidated.csv`：每个 Session 的完整定时对话，包括主张、问题候选、回答/陈述 clip、说话人证据和来源样式。
- `DOLOS_clip_to_claim_session_v9_1_consolidated.csv`：每个 DOLOS 数据行到主张 Session 的映射。
- `DOLOS_claim_anchored_v9_1_remaining_unresolved.csv`：剩余 99 条未映射数据。
- `DOLOS_WILTY_claim_anchor_audit_v9.csv`：每个视频、每条 Wiki 主张的锚点时间、匹配分数和置信度。
- `DOLOS_claim_anchored_v9_partial_edit_recovery.csv`：29 条局部剪辑样本的跨版本恢复证据；高置信项已进入整合版。
- `DOLOS_v8_to_v9_session_crosswalk.csv`：v8 到主张锚定 v9 的差异映射。

## 置信度解释

- `high`：目标视频中主张文本与 Wiki 高度匹配。
- `medium`：主张锚点可定位，但措辞为转述、ASR 噪声较大或 `This is My...` 部分主张锚点缺失。
- `high_cross_version_partial_edit`：目标剪辑版缺少开场，但同集另一版本的完整对话与 Wiki 主张共同确认了主张归属；不借用另一视频的时间戳。

本版本没有使用真假标签，也没有覆盖 v8 或更早文件。Wiki 中的真假结果只作为未使用的来源元数据保留。

## 断点和重跑顺序

1. `../scripts/build_claim_anchored_sessions_v9.py`
2. `../scripts/recover_partial_edit_clips_v9.py`
3. `../scripts/consolidate_claim_sessions_v9_1.py`

断点：

- `../work/claim_anchored_sessions_checkpoint_v9.json`
- `../work/partial_edit_recovery_checkpoint_v9.json`
- `../work/claim_sessions_checkpoint_v9_1.json`
