# Changelog

本项目从设计阶段开始记录。格式参考 Keep a Changelog，版本遵循 SemVer。

## [0.2.0-design] - 2026-12-15

### Added

- 新增文档 14：流媒体里程碑与单曲成绩统计口径。
- 官方专题页 5087 调研：337 位艺人、1,050 首歌、最高档分布。
- Daily News 里程碑路径：周报 `■N億回突破`、单曲稿 `チャートインN週目`、索引分页与标题过滤。
- `fact_streaming_milestone`、`fact_streaming_status`、`fact_hit_cohort`、`dim_streaming_regime`。
- 五种周数口径：`official_stated` / `official_chart` / `computed_chart` / `computed_span` / `computed_release`。
- 可比性矩阵：阈值 × regime × weeks_family × cohort。
- 第 6 个 3D 场景「里程碑阶梯」与 2D 等价视图。

### Changed

- 统计口径：删除 `points_sum`、`avg_points`、`points_total`、`points_top10_share`、`hhi`、`gini`、`entropy`；点数只做单曲自身轨迹与合格 cohort 对比。
- 首页「本周脉冲」改为新进/换手/Top10 留存；歌手页改用上榜曲数/在榜周数合计。
- 数据量估算：5,600 榜单页 + 2,500 新闻索引页 + 400–600 篇里程碑稿，约 3.5 小时。
- 项目计划：14 份文档、53 人日、15 条风险；M1 增加新闻里程碑管线。
- 数据契约：单曲 JSON 增加 `streaming_milestones`；搜索索引末位改为 `highest_milestone`。
- 测试：增加里程碑周数、口径冲突、跨 regime 不可比、空心阶梯等用例。

### Fixed

- 明确 `computed_chart`（在榜周去重）与 `computed_span`（日历跨度）的区别，避免中途掉榜时多算。
- 明确专题页只证明「到过」，不生成日期事件。

### Known limitations

- 新闻回溯覆盖尚未逐页验证；2019–2023 以单曲稿为主。
- 专题页只有最高档，低档位日期可能缺失。
- 尚未开始代码实现（M1 起）。

## [0.1.0-design] - 2026-12-15

### Added

- Billboard Japan 数据源可行性调研：9 个周榜、7 个年度榜、字段可得性、历史覆盖、抓取成本。
- 需求规格说明书：18 条功能需求、10 条非功能需求、验收标准。
- 系统架构：静态优先、Python 管线 + Vue 3 前端、DuckDB-WASM 实验室。
- 数据采集规范：URL 矩阵、选择器、限速、断点、实体消歧、黄金样本。
- 数据模型与统计口径：10 张表、核心公式、指标制度分段、偏差声明。
- 前端与视觉规范：信息架构、设计 token、5 个 3D 场景、性能预算、降级策略。
- 数据契约：manifest、列式 JSON、Parquet、版本目录、错误码。
- 部署与运维：Actions 工作流、Pages 配置、回滚、运行手册。
- 测试与质量：测试金字塔、10 条校验规则、8 条 E2E、视觉回归。
- 项目计划：6 个里程碑、47 人日、12 条风险。
- 合规与版权：robots、FAQ 转载规则、公开深度、下架流程。
- 10 条 ADR、术语表与数据字典。

### Known limitations

- 点数仅前 50、2016-12 起；构成指标仅前 20 可公开。
- 年度榜无点数。
- 尚未开始代码实现（M1 起）。