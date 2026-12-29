# DOLOS Profile V1.2 版本历史

## V1.2-draft-1 / auto_v1

- 日期：2026-12-29
- 内容：完成标准调研、准则草案、流程和首次试标。
- 试标 Session：CLAIM_SESS_0001/0002/0003/0004/0005/0007/0030，PARTIAL_CLAIM_SESS_0001
- 试标规模：drLink 30，问题 242，信息点 89
- 主要问题：
  1. `so that was 12 years` 被误标为 Purpose。
  2. 嵌入问句中的 `if`（know if / said if / what if）被误标为 Condition。
  3. 隐式 Expansion 把问题与回答连在一起。
  4. `when I was about 18` 等回答被当成问题。
  5. `What's the third part?`、`Which village was this?` 被误标为 verification。
  6. `how many years ago` 被标成 quantity，应为 time。
  7. `how do you know Shaylene?` 被标成 evidence；在本节目中它通常询问相识关系，不是要求证明。
  8. 信息点把问题、LAUGHTER 和回答碎片大量标成 first_mention；correction 未出现。

## V1.2-draft-2 / auto_v2

- 日期：2026-12-29
- 修改原因：根据 draft-1 试标错误修订自动规则，不改变 ISO 关系定义本身。
- 修改：
  1. Purpose 的 `so that` 必须后接主语，排除 `so that was/is`。
  2. Condition 排除嵌入问句 `if`。
  3. 隐式 Expansion 不连接问句与答句。
  4. 问题标注排除目标人物回答话轮。
  5. 无具体需求的 what/which 问句标 other，不标 verification。
  6. `how many years/months/...` 标 time。
  7. evidence 仅保留 prove/evidence/show/demonstrate/what proof。
  8. 信息点排除问题和笑声；连续补语碎片标 added_detail。
- 准则文档同步更新：Purpose/Condition/evidence 的排除条件。

## V1.2-draft-2 补充修订

- Purpose 论元角色按 ISO 调整：若 `in order to` 出现在前一片段，该片段是 Goal，不是 Enablement。
- correction 不再因单独的 `actually` / `I mean` 触发。

## 冻结与全量

- 准则冻结为 Profile V1.2。
- 全量自动预标注版本：`DOLOS_ISO24617_PROFILE_v1.2_auto_v2`
- 全量规模：drLink 1,479；问题 8,527；信息点 3,416
- 最终金标未发布。详见 `07_quality_audit/DOLOS_ISO24617_AUDIT_v2.md`。

