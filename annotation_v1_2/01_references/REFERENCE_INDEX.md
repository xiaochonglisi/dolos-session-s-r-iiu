# DOLOS Profile V1.2 参考文献索引

检索与存档日期：2026-12-29。  
原则：优先 ISO、正式发表论文、原作者标注指南。ISO 正式文本只记录书目与公开摘要，不保存受版权保护的标准全文。

## 1. 话语语义关系

### R01 ISO 24617-8:2016 DR-core

- 名称：ISO 24617-8:2016 Language resource management — Semantic annotation framework (SemAF) — Part 8: Semantic relations in discourse, core annotation schema (DR-core)
- 作者/机构：ISO/TC 37/SC 4
- 年份：2016
- 出处：International Standard, Edition 1, 43 pages
- DOI：ISO 目录页未给出独立 DOI
- 原文链接：https://www.iso.org/standard/60780.html
- 对应章节/页码：公开摘要；关系定义与示例依据作者公开论文及本项目对标准文本的合法查阅记录。标准 Clause 5 给出核心关系定义与示例；Clause 6 讨论论元实现跨度。
- 本地保存：`snapshots/ISO_catalog_pages_bibliographic_notes.md`
- 原始定义要点：局部、低层、二元话语关系；论元为 situation（event, state, fact, proposition, belief, dialogue act）；关系可显式或隐式实现；不标注全局话语树。
- 判定规则要点：不对称关系按语义角色判定 Arg1/Arg2，不按线性顺序。Cause：Arg2 (Reason) 解释 Arg1 (Result)。Elaboration：同一 situation，Arg2 更具体。Restatement：同一 situation，不同视角。Expansion：Arg2 与 Arg1 为不同 situation，并推进叙事或补充理解 Arg1 所需背景。
- 示例：Cause 显式例 “because they won”；隐式例可插入 because。Elaboration 例 “In short, ...” 或隐式 Specifically。Restatement 例 “In other words, ...”。
- 对 DOLOS 的适用性：适合标注 clip 内及 Session 内局部语义关系，并允许跨片段、跨话轮。
- 局限性：不提供全局结构；presentational relations 不在范围内；正式全文需合法购买后才能逐页核对。

### R02 Prasad & Bunt 2015, ISO-DR-core 提案论文

- 名称：Semantic Relations in Discourse: The Current State of ISO 24617-8
- 作者：Rashmi Prasad; Harry Bunt
- 年份：2015
- 出处：Proceedings of the Fourth Joint Conference on Lexical and Computational Semantics (*SEM 2015), pp. 80–92
- DOI：https://doi.org/10.18653/v1/S15-1010
- 原文链接：https://aclanthology.org/W15-0210/
- PDF：https://aclanthology.org/W15-0210.pdf
- 对应章节/页码：§1–§2，pp. 80–83 讨论局部关系、语义定义、semantic-pragmatic 区分与对称性
- 本地保存：`pdf/Prasad_Bunt_2015_ISO_DR-core_W15-0210.pdf`
- 原始定义：话语关系连接 event, state, condition, belief, dialogue act 等抽象对象；可显式或隐式；ISO 采取 theory-neutral 的局部标注。
- 示例：(1) because 显式 Cause；(3) 隐式 Cause。
- 适用性：作为 ISO 24617-8 的公开学术说明。
- 局限性：这是标准形成过程中的论文，个别细节以后续正式标准为准。

### R03 Bunt & Prasad, ISO DR-Core 作者论文

