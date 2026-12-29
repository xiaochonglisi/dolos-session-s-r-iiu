# DOLOS IIU 与 ISO Profile V1.2 对照说明 V2

## 1. 定位

旧 IIU 仍然存在，路径为：

`C:\Users\HRH\Desktop\实验\研究项目\IIU\dolos_iiu_release_v1\`

V1.2 不生成新的 IIU 表，也不使用旧 IIU 标签生成 drLink、问题信息需求或信息点状态。

## 2. 为什么不能直接映射为同一套标签

| 旧 IIU | V1.2 | 关系 |
| --- | --- | --- |
| 信息单元 / 问题槽 | 信息点 | 都关心回答提供了什么信息，但切分原则不同 |
| 问题类型或槽位 | question information need | 都关心问题要什么，但 V1.2 追溯 Li & Roth / Graesser / Lehnert，并区分项目扩展类 |
| 无 | drLink | IIU 不是 ISO 话语关系标注 |
| 无 | ISO 对话行为 | V1.1 已另层保存 |

## 3. 允许的对照用途

- 比较同一 clip 上旧 IIU 与新信息点是否覆盖相近事实
- 检查旧问题与新 stimulus 是否指向同一话轮

## 4. 禁止的用途

- 用 IIU 标签回填 V1.2
- 把 IIU 缺失当成 V1.2 错误
- 把 V1.2 未产出 IIU 表说成旧 IIU 已被删除

## 5. 版本关系

- IIU release v1：历史资产
- ISO Profile V1.1：对话行为基线
- ISO Profile V1.2：在 V1.1 上增加语义关系、问题信息需求、信息点状态
