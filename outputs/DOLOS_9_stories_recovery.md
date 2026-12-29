# 9 个故事对应的缺失 Clip 候选

根据用户提供的标题与时长，对照本地节目条目、字幕和目标人物。9 个故事均匹配节目条目。外部视频对白、镜头和剪辑边界待逐条核实。以下编号均省略 DOLOS_ 前缀，原片时间是第一条开始至最后一条结束的范围，单位为秒。字幕定位列的 FD 为 Forever Dreaming 表的 sequence，SRT 为节目字幕时间。

| 视频 | 故事 | 本地定位 | 候选编号 | 原片秒数 | 条数 |
|---|---|---|---|---|---:|
| [S02E02](https://www.youtube.com/watch?v=HmtRPB1Geos) | Trisha Goddard 网络拼字 | FD 55–56 | 1018–1019 | 121–193 | 2 |
| [S04E04](https://www.youtube.com/watch?v=X2e8IpxWvGE) | Hugh Dennis 说法国摸鼻子 | SRT 01:47 | 0614–0617 | 99–185 | 4 |
| [S04E09](https://www.youtube.com/watch?v=NV3QQEIG8rI) | Brian Cox 粒子对撞机 | FD 33 | 0785–0791 | 72–209 | 7 |
| [S04E09](https://www.youtube.com/watch?v=-DjFMBTcthI) | Rob Brydon 经纪人 | FD 507 | 0801–0803 | 156–200 | 3 |
| [S08E04](https://www.youtube.com/watch?v=Q1dqNms-_XA) | David Mitchell 大象 | SRT 24:33 | 暂空 | 本集 David 样本在 699–708 秒，属于 Rodney 环节 | 0 |
| [S08E04](https://www.youtube.com/watch?v=UJUUe9GPoR0) | Miles Jupp 猫脸彩绘 | SRT 01:39 | 1460–1464 | 92–282 | 5 |
| [S08E05](https://www.youtube.com/watch?v=AiJX_FZKlYk) | Kelly Hoppen 橙子 | SRT 01:39 | 1476–1478 | 72–134 | 3 |
| [S08E06](https://www.youtube.com/watch?v=L8W-5LTrwjM) | Richard Osman 鹦鹉 | SRT 18:17 | 1514–1516 | 1095–1139 | 3 |
| [S08E09](https://www.youtube.com/watch?v=Uj96Txwd23E) | Adrian Chiles 香薰蜡烛 | 08x08.srt 01:38–01:47 | 1543–1550 | 77–265 | 8 |

38 条候选中，26 条 v10 缺 Session，12 条有映射。优先检查 0785–0791、0801–0803、1543–1550、1018–1019、0614、1476–1477。已有映射中，1478 的候选文本疑似旁人插话，1516 有多声部混杂风险。0618 为 Ben Fogle，处于故事转换附近，单列边界复查。两段 04x09 各自计时。

## 校验方法

按 outputs 下的 DOLOS_clip_to_claim_session_v10_team_qa_enriched.csv 中的目标人物、原视频 ID、时间及主张序号筛选，以 DOLOS_WILTY_Wiki_overview_named_items.csv、DOLOS_ForeverDreaming_dialogue_63episodes.csv 和 work/resources/subsaga/raw 的定时字幕核对话题。候选数表示值得回看的人物和时间窗口。独立片段可能剪掉中间问答。复核时为每条记录保留原时间、片段时间、前后对白和说话人依据。缺少逐句对应时保留候选状态。