- 名称：ISO DR-Core (ISO 24617-8): Core Concepts for the Annotation of Discourse Relations
- 作者：Harry Bunt; Rashmi Prasad
- 年份：作者站点公开稿
- 出处：作者发布 PDF
- 原文链接：https://let.uvt.nl/general/people/bunt/docs/ISA-12-DR-core-revised.pdf
- 本地保存：`pdf/Prasad_Bunt_2015_DR-core_ISA12.pdf`
- 原始定义：Table 1 列出 20 个核心关系，含 Functional dependence 与 Feedback dependence。
- 重要差异：该作者稿 Table 1 中 Cause/Condition/Purpose 的 Arg1/Arg2 方向，与本项目查阅的 ISO 24617-8:2016 正式文本及 ISO 24617-2:2020 论文示例不一致。DOLOS 不以该作者稿的论元顺序覆盖正式标准。
- 适用性：用于核对关系清单与对话依赖关系。
- 局限性：作者稿不是正式标准文本。

### R04 Penn Discourse Treebank 3.0 Annotation Manual

- 名称：The Penn Discourse Treebank 3.0 Annotation Manual
- 作者：Bonnie Webber; Rashmi Prasad; Alan Lee; Aravind Joshi
- 年份：2019
- 出处：LDC2019T05 documentation
- DOI：语料 DOI https://doi.org/10.35111/qebf-gk47
- 原文链接：https://catalog.ldc.upenn.edu/docs/LDC2019T05/PDTB3-Annotation-Manual.pdf
- 本地保存：`snapshots/PDTB3_Annotation_Manual_2019_extract.txt`（PDF 直链本次下载失败，保存公开文本摘录）
- 原始定义：Explicit / Implicit / AltLex / EntRel / NoRel；Arg1/Arg2 按句法与线性顺序，不按 ISO 语义角色。
- 适用性：作为成熟公开数据集与手册，用于对照显式连接词、隐式关系和论元跨度。
- 局限性：PDTB 的 Arg1/Arg2 不是 ISO 语义角色；不能直接当作 DOLOS 标签集。

## 2. 对话行为与 drLink

### R05 ISO 24617-2:2020

- 名称：ISO 24617-2:2020 Language resource management — Semantic annotation framework (SemAF) — Part 2: Dialogue acts
- 年份：2020
- 出处：International Standard, Edition 2, 95 pages
- 原文链接：https://www.iso.org/standard/76443.html
- 本地保存：`snapshots/ISO_catalog_pages_bibliographic_notes.md`
- 原始定义要点：功能片段、对话行为、维度、依赖关系、DiAML；第二版加强 dependence 与 rhetorical relations。
- 适用性：DOLOS V1.1 已采用其对话行为框架；V1.2 在其上增加 drLink。
- 局限性：正式标准不指定唯一修辞关系集，关系集由 plug-in 给出。

### R06 Bunt et al. 2020, ISO 24617-2 第二版说明

- 名称：The ISO Standard for Dialogue Act Annotation, Second Edition
- 作者：Harry Bunt; Volha Petukhova; Emer Gilmartin; Catherine Pelachaud; Alex Fang; Simon Keizer; Laurent Prévot
- 年份：2020
- 出处：LREC 2020, pp. 549–558
- 原文链接：https://aclanthology.org/2020.lrec-1.69/
- PDF：https://aclanthology.org/2020.lrec-1.69.pdf
- 对应章节/页码：§6.2.2 Rhetorical Relations, pp. 553–554；示例 (10)
- 本地保存：`pdf/Bunt_etal_2020_ISO24617-2_Edition2_LREC.pdf`
- 原始定义：ISO 24617-2 不规定唯一修辞关系集；实践中常采用 ISO 24617-8 变体。第二版引入 argRole。示例：`<drLink arg1="#da2" arg2="#da3" rel="cause">`，arg1 角色为 result，arg2 角色为 reason。
- 适用性：规定 DOLOS drLink 的对象结构、角色字段和 semantic/pragmatic domain。
- 局限性：论文不是标准全文；预定义 plug-in 以 DR-core 为出发点并讨论 Evaluation。

### R07 DIT++ Release 5.2

