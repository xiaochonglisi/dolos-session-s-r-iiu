# DOLOS 独立 Session v6：主角与队伍约束

## 新增先验

1. DOLOS clip 的标注人物是该片段正在陈述或被提问后回答的主角。因此，与 clip 时间重叠的字幕优先归属该人物，置信度提升为高。
2. WILTY Wiki 的 David 队、Lee 队以及特殊代班队伍用于建立提问方向：主张者所属队伍是目标侧，对方队伍是主要提问侧。
3. 队伍只能约束说话人侧别，不能在没有证据时强行指定某一名队员。

## 结果

- 610个 Session 中，593个解析到具体参赛队伍，4个识别为主持人，13个仍未强行归队。
- 3,704个与 DOLOS clip 重叠的字幕行提升为目标人物高置信发言。
- 9,173个问题行标注为对方队伍提问候选。
- 698个读卡、取道具、换人等程序性问题归为主持人提示，避免误标成对方队伍。
- 15个 clip 外的主张续句通过 Wiki 主张原文补回目标人物。
- ForeverDreaming 的显式说话人提示产生88个文本匹配，其中65个独立对话行获得显式人物依据。
- 特殊的 Series 8 Episode 6 使用 Greg's Team，而不是错误强制映射为 Lee's Team。

## 文件

- `DOLOS_WILTY_team_roster_v1.csv`：每集人物、队伍和角色。
- `DOLOS_independent_sessions_v6_team_aware.csv`：加入目标队伍及预期提问队伍的 Session。
- `DOLOS_independent_session_turns_v6_team_aware.csv`：加入人物、队伍、互动方向和证据来源的逐行对话。
- `DOLOS_independent_clip_to_session_v6_team_aware.csv`：每个 clip 的主角、回答及提问侧信息。
- `DOLOS_ForeverDreaming_speaker_turn_matches_v1.csv`：显式说话人线索与定时对话的匹配。

队伍级标注是结构约束，不等于确切人物身份；没有显式姓名证据时，保留为 `UNKNOWN_MEMBER_OF_*_TEAM`。
