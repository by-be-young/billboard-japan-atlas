# J-CHART ATLAS · 日本榜单图谱

> 把 Billboard JAPAN 的榜单，折叠成一片可以漫游的星系。

**当前状态：M2 首版可运行。** 8 周 Hot 100 种子数据、227 首单曲档案（217 首轨迹）、1,050 首官方流媒体里程碑索引、13 条官方周数事件已接入；首页、周榜、里程碑、单曲档案、统计口径与 404 页面均已可访问。

- 在线站点：GitHub Pages（`https://by-be-young.github.io/billboard-japan-atlas/`，以 Actions 实际部署结果为准）
- 仓库：`https://github.com/by-be-young/billboard-japan-atlas`
- 设计文档：`docs/01`—`docs/15`
- 非商业粉丝项目，与 Billboard JAPAN / 株式会社阪神コンテンツリンク无关联。

---

## 1. 它是什么

这不是又一个排行榜。它只保留能复核的三类事实：

1. **单曲自己的轨迹**：名次、在榜周数、公开点数随时间的变化。
2. **流媒体里程碑**：哪首歌在官方文章里明确写「チャートインN週目」突破 X 億。
3. **统计口径**：为什么有些点数不能加总，为什么有些周数不能比较。

首版不接后端、不运行时爬取。构建时读取 `src/data/*.json`，Vite 产出纯静态站点；Three.js 场景按需异步加载。

### 首版数据边界

| 数据 | 规模 | 说明 |
| --- | --- | --- |
| Hot 100 周榜 | 8 周 | 2026-10-21 至 2026-12-09 |
| 单曲档案 | 227 首 | 217 首有 8 周轨迹，10 首仅官方里程碑 |
| 官方里程碑索引 | 1,050 首 / 337 位艺人 | 官方专题页 5087，只给最高档 |
| 官方周数事件 | 13 条 | 逐篇核对 Daily News 的「チャートインN週目」 |
| 点数公开 | 50 / 100 | 51–100 名显示 `—`，不补零 |

最新周：**2026-12-09**。当周 17 首新进、17 首离开、Top 10 留存 6 席、换手率 17%。

## 2. 页面

| 路由 | 页面 | 重点 |
| --- | --- | --- |
| `/` | 首页 | 黑胶奇点 3D、周榜脉冲、Top 10、S2 官方周数样本、方法论入口 |
| `/charts` | 周榜 | 100 根 rank skyline、筛选/搜索、完整 100 行表、点数边界 |
| `/milestones` | 里程碑 | 3D 发光阶梯、按 regime 分组的 13 条官方周数、1–13 億分布、1,050 首索引 |
| `/songs/:id` | 单曲档案 | Rank Orbit 3D、名次/点数双图、周记录、里程碑、相关单曲 |
| `/methodology` | 统计口径 | 数据源、五种周数、S1/S2/S3 断点、状态与事件、种子边界 |
| `/:pathMatch(.*)*` | 404 | 轨道之外 |

视觉方向：深色 `#05060A`、铬银文字、洋红/青色霓虹、玻璃面板、噪点网格、光标辉光；3D 场景统一在组件内动态 `import()`，避免首屏被 Three.js 拖住。

## 3. 本地运行

要求：Node.js 22+、npm 10+；重新采集数据时需要 Python 3.11+。

```bash
git clone git@github.com:by-be-young/billboard-japan-atlas.git
cd billboard-japan-atlas
npm install
npm run dev
```

```bash
npm run typecheck   # vue-tsc --noEmit
npm run build       # typecheck + vite build
npm run preview     # 预览 dist
```

### 重新采集种子数据

```bash
python scripts/fetch_seed_data.py
```

脚本只用 Python 标准库，带 4 次重试、递增退避和 `Connection: close`；原始 HTML 缓存在 `.cache/billboard/`（已 gitignore），生成的三个 JSON 会写入 `src/data/`。

> 日期选择器规则：历史周页面用「榜单周三 + 5 天」的周一参数访问，返回前一个周三；最新周用无参数页面。

## 4. 统计口径（先读再看图）

### 4.1 点数只做轨迹

Billboard JAPAN 公开页只给 Hot 100 前 50 名的综合点数。51–100 名的点数是**未公开**，不是 0。

- 允许：单曲自身随时间的点数轨迹；首周 = 100 的自身指数；同窗口、同 regime、覆盖率 100%、最多 12 首的 cohort 形状对比。
- 禁止：总点数、平均点数、生涯总点数、本周市场总点数、点数份额、HHI、Gini、熵、总点数排行榜。
- 比较键：`threshold × regime × weeks_family × cohort`。任一不同，就不进同一张图。

### 4.2 五种周数