- 名称：DIT++ Taxonomy, Release 5.2
- 作者/维护：Harry Bunt / Tilburg University DIT 页面
- 年份：与 ISO 24617-2:2020 同步
- 出处：https://dit.uvt.nl/
- 本地保存：`snapshots/DIT_uvt_nl_homepage_2026-12-29.txt`；`snapshots/DIT_plus_plus_Release_5_2_extract.txt`
- 原始定义：drLink 用于修辞关系；预定义 plug-in 以 ISO 24617-8 为出发点，并加入 Evaluation，共 19 类。
- 重要差异：DIT++ Table 2 将 Cause 的 first argument 标为 reason、second argument 标为 result，与 ISO 24617-8 正式文本及 LREC 2020 示例的 result/reason 顺序相反。DOLOS 采用 ISO 24617-8 / ISO 24617-2 示例的角色方向，并在准则中记录该差异。
- 适用性：提供 drLink、argRole 和公开关系释义。
- 局限性：网页文档不是 ISO 标准本身。

## 3. 问题信息需求

### R08 Li & Roth 2002

- 名称：Learning Question Classifiers
- 作者：Xin Li; Dan Roth
- 年份：2002
- 出处：COLING 2002
- DOI：https://doi.org/10.3115/1072228.1072378
- 原文链接：https://aclanthology.org/C02-1150/
- 对应章节/页码：§2.2 Question Hierarchy；Table 1
- 本地保存：`pdf/Li_Roth_2002_Learning_Question_Classifiers_C02-1150.pdf`
- 原始定义：按问题所寻求的答案语义类型分类。粗类 6 个：ABBREVIATION, ENTITY, DESCRIPTION, HUMAN, LOCATION, NUMERIC。细类 50 个，含 individual, date, count, manner, reason 等。
- 示例：Who was the first woman killed in the Vietnam War? → person；What Canadian city has the largest population? → city；Why is the sun yellow? → reason。
- 适用性：为 person / time / place / quantity / cause / manner 提供成熟 QA 分类依据。
- 局限性：面向 TREC 事实型 WH 问题；不覆盖对话中的 yes/no、证据核验和节目程序性提问；purpose 与 evidence 不是其独立细类。

### R09 Lehnert 1977/1978

- 名称：A Conceptual Theory of Question Answering；The Process of Question Answering
- 作者：Wendy G. Lehnert
- 年份：1977 IJCAI；1978 book
- 出处：IJCAI 1977, pp. 158–164；Lawrence Erlbaum / Routledge
- 原文链接：https://ijcai.org/proceedings/1977/0033.pdf
- 本地保存：`pdf/Lehnert_1977_Conceptual_Theory_Question_Answering_IJCAI.pdf`
- 原始定义：13 类概念问题，包括 Causal Antecedent, Goal Orientation, Enablement, Instrumental/Procedural, Verification, Quantification, Concept Completion 等。
- 判定规则：问题类别由概念结构与上下文决定，不能只看表面疑问词。例：How could John take the exam? 在特定语境中是 Enablement，不是 Instrumental。
- 适用性：支持 cause 与 purpose 的区分，以及“必须结合上下文判定”。
- 局限性：面向故事问答系统，不是对话语料标注标准。

### R10 Graesser & Person 1994

- 名称：Question Asking During Tutoring
- 作者：Arthur C. Graesser; Natalie K. Person
- 年份：1994
- 出处：American Educational Research Journal, 31(1), 104–137
- DOI：https://doi.org/10.3102/00028312031001104
- 原文链接：https://talkbank.org/class/access/0docs/graesser1994.pdf
- 对应章节/页码：p. 109；Table 1
- 本地保存：`snapshots/Graesser_Person_1994_talkbank_extract.txt`（PDF 直链本次下载失败）
- 原始定义：按所寻求信息内容分类，不按疑问词表面形式。含 Quantification, Causal antecedent, Goal orientation, Instrumental/procedural, Verification 等。
- 示例：Causal antecedent: How did this experiment fail? Goal orientation: Why did you put decision latency on the y-axis? Instrumental/procedural: How do you present the stimulus on each trial?
- 适用性：直接支持 cause / purpose / manner / quantity 的内容定义。
- 局限性：教学对话场景，不是 ISO 标准。

