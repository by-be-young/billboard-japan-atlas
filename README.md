# J-CHART ATLAS · 日本榜单图谱

> 把 Billboard JAPAN 的榜单，折叠成一片可以漫游的星系。

**当前状态：v0.13.0 名次轨迹区间裁剪与横向对比排行已上线。** 单曲名次轨迹默认裁剪到在榜区间，配合全窗口缩略条选区裁切、离榜空窗标注与点数降密；周榜 / 流媒榜新增本周之最与 6 维度历史总榜，里程碑新增速度矩阵、年度分布与艺人横向榜，艺人索引与档案新增分类榜首与同列对照，单曲页新增历史位置、双榜对照、同艺人排行与同期首进，首页新增历史纪录。数据窗口为 2019 起的 416 周；里程碑 **1,360 条带日期突破事件 / 1,164 条可算周数事件**（官方明示 422 / 突破周在榜 265 / 在榜推算 477）。Hot 100 与 Streaming Songs 连续归档为 **416 周（2019-01-02 → 2026-12-16，无缺口）**；单曲档案 **5,646 首**（5,238 首带 416 周轨迹）；艺人档案 **1,672 位**（在榜 1,555 / 冠军 84 / 里程碑 341）。周榜、流媒榜、里程碑页与艺人档案均按新窗口动态读取。

- 在线站点：`https://by-be-young.github.io/billboard-japan-atlas/`（GitHub Actions 自动部署）
- 仓库：`https://github.com/by-be-young/billboard-japan-atlas`
- 设计文档：`docs/01`—`docs/26`
- 非商业粉丝项目，与 Billboard JAPAN / 株式会社阪神コンテンツリンク无关联。

---

## 1. 它是什么

这是一片可以漫游的榜单图谱。它保留能复核的三类事实：

1. **单曲自己的轨迹**：名次、在榜周数、公开点数随时间的变化。
2. **流媒体里程碑**：哪首歌在官方文章里明确写「チャートインN週目」突破 X 億。
3. **统计口径**：各周数口径的分组依据与比较范围。

首版不接后端、不运行时爬取。构建时读取 `src/data/*.json`，Vite 产出纯静态站点；Three.js 场景按需异步加载。

### 数据概览（v0.13）

| 数据 | 规模 | 说明 |
| --- | --- | --- |
| Hot 100 周榜 | **416 周** | 2019-01-02 至 2026-12-16，与 Streaming Songs 同窗，连续无缺口，固定快照 |
| Hot 100 归档 `hot100_archive.json`（schema 1） | 416 周 × 100 行 / **5,238 首** | 每周官方名次 / 点数 / 上期排位 / NEW / 累计在榜周数；独立懒加载，仅周榜页加载 |
| Streaming Songs 周榜 | **416 周** | 2019-01-02 至 2026-12-16，每周 100 行，含上期排位、官方 NEW 与 chart-in |
| Streaming Songs 归档 `streaming.json` | 416 周 × 100 行 / **2,474 首** | 曲目窗口事实（峰值 / 峰值周 / 最长连续 / 回榜 / Top3 / Top10），周榜页任意切换 |
| 单曲档案 | **5,646 首** | 5,238 首带 416 周稀疏轨迹，408 首仅状态/事件 |
| 艺人档案（前端聚合） | **1,672 位** | 按官方署名精确分组：Hot 100 在榜 1,555 位 / 冠军艺人 84 位 / 有里程碑记录 341 位 |
| 双榜覆盖 | 2,194 首双榜在榜 | 3,044 首仅 Hot 100；243 首仅流媒体专属（不入 `songs.json`） |
| 官方里程碑索引 | 1,050 首 / 337 位艺人 | 官方专题页 5087，记录最高档 |
| 带日期突破事件 | **1,360 条** | 595 篇单曲里程碑专稿 + 106 篇周报解析 + 13 条人工核验 featured 事件；全部归属到 `songs.json` 曲目 |
| 可算周数事件 | **1,164 条** | `official_stated` 422 / `official_chart` 265 / `computed_chart` 477 |
| 待补全周数事件 | 196 条 | 官方周榜窗口内无在榜记录；界面显示 `—` |
| Streaming Songs 锚点 | 416 周 | 2019-01-02 至 2026-12-16，读取官方 `チャートイン` |

最新周：**2026-12-16（ISO 第 51 周）**。Hot 100 当周 21 首新进、21 首离开、Top 10 留存 5 席、换手率 21%（#1「KEY TERUYA2 〜キテルヤツ〜」/ KEY TO LIT）；Streaming Songs 当周 6 首新进、6 首离开、Top 10 留存 8 席、换手率 6%（#1 Yes! 東京 / EBiDAN）。416 周 Hot 100 共 270 首冠军曲：アイドル / YOASOBI 22 周居首，Bling-Bang-Bang-Born / Creepy Nuts 19 周、IRIS OUT / 米津玄師 14 周随后。完整覆盖率与校验记录见 [docs/19](docs/19-流媒体周榜收录与单曲页整合.md)、[docs/20](docs/20-Hot100历史归档扩展与按需加载.md) 与 [docs/23](docs/23-数据窗口回溯至2019与后续检查计划.md)。

