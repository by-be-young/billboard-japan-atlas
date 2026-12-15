# J-CHART ATLAS · 日本榜单图谱

> 把 2008 年以来的 Billboard Japan 榜单，折叠成一片可以漫游的星系。

**当前状态：M0 设计阶段。** 本仓库现在只有调研与设计文档，不含应用代码。代码从 M1 开始，按 `docs/10-项目计划与风险管理.md` 的里程碑推进。

---

## 1. 项目要做什么

J-CHART ATLAS 是一个面向日本流行音乐榜单的数据分析与可视化站点：

- **采集**：Billboard Japan 官网公开的周榜与年度榜，覆盖 Hot 100、Top Singles Sales、Streaming Songs、Download Songs、Hot Albums、Artist 100、Hot Animation、Top User Generated Songs、Heatseekers Songs。
- **治理**：原始 HTML 快照、解析、实体消歧、口径分段、数据校验全部可复现，任何一张图都能回溯到具体榜单周与源页面。
- **分析**：单曲成绩档案、歌手版图、榜单结构指标（集中度、换手率、生存曲线）、轨迹聚类、指标相关性。
- **呈现**：Vue 3 + Three.js 的 3D 榜单星系、排名长河、歌手星座，配合 2D 统计图与 SQL 数据实验室。
- **交付**：GitHub Pages 静态部署，每周四自动更新，零后端。

## 2. 关键结论（先看这五条）

1. 官网榜单页是**服务端渲染 HTML**，没有公开 API，解析难度中等，`robots.txt` 未对通用爬虫设限。
2. **Hot 100 只有前 50 名公开点数**，且点数大约从 2016-12 起才在页面展示；51–100 名只有排名。
3. 六个构成指标的公开页面**只有排名，没有点数**；官方 FAQ 规定各指标 **21–100 位只有 CHART insight Pro 会员可以刊登**。公开站因此只发布指标前 20 名。
4. 全量回补约 **5,600 个页面**，按 1.2 秒/请求约 **2.5 小时**；标准化后约 **43 万行**，静态产物可压到 **10 MB 以内**。
5. 结论：**技术上可行，法律与口径上有限制**。项目按「非商业、署名、只发布公开深度、可下架」四条原则设计。

## 3. 文档地图

| 文档 | 内容 | 读者 |
| --- | --- | --- |
| [01 可行性调研](docs/01-可行性调研-BillboardJapan数据源.md) | 站点结构、榜单清单、字段矩阵、抓取与合规结论 | 所有人 |
| [02 需求规格说明书](docs/02-需求规格说明书.md) | 角色、用户故事、FR/NFR、验收标准、不做的事 | 产品 / 开发 |
| [03 系统架构设计](docs/03-系统架构设计.md) | C4 视图、技术选型、数据流、失败模式 | 开发 |
| [04 数据采集与解析规范](docs/04-数据采集与解析规范.md) | URL 矩阵、选择器、限速、断点、实体消歧 | 数据工程 |
| [05 数据模型与统计口径](docs/05-数据模型与统计口径.md) | 表结构、指标公式、制度变迁、可比性处理 | 数据 / 分析 |
| [06 前端与视觉设计规范](docs/06-前端与视觉设计规范.md) | 信息架构、设计 token、3D 场景、性能预算、降级 | 前端 / 设计 |
| [07 数据契约与接口设计](docs/07-数据契约与接口设计.md) | manifest、JSON 列式契约、Parquet、缓存与版本 | 前端 / 数据 |
| [08 部署与运维手册](docs/08-部署与运维手册.md) | Actions、Pages、定时更新、回滚、限额 | 运维 |
| [09 测试与质量计划](docs/09-测试与质量计划.md) | 测试金字塔、黄金样本、数据校验、E2E、性能 | QA |
| [10 项目计划与风险管理](docs/10-项目计划与风险管理.md) | WBS、里程碑、人日估算、风险登记册 | 所有人 |
| [11 合规与版权说明](docs/11-合规与版权说明.md) | robots、FAQ 条款、著作权、商标、下架流程 | 所有人 |
| [12 设计决策记录](docs/12-设计决策记录-ADR.md) | 10 条关键取舍与后果 | 开发 |
| [13 术语表与数据字典](docs/13-术语表与数据字典.md) | 中日英术语、字段字典、源页面索引 | 所有人 |

## 4. 计划中的技术栈

| 层 | 选型 | 说明 |
| --- | --- | --- |
| 前端 | Vue 3.5 + TypeScript + Vite 7 + Pinia + Vue Router | 静态 SPA，无后端 |
| 3D | Three.js + postprocessing + GSAP | 自写渲染层，不引入重型封装 |
| 2D 图表 | ECharts 5（按需引入）+ d3-scale | 统计图与无障碍表格 |
| 数据实验室 | DuckDB-WASM + Parquet | 浏览器内 SQL，按需加载 |
| 数据管线 | Python 3.12 + httpx + selectolax + polars + pyarrow | 解析、清洗、Parquet 产出 |
| 统计 | scipy + statsmodels + scikit-learn + ruptures | 相关性、分解、聚类、变点 |
| CI/CD | GitHub Actions + GitHub Pages | 构建、校验、每周更新 |
| 包管理 | pnpm 10（前端）/ uv（Python） | 锁定版本，可复现 |

## 5. 计划中的目录

```
billboard-japan-atlas/
├─ docs/                     # 本阶段交付的设计文档
├─ src/                      # Vue 应用（M2 起）
│  ├─ pages/  components/  three/  charts/  stores/  styles/
├─ pipeline/                 # Python 数据管线（M1 起）
│  ├─ bjatlas/  tests/  fixtures/
├─ data/
│  ├─ manual/                # 人工别名表、白名单
│  └─ normalized/            # 标准化后的 Parquet（提交）
├─ public/data/              # 构建期生成的公开数据产物
├─ .github/workflows/
└─ README.md
```

## 6. 数据与合规

- 数据来源：Billboard Japan 官网（`https://www.billboard-japan.com`），非官方项目，与株式会社阪神コンテンツリンク无关联。
- 公开站只发布：Hot 100 综合榜 1–100、各构成指标 1–20、年度榜 1–100。
- 不发布：指标 21–100、封面图、原始 HTML、任何可还原完整数据库的批量导出。
- 署名：每页页脚与数据页均标注「数据来源：Billboard Japan」，并链接原始榜单页。
- 非商业：无广告、无付费墙、无赞助。
- 下架：权利方提出异议后 48 小时内移除相关内容，流程见文档 11。

## 7. 许可

- 代码：MIT。
- 文档与本站生成的衍生统计：CC BY-NC 4.0。
- 原始榜单数据的权利归 Billboard Japan / 株式会社阪神コンテンツリンク所有，本仓库不主张任何权利。

---

设计阶段版本：`v0.1.0-design` · 最后更新：2026-12-15