| 口径 | 含义 | family |
| --- | --- | --- |
| `official_stated` | 官方文章明示「チャートインN週目」 | chart_in |
| `official_chart` | 突破当周官方榜单显示的在榜周数 | chart_in |
| `computed_chart` | 从首周到突破周，按实际在榜周去重 | chart_in |
| `computed_span` | 首周与突破周的日历差 / 7 + 1 | calendar_span |
| `computed_release` | 从发行日到突破周 | since_release |

优先级：`official_stated > official_chart > computed_chart > computed_span`。没有官方周数时才计算；发行起算单独成家，不混入 chart-in。

### 4.3 三个 regime

| Regime | 期间 | 流媒体累计范围 |
| --- | --- | --- |
| S1 | 2017-01—2021-06 | Top 100 |
| S2 | 2021-06—2025-06 | Top 300 |
| S3 | 2025-07— | Top 300 + 榜外回溯 |

跨 regime 不输出「史上最快」结论。官方专题页只证明「最高到过几亿」，不生成突破日期；单曲页对这类状态画空心阶梯。

## 5. 目录

```text
billboard-japan-atlas/
├─ docs/                     # 14 份设计文档 + 首版实现验收
├─ src/
│  ├─ pages/                 # 首页、周榜、里程碑、单曲、方法论、404
│  ├─ components/            # 3D 场景、图表、封面、搜索、导航
│  ├─ data/                  # chart.json / milestones.json / songs.json
│  ├─ lib/                   # 类型、数据索引、格式化
│  ├─ styles/main.css        # 设计系统
│  └─ router/index.ts        # hash history，兼容 Pages 深层链接
├─ scripts/fetch_seed_data.py
├─ public/favicon.svg
├─ .github/workflows/deploy.yml
└─ vite.config.ts
```

## 6. 部署

`.github/workflows/deploy.yml` 已配置 GitHub Actions → Pages：

1. push 到 `main` 或手动 `workflow_dispatch`；
2. `npm ci` → `npm run typecheck` → `npm run build`（`VITE_BASE=/<repo>/`）；
3. 上传 `dist` 并部署到 `github-pages` environment。

仓库 Settings → Pages 的 Source 需设为 **GitHub Actions**。当前路由使用 `createWebHashHistory`，深层链接不会 404；自定义域名 `atlas.be-young.top` 为后续可选项。

## 7. 文档地图

| 文档 | 内容 |
| --- | --- |
| [01 可行性调研](docs/01-可行性调研-BillboardJapan数据源.md) | 站点结构、榜单清单、字段矩阵、抓取与合规结论 |
| [02 需求规格说明书](docs/02-需求规格说明书.md) | 角色、用户故事、FR/NFR、验收标准 |
| [03 系统架构设计](docs/03-系统架构设计.md) | C4 视图、技术选型、数据流、失败模式 |
| [04 数据采集与解析规范](docs/04-数据采集与解析规范.md) | URL 矩阵、选择器、限速、断点、实体消歧 |
| [05 数据模型与统计口径](docs/05-数据模型与统计口径.md) | 表结构、指标公式、制度变迁、可比性 |
| [06 前端与视觉设计规范](docs/06-前端与视觉设计规范.md) | 信息架构、token、3D 场景、性能预算 |
| [07 数据契约与接口设计](docs/07-数据契约与接口设计.md) | manifest、JSON 契约、缓存与版本 |
| [08 部署与运维手册](docs/08-部署与运维手册.md) | Actions、Pages、定时更新、回滚 |
| [09 测试与质量计划](docs/09-测试与质量计划.md) | 测试金字塔、黄金样本、E2E、性能 |
| [10 项目计划与风险管理](docs/10-项目计划与风险管理.md) | WBS、里程碑、风险登记册 |
| [11 合规与版权说明](docs/11-合规与版权说明.md) | robots、FAQ 条款、著作权、下架流程 |
| [12 设计决策记录](docs/12-设计决策记录-ADR.md) | 关键取舍与后果 |
| [13 术语表与数据字典](docs/13-术语表与数据字典.md) | 中日英术语、字段字典 |
| [14 流媒体里程碑与统计口径](docs/14-流媒体里程碑与单曲成绩统计口径.md) | 破亿事件、周数计算、可比性 |
| [15 首版实现与验收](docs/15-首版实现与验收.md) | 已实现范围、质量门、已知限制、下一步 |

## 8. 合规与许可

- 数据来源：Billboard JAPAN 官网，非官方项目。
- 公开站只发布：Hot 100 1–100、构成指标 1–20、年度榜 1–100、里程碑事实与周数。
- 不发布：指标 21–100、封面图、原始 HTML、新闻正文全文与配图、可还原完整数据库的批量导出。
- 每页页脚署名并链接原始榜单；无广告、无付费墙、无赞助。
- 权利方提出异议后 48 小时内移除相关内容。

许可：代码 MIT；文档与本站生成的衍生统计 CC BY-NC 4.0。原始榜单数据权利归 Billboard JAPAN / 株式会社阪神コンテンツリンク所有。

---

首版版本：`v0.3.0` · 最后更新：2026-12-15