## 2. 页面

| 路由 | 页面 | 重点 |
| --- | --- | --- |
| `/` | 首页 | 黑胶奇点 3D、416 周周榜脉冲、当前冠军与 Top 10、里程碑入口、方法论入口 |
| `/charts` | 周榜 | **416 周 Hot 100 归档切换**（时间轨道 / ← → / 键盘 / 深链 `#/charts?week=YYYY-MM-DD`，最早 2019-01-02）、rank skyline、筛选/搜索、100 行表、416 周趋势、自身点数轨迹 |
| `/streaming` | 流媒榜 | **416 周 Streaming Songs 归档切换**（时间轨道 / ← → / 键盘 / 深链 `#/streaming?week=YYYY-MM-DD`）、摘要条（新进 / 离开 / Top 10 留存 / 换手率）、rank skyline、PEAK / WKS / MOVE / 416 周 TRACE、筛选与搜索 |
| `/milestones` | 里程碑 | 3D 发光阶梯、**1,164 条已算周数突破事件**（全部 / 官方证据 / 官方明示 / 在榜推算筛选）、1,360 条周数事件库、1–13 億分布、1,050 首索引 |
| `/artists` | 艺人图谱 | 1,672 位艺人索引、领衔艺人 spotlight、搜索、5 种排序、限高滚动卡片网格 |
| `/artists/:id` | 艺人档案 | 渐变大字 hero、8 格统计、轨道视觉、代表作轨迹（名次 + 点数）、收录曲目表、流媒体里程碑列表 |
| `/songs/:id` | 单曲档案 | Rank Orbit 3D、416 周 Hot 100 名次/点数双图、**流媒体周榜轨迹与周记录**、窗口聚合事实、带日期突破事件列表、相关单曲（含流媒体专属曲）、歌手名链接到艺人主页 |
| `/methodology` | 统计口径 | 数据源、流媒体周榜口径、五种周数、S1/S2/S3 断点、状态与事件、数据概览 |
| `/:pathMatch(.*)*` | 404 | 轨道之外 |

视觉方向：日间浅薰衣草底与白色面板为默认，暗色 `#05060A` 铬银霓虹可一键切换；洋红/青色强调、玻璃面板、噪点网格、光标辉光；3D 场景统一在组件内动态 `import()`，避免首屏被 Three.js 拖住。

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

### 重新采集数据（v0.8 管线）

```bash
python scripts/fetch_seed_data.py
```

脚本只用 Python 标准库，带 4 次重试、递增退避和 `Connection: close`。管线做五件事：

1. 沿 Hot 100 页面 `＜ LastWeek` 链回溯到窗口起点（`WINDOW_START = 2019-01-02` / `WINDOW_END = 2026-12-16`，缺周直接抛异常；416 周无缺口）。历史周页面用「榜单周三 + 5 天」的周一 selector 访问；官方并列页（2023-11-22 两首 #69）按原值保留；
2. 抓周报搜索 JSON（`search_word=ストリーミングまとめ`）并按行状态机解析突破事件与日期；
3. 遍历 `STREAMING_START → STREAMING_END` 每个周三补齐 Streaming Songs 周页（selector 参数 = 榜单周三 + 5 天，校验页面 `YYYY/MM/DD 公開`），读取名次、上期排位、官方 NEW 与 `チャートイン：N`，产出 `streaming.json`（schema 1：coverage / summary / weekly / songs / archive / entries）；
4. 按 `official_stated → official_chart → computed_chart → unresolved` 决策链解析周数，跑 `predicted = prev_weeks + 1` 恒等式校验（本期 215/215 通过），写出 `src/data/chart.json`（schema 3）、`src/data/hot100_archive.json`（schema 1，416 周 × 100 行逐周归档）、`src/data/songs.json`（schema 2）与 `src/data/milestones.json`；
5. 写出 `src/data/streaming.json`。

原始 HTML 与 JSON 缓存在 `.cache/billboard/`（已 gitignore），重复运行优先读缓存。首轮补齐历史周可用 `.preview/prefetch_streaming.py`、`.preview/prefetch_hot100.py` 并行预热缓存（原子写入 + 单页校验）。

> 日期选择器规则：历史周页面用「榜单周三 + 5 天」的周一参数访问，返回前一个周三；最新周用无参数页面。周报事件日期优先取 `集計期間` 结束日 + 3 天（周三），其次 `YYYY年M月D日公開`，再次按发布日期推到周三。

## 4. 统计口径（先读再看图）

### 4.1 点数轨迹视角

- 呈现：单曲自身随时间的点数轨迹；首周 = 100 的自身指数；同窗口、同 regime、覆盖率一致、最多 12 首的 cohort 形状对比。
- 比较键：`threshold × regime × weeks_family × cohort`。同一键内的曲目进入同一张图。

### 4.2 五种周数