### R11 Graesser, Ozuru & Sullins 2008

- 名称：Question Classification Schemes
- 作者：相关章节见 Graesser 等公开 PDF
- 年份：2008
- 出处：Question Generation 相关公开文本
- 原文链接：https://www.cs.memphis.edu/~vrus/questiongeneration/16-GraesserEtAl-QG08.pdf
- 本地保存：`pdf/Graesser_Ozuru_Sullins_2008_Question_Classification_Schemes.pdf`
- 适用性：复核 GPH 类别定义。
- 局限性：综述性材料，不是独立标注手册。

## 4. 信息状态与信息点

### R12 Prince 1981 / 1992

- 名称：Toward a taxonomy of given-new information；The ZPG letter
- 作者：Ellen F. Prince
- 年份：1981；1992
- 出处：Radical Pragmatics；Discourse Description
- 原始定义：区分 hearer-old/new 与 discourse-old/new；inferrable 为中介状态。
- 本地保存：无合法开放全文，仅书目记录。
- 适用性：信息状态理论来源。
- 局限性：针对实体/NP 的 givenness，不是 DOLOS 所需的“信息点：首次提及/重述/补充细节/纠正”。

### R13 Nissim et al. 2004

- 名称：An Annotation Scheme for Information Status in Dialogue
- 作者：Malvina Nissim; Shipra Dingare; Jean Carletta; Mark Steedman
- 年份：2004
- 出处：LREC 2004
- 原文链接：https://aclanthology.org/L04-1402/
- 本地保存：`pdf/Nissim_etal_2004_Information_Status_Dialogue_L04-1402.pdf`
- 原始定义：实体信息状态为 old / mediated / new；old 表示已在对话中提及或属于说话人/听话人等。
- 适用性：提供对话中信息状态的可操作标注先例。
- 局限性：标注对象是 NP，不是命题级信息点。

### R14 Nissim 2003 Switchboard 信息状态手册

- 名称：Annotation Scheme for Information Status in Dialogue
- 作者：Malvina Nissim
- 年份：2003-10-05
- 出处：University of Edinburgh Switchboard 项目
- 原文链接：https://groups.inf.ed.ac.uk/switchboard/guidelines-infostatus.pdf
- 对应章节：§5 Information Status
- 本地保存：`pdf/Nissim_etal_Switchboard_Information_Status_Guidelines.pdf`
- 原始定义：old / med / new；old 仅在 discourse old 或特定代词用法时成立。
- 适用性：提供判定顺序与歧义处理先例。
- 局限性：同样是 NP 级方案。

### R15 ISO 24617-9:2019 RAF

- 名称：ISO 24617-9:2019 Reference annotation framework (RAF)
- 年份：2019
- 出处：International Standard, 27 pages
- 原文链接：https://www.iso.org/standard/69658.html
- 本地保存：`snapshots/ISO_catalog_pages_bibliographic_notes.md`
- 原始定义要点：指称、共指、桥接链接。
- 适用性：若后续做实体级共指，可作为标准框架。
- 局限性：不直接定义 DOLOS 的信息点状态四分类。

## 5. 项目既有依据

### R16 DOLOS ISO Profile V1.1

- 名称：DOLOS ISO 24617-2 / DIT++ 标注 Profile V1.1
- 本地文件：`outputs/DOLOS_ISO24617_2_PROFILE_v1_1.md`；`outputs/DOLOS_ISO24617_ANNOTATION_METHOD_v1.md`
- 作用：V1.2 的功能片段、对话行为、functional dependence 与 clip anchor 基线。V1.2 不覆盖这些文件。

## 6. 明确不作为 V1.2 生成依据的材料

- truth/lie 标签
- MUMIN
- 旧 IIU 标签
- 旧 S–R 标签

这些材料可在对照研究中使用，但不得用于生成本轮新标注。
