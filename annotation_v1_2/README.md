# DOLOS Profile V1.2 标注存档

本目录按学术可追溯要求保存 V1.2 调研、准则、流程、试标、全量自动预标注和审计。

| 目录 | 内容 |
| --- | --- |
| `01_references/` | 可合法获取的论文、手册、网页摘录和文献索引 |
| `02_standard_review/` | 标准比较与选用依据 |
| `03_annotation_guidelines/` | 冻结准则、字段字典、正反例 |
| `04_processing_pipeline/` | 方法、参数、脚本 |
| `05_pilot_annotation/` | 试标结果 |
| `06_annotations/` | 全量自动预标注；人工修订与最终金标尚未发布 |
| `07_quality_audit/` | 试标与全量审计 |
| `08_version_history/` | 版本变化与冻结说明 |

V1.1 原文件仍在 `outputs/`，本轮未覆盖。

复现命令：

```text
python annotation_v1_2/04_processing_pipeline/annotate_dolos_profile_v1_2.py --mode pilot
python annotation_v1_2/04_processing_pipeline/annotate_dolos_profile_v1_2.py --mode full
python annotation_v1_2/04_processing_pipeline/audit_dolos_profile_v1_2.py --mode pilot
python annotation_v1_2/04_processing_pipeline/audit_dolos_profile_v1_2.py --mode full
```