| 口径 | 含义 | family |
| --- | --- | --- |
| `official_stated` | 官方文章明示「チャートインN週目」 | chart_in |
| `official_chart` | 突破当周官方榜单显示的在榜周数 | chart_in |
| `computed_chart` | 取突破周前最近在榜周的官方 `チャートイン`（chart-in 随在榜周递增） | chart_in |
| `computed_span` | 首周与突破周的日历差 / 7 + 1 | calendar_span |
| `computed_release` | 从发行日到突破周 | since_release |

优先级：`official_stated > official_chart > computed_chart > computed_span`。发行起算单独成家，与 chart-in 分组并列呈现。

### 4.3 三个 regime

| Regime | 期间 | 流媒体累计范围 |
| --- | --- | --- |
| S1 | 2017-01—2021-06 | Top 100 |
| S2 | 2021-06—2025-06 | Top 300 |
| S3 | 2025-07— | Top 300 + 榜外回溯 |

各 regime 曲目分组呈现。官方专题页记录「最高到过几亿」；单曲页对这类状态画空心阶梯。

## 5. 目录

```text
billboard-japan-atlas/
├─ docs/                     # 20 份设计文档与实现报告（01–20）
├─ src/
│  ├─ pages/                 # 首页、周榜、流媒榜、里程碑、单曲、方法论、404
│  ├─ components/            # 3D 场景、图表、封面、搜索、导航
│  ├─ data/                  # chart.json / hot100_archive.json / streaming.json / milestones.json / songs.json
│  ├─ lib/                   # 类型、数据索引、周榜归档、流媒体归档、格式化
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
| [16 v0.4 数据扩展与覆盖率报告](docs/16-v0.4数据扩展与覆盖率报告.md) | v0.4 时点：102 周回溯、810 条事件、372 条周数、恒等式校验、前端同步、验收记录 |
| [17 周榜归档与交互增强](docs/17-周榜归档与交互增强.md) | archive 契约、周切换交互、粘性表头修复、验收与体积 |
| [18 双主题与文案呈现优化](docs/18-双主题与文案呈现优化.md) | 日间默认与暗色切换、token 双套体系、3D 场景舞台、文案正向化与标题名词化 |
| [19 流媒体周榜收录与单曲页整合](docs/19-流媒体周榜收录与单曲页整合.md) | Streaming Songs 259 周归档、`streaming.json` 契约、`/streaming` 页面、单曲页整合、验收记录 |
| [20 Hot 100 历史归档扩展与按需加载](docs/20-Hot100历史归档扩展与按需加载.md) | Hot 100 回溯至 2022-01-05（259 周）、`hot100_archive.json` 懒加载、并列页处理、数据校验与验收记录 |
| [21 里程碑阶梯全量事件与表格流线图优化](docs/21-里程碑阶梯全量事件与表格流线图优化.md) | 507 条里程碑事件全量阶梯与依据筛选、长表格限高滚动与吸顶表头、sparkline / 名次图 / 点数图降密、周切换路由 key 修复、验收记录 |

| [22 艺人索引与艺人档案页](docs/22-艺人索引与艺人档案页.md) | 艺人聚合口径、FNV-1a 艺人 ID、`/artists` 与 `/artists/:id` 页面、全站入口、响应式与验收记录 |
| [23 数据窗口回溯至 2019 与后续检查计划](docs/23-数据窗口回溯至2019与后续检查计划.md) | 2019–2021 官方周页采集、416 周归档、数据快照变化、快速版上线与后续检查计划 |
| [24 里程碑同名曲身份校验修复](docs/24-里程碑同名曲身份校验修复.md) | 尾崎豊《I LOVE YOU》误配 41 周复盘、艺人身份匹配规则、单元测试、受影响事件与验收记录 |
| [25 里程碑专稿采集与阶梯补全](docs/25-里程碑专稿采集与阶梯补全.md) | dailynews 专稿检索与解析、feat./别名/多曲隔离规则、阶梯档位合并、测试与 v0.12.0 验收 |
| [26 名次轨迹区间裁剪与横向对比排行](docs/26-名次轨迹区间裁剪与横向对比排行.md) | 轨迹默认裁剪与缩略条选区、空窗标注、点数降密、各页面横向对比与排行、v0.13.0 验收 |

## 8. 合规与许可

- 数据来源：Billboard JAPAN 官网，非官方项目。
- 公开站只发布：Hot 100 1–100、构成指标 1–20、年度榜 1–100、里程碑事实与周数。
- 不发布：指标 21–100、封面图、原始 HTML、新闻正文全文与配图、可还原完整数据库的批量导出。
- 每页页脚署名并链接原始榜单；无广告、无付费墙、无赞助。
- 权利方提出异议后 48 小时内移除相关内容。

许可：代码 MIT；文档与本站生成的衍生统计 CC BY-NC 4.0。原始榜单数据权利归 Billboard JAPAN / 株式会社阪神コンテンツリンク所有。

---

版本：`v0.13.0` · 数据快照：`2026-12-16`（管线运行 2026-12-17）