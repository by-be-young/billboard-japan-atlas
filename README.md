# J-CHART ATLAS · 日本榜单图谱

> 把 Billboard JAPAN 的榜单，折叠成一片可以漫游的星系。

**当前状态：v0.5.0 周榜归档已上线。** 周榜页可漫游窗口内 **全部 102 周**官方 Hot 100（时间轨道 / ← → 按钮 / 键盘 / `#/charts?week=YYYY-MM-DD` 深链），每周的 WKS、MOVE、NEW 均为官方页面字段；单曲页峰值周可直达对应归档周。数据仍为 102 周窗口、1,385 首带轨迹单曲、810 条带日期流媒体突破事件（372 条可算出周数）、1,050 首官方专题状态索引。

- 在线站点：`https://by-be-young.github.io/billboard-japan-atlas/`（GitHub Actions 自动部署）
- 仓库：`https://github.com/by-be-young/billboard-japan-atlas`
- 设计文档：`docs/01`—`docs/17`
- 非商业粉丝项目，与 Billboard JAPAN / 株式会社阪神コンテンツリンク无关联。

---

## 1. 它是什么

这不是又一个排行榜。它只保留能复核的三类事实：

1. **单曲自己的轨迹**：名次、在榜周数、公开点数随时间的变化。
2. **流媒体里程碑**：哪首歌在官方文章里明确写「チャートインN週目」突破 X 億。
3. **统计口径**：为什么有些点数不能加总，为什么有些周数不能比较。

首版不接后端、不运行时爬取。构建时读取 `src/data/*.json`，Vite 产出纯静态站点；Three.js 场景按需异步加载。

### 数据边界（v0.4）

| 数据 | 规模 | 说明 |
| --- | --- | --- |
| Hot 100 周榜 | **102 周** | 2025-01-01 至 2026-12-09，连续无缺口，固定快照 |
| 周榜归档 `archive` | 102 周 × 100 行 | 每周官方名次 / 点数 / 上期排位 / NEW / 累计在榜周数，周榜页可任意切换 |
| 单曲档案 | **2,231 首** | 1,385 首带 102 周稀疏轨迹，846 首仅状态/事件（无窗口轨迹） |
| 官方里程碑索引 | 1,050 首 / 337 位艺人 | 官方专题页 5087，只给最高档，无日期 |
| 带日期突破事件 | **810 条** | 634 首歌；13 条单曲稿明示 + 106 篇周报解析（804 条去重 7 条） |
| 可算周数事件 | **372 条** | `official_stated` 13 / `official_chart` 207 / `computed_chart` 152 |
| 未解析周数事件 | 438 条 | 375 从未进锚点窗口在榜 / 27 首秀晚于事件 / 36 待 2026-12-16 周榜发布；显示 `—`，不估算 |
| Streaming Songs 锚点 | 124 周 | 2024-07-31 至 2026-12-09，只用于读取官方 `チャートイン` |
| 点数公开 | 50 / 100 | 51–100 名显示 `—`，不补零 |

最新周：**2026-12-09（ISO 第 50 周）**。当周 17 首新进、17 首离开、Top 10 留存 6 席、换手率 17%。完整覆盖率与校验记录见 [docs/16](docs/16-v0.4数据扩展与覆盖率报告.md)。

## 2. 页面

| 路由 | 页面 | 重点 |
| --- | --- | --- |
| `/` | 首页 | 黑胶奇点 3D、102 周周榜脉冲、当前冠军与 Top 10、里程碑入口、方法论入口 |
| `/charts` | 周榜 | **102 周归档切换**（时间轨道 / 键盘 / 深链）、rank skyline、筛选/搜索、100 行表、102 周趋势、点数边界 |
| `/milestones` | 里程碑 | 3D 发光阶梯、13 条官方周数样本、**810 条周数事件库**（阈值覆盖率、证据过滤、分页表）、1–13 億分布、1,050 首索引 |
| `/songs/:id` | 单曲档案 | Rank Orbit 3D、名次/点数双图、窗口聚合事实、带日期突破事件列表、相关单曲 |
| `/methodology` | 统计口径 | 数据源、五种周数、S1/S2/S3 断点、状态与事件、v0.4 数据边界 |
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

### 重新采集数据（v0.4 管线）

```bash
python scripts/fetch_seed_data.py
```

脚本只用 Python 标准库，带 4 次重试、递增退避和 `Connection: close`。管线做四件事：

1. 沿 Hot 100 页面 `＜ LastWeek` 链回溯到窗口起点（固定 `WINDOW_START` / `WINDOW_END`，缺周直接抛异常）；
2. 抓周报搜索 JSON（`search_word=ストリーミングまとめ`）并按行状态机解析突破事件与日期；
3. 连续抓 124 周 Streaming Songs 周榜，读取每首歌的官方 `チャートイン：N`；
4. 按 `official_stated → official_chart → computed_chart → unresolved` 决策链解析周数，跑 `predicted = prev_weeks + 1` 恒等式校验（本期 207/207 通过），写出 `src/data/chart.json / songs.json / milestones.json`（schema 2）。

原始 HTML 与 JSON 缓存在 `.cache/billboard/`（已 gitignore），重复运行优先读缓存。

> 日期选择器规则：历史周页面用「榜单周三 + 5 天」的周一参数访问，返回前一个周三；最新周用无参数页面。周报事件日期优先取 `集計期間` 结束日 + 3 天（周三），其次 `YYYY年M月D日公開`，再次按发布日期推到周三。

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
| `computed_chart` | 取突破周前最近在榜周的官方 `チャートイン`（chart-in 只在在榜周递增） | chart_in |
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
├─ docs/                     # 17 份设计文档与实现报告（01–17）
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

仓库 Settings → Pages 的 Source 已设为 **GitHub Actions**。当前路由使用 `createWebHashHistory`，深层链接不会 404；自定义域名 `atlas.be-young.top` 为后续可选项。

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
| [16 v0.4 数据扩展与覆盖率报告](docs/16-v0.4数据扩展与覆盖率报告.md) | 102 周回溯、810 条事件、372 条周数、恒等式校验、前端同步、验收记录 |
| [17 周榜归档与交互增强](docs/17-周榜归档与交互增强.md) | archive 契约、102 周切换交互、粘性表头修复、验收与体积 |

## 8. 合规与许可

- 数据来源：Billboard JAPAN 官网，非官方项目。
- 公开站只发布：Hot 100 1–100、构成指标 1–20、年度榜 1–100、里程碑事实与周数。
- 不发布：指标 21–100、封面图、原始 HTML、新闻正文全文与配图、可还原完整数据库的批量导出。
- 每页页脚署名并链接原始榜单；无广告、无付费墙、无赞助。
- 权利方提出异议后 48 小时内移除相关内容。

许可：代码 MIT；文档与本站生成的衍生统计 CC BY-NC 4.0。原始榜单数据权利归 Billboard JAPAN / 株式会社阪神コンテンツリンク所有。

---

版本：`v0.5.0` · 数据快照：`2026-12-09`（管线运行 2026-12-16）