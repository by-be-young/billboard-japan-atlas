# Changelog

本项目从设计阶段开始记录。格式参考 Keep a Changelog，版本遵循 SemVer。

## [0.13.0] - 2026-12-17

### Added

- **轨迹区间裁剪与全窗口缩略条**：新增 `TrajectoryView.vue`（区间 chips：在榜区间 / 近 52 周 / 近 104 周 / 完整 N 周 + 900×46 全窗口缩略条，支持拖动手柄裁切、选区平移与点击跳转），接入单曲页 Hot 100 / Streaming 轨迹与艺人页代表作轨迹。
- **空窗可视化**：`RankChart.vue` 增加离榜空窗底带（宽度 ≥34px 且 ≥2 周）与「离榜 N 周」标注、段间虚线桥接、悬停吸附到最近在榜周、`PEAK #N` 标注、跨度 >40 周时 X 轴改用 `YYYY.MM`。
- **点数轨迹降密**：`PointsTrace.vue` 超过 140 周按 120 桶聚合（每桶最高点数），新增悬停 tooltip 与 Y 轴 MAX / 半值刻度。
- **排行数据层**：新增 `src/lib/rankings.ts`（`hot100RankBoards` 6 维度、`songStanding`、`sameDebutPeers` / `sameDebutCount`、`hot100Records`）；`streaming.ts` 追加 `streamingRankBoards` 6 维度与 `streamingNo1Weeks`。
- **通用排行组件**：`RankBoard.vue`（tab 切换 + 柱条 + TOP 10 / 展开 TOP 50）与 `MoversGrid.vue`（5 列本周之最，响应式 5→3→2→1）。
- **周榜 / 流媒榜「横向对比与排行」**：本周之最（最大升幅 / 最大跌幅 / 最高新进 / 离开榜单 / 最久在榜 + 升降分布）与历史总榜。
- **里程碑「横向对照」**：档位速度矩阵（1–13 億 × S1/S2/S3 中位周数 / 样本数 / 最快周数）、年度突破分布（8 年堆叠柱）与艺人横向榜（最高档位 / 周数事件 / 突破曲目 / 最快破亿）。
- **艺人索引「分类榜首」**：6 维度 RankBoard，目录新增 冠军曲 / TOP 10 / 最长在榜 / 突破事件 四种排序；艺人档案新增「同列对照」（前后各 2 位）。
- **单曲页「横向对比」**：历史位置（分项排名 + 进度条）、双榜对照（Hot 100 × Streaming Songs）、同艺人曲目排行（TOP 5 + 当前高亮）与同期首进。
- **首页「历史纪录」**：最多冠军周数 / 最多在榜周数 / 最长连续在榜 / 单周最高点数 4 个纪录 tile。

### Changed

- 单曲页与艺人页移除旧轨迹头/脚注 scoped 样式，轨迹统一由 `TrajectoryView.vue` 承载；页脚版本 `v0.13.0`；README / 文档 26 同步。

## [0.12.0] - 2026-12-17

### Added

- **里程碑专稿阶梯补全**：`scripts/fetch_seed_data.py` 接入 Billboard JAPAN dailynews 单曲里程碑专稿检索结果，解析突破主事件以及专稿内回顾的过往档位（如 点描の唄 由 0 条补齐 1/3/5/6/7/8/9/10 億 8 条事件）。本轮 595 篇去重专稿全部匹配官方里程碑状态表（595/595）。
- 新增跨文字/作品标题别名：`バッド・ガイ→bad guy`、`ステイ→Stay`、`シェイプ・オブ・ユー→Shape of You`、`丸ノ内サディスティック→丸の内サディスティック`，以及 `ザキッドラロイxジャスティンビーバー` 艺人别名。
- 新增 `scripts/test_milestone_articles.py`（10 项测试）：feat./别名匹配、多曲文章主语隔离、作品引用排除、日期附着边界、专稿匹配完整性、点描の唄阶梯档位、猫 / 115万キロのフィルム / ライラック / 高嶺の花子さん 数据断言、事件窗口与 `(song_id, threshold)` 唯一性。

### Fixed

- **feat. 署名匹配**：支持无空格 `feat.井上苑子` / `feat.Taka` 与未闭合末尾括号；艺人身份校验同步剥离 `feat.` 尾部。
- **周数归属**：重写 `extract_week_pairs`，按段落跟踪其他歌曲主语，忽略作品类引用（如「鬼滅の刃」のオープニング），避免多曲文章后续「同曲は…」子句把周数误归主曲（修复 猫 cover 版 32 周、115万キロのフィルム 27/66 周、裸の心 45 周串入）。
- **日期附着**：收紧周数前后日期距离阈值（后 24 字符 / 前 14 字符），修正 高嶺の花子さん 1 億日期（误附 2019-02-20 → 实际 2020-09-02，85 周）。
- **官方明示周数冲突**：同一档位出现多个 stated 周数时，以正文早期显式日期或发布周三为锚点在流媒体归档中取 chart-in 值仲裁，再回退近邻周数；管线日志已无 stated conflict。
- 周报事件合并后标题/艺人按官方状态表名称归一（修复 点描の唄 周报事件标题与专稿标题不一致）。

### Changed

- 数据重算：带日期突破事件 **1,360 条** / 可算周数 **1,164 条**（`official_stated` 422 / `official_chart` 265 / `computed_chart` 477）；待补全 196 条（194 窗口内未上流媒体榜 + 2 首周晚于突破日）；事件曲目 724 首。
- 专稿统计：单曲里程碑专稿 595 篇（匹配 595）、主事件 488 条、专稿内阶梯事件 92 条；周报 106 篇覆盖 95 周；featured 13 条；专稿时间范围 2019-09-06 → 2026-12-16。
- `milestones.json` 943,729 B；`chart.json` 261,389 B；`hot100_archive.json` 1,024,285 B；`streaming.json` 1,483,200 B；`songs.json` 3,152,921 B。单曲档案 5,646 首，艺人 1,672 位。
- MethodologyPage 依据/专稿摘要改为动态读取 `summary.articles`；页脚版本 `v0.12.0`；README / 文档 25 同步。

## [0.11.1] - 2026-12-17

### Fixed

- **里程碑同名曲误配**：`find_streaming_key` 原先在「全窗口同名曲唯一」时只按歌名兜底，忽略艺人身份，导致尾崎豊《I LOVE YOU》误取クリス・ハート的 41 周。现在按「歌名 + 艺人身份」双重匹配：优先精确规范化 `(title, artist)`，其次在同名候选中只接受艺人身份一致的唯一记录（支持 `Aimer(エメ)` / `BTS (防弾少年団)` 这类括号别名）；艺人身份对不上时 `weeks / basis / anchor` 留空，`unresolved_reason = never_on_streaming_chart_in_window`。
- 新增 `scripts/test_milestone_identity.py`（7 项 unittest）：覆盖同名不同艺人留空、同名同艺人可算、括号别名可匹配、多艺人同名不猜测，以及已发布 `milestones.json` 中尾崎豊《I LOVE YOU》无周数、所有带 `stream_artist` 的已解析事件艺人身份一致。
- 里程碑事件输出新增 `stream_title` / `stream_artist` 字段，便于复核匹配来源。

### Changed

- 数据重算：可算周数事件 635 → **620 条**（官方明示 13 / 官方 chart-in 212 / 在榜推算 395）；待补全 175 → **189 条**。共 15 条事件不再借用他人周数（14 条跨艺人误配 + 1 条 ジョングク / Jung Kook 跨文字署名保守留空）。
- 版本号统一为 `0.11.1`；文档 24；docs/23 增加勘误注记。

## [0.11.0] - 2026-12-16

### Added

- **数据窗口回溯至 2019**：Hot 100 与 Streaming Songs 连续归档由 259 周扩展为 **416 周（2019-01-02 → 2026-12-16，无缺口）**；新增 2019–2021 共 157 周 × 2 榜官方页面缓存与校验（`.preview/prefetch_2019.py`，314/314 通过）。
- 文档 23（含后续检查计划）。

### Changed

- `scripts/fetch_seed_data.py`：`WINDOW_START` 与 `STREAMING_START` 改为 `2019-01-02`，LastWeek 回溯上限 400 → 500。
- 数据快照：单曲档案 3,546 → **5,643 首**（带 416 周轨迹 5,238 首）；Streaming Songs 曲目 1,493 → **2,474 首**（streaming-only 243 首）；艺人档案 960 → **1,671 位**（在榜 1,555 / 冠军 84 / 里程碑 234）；冠军曲 148 → **270 首**；首周 2019-01-02 #1「Lemon」/ 米津玄師。
- 里程碑可算周数事件 507 → **635 条**（官方明示 13 / 官方 chart-in 212 / 在榜推算 410）；待补全 175 条。
- 版本号统一为 `0.11.0`（package.json、package-lock、页脚）；前端注释旧「259 周」表述同步更新。

### Data notes

- `chart.json` 261,378 B；`hot100_archive.json` 1,024,285 B；`streaming.json` 1,483,200 B；`songs.json` 3,152,246 B；`milestones.json` 550,017 B。
- 本轮为快速版：typecheck 与 build 通过，页面完整回归列入 `docs/23` 后续检查计划。

## [0.10.0] - 2026-12-16

### Added

- **艺人索引页 `/artists`**：按官方署名聚合 960 位艺人（Hot 100 在榜 801 / 冠军艺人 59 / 有里程碑事件 233）；领衔艺人 spotlight、艺人名称搜索、5 种排序（在榜曲目 / 最高峰值 / 流媒里程碑 / 收录曲目 / 名称）、限高滚动卡片网格（`min(760px, 72vh)`，实测 720 / 35,103）与搜索空态。
- **艺人档案页 `/artists/:id`**：渐变大字 hero、8 格统计、轨道视觉面板、代表作轨迹（名次 `RankChart` + 点数 `PointsTrace`）、限高 560px 的收录曲目表（sparkline / PEAK / WEEKS / TOP 10 / 流媒档）、限高 520px 的流媒体里程碑列表（阈值 / 日期 / 周数 / 口径 badge，整行跳转单曲页）。
- 数据层 `src/lib/artists.ts`：FNV-1a 32-bit 艺人 ID（`a_` + 8 位十六进制，960 位零碰撞），导出 `artistList` / `artistMap` / `artistByName` / `artistStats`。
- 全站入口：导航与页脚新增「艺人 / Artists」（导航 6 项）；首页 hero 新增「浏览艺人图谱」；单曲页歌手名链接到艺人主页并新增「艺人主页」动作按钮；搜索面板查询时显示最多 3 个艺人结果并可跳转。
- 文档 22；`.preview/smoke_v010.mjs` 全部通过。

### Changed

- 版本号统一为 `0.10.0`（package.json、package-lock、页脚）。
- 移动端（≤720px）艺人页曲目表改为 4 列（隐藏 TRACE / TOP 10 / STREAMING / WEEKS），章节头与轨迹脚注纵向排列；≤900px 隐藏 TRACE / TOP 10 / STREAMING。

### Data notes

- 数据文件与管线零改动：`songs.json`（3,546 首）、`chart.json`、`hot100_archive.json`、`streaming.json`、`milestones.json` 与 v0.9 完全一致。
- 艺人页不聚合总点数 / 平均 / 份额等派生指标；不引入 54 首 streaming-only 曲目。

## [0.9.0] - 2026-12-16

### Added

- **里程碑阶梯全量事件**：3D 阶梯与分组列表由 13 条官方明示样本扩展为 **507 条已算周数事件**（`official_stated` 13 / `official_chart` 212 / `computed_chart` 282）；新增「周数依据」筛选（全部 507 / 官方证据 225 / 官方明示 13 / 在榜推算 282），与阈值筛选叠加；overlay 增加依据徽标与制度徽标，并为官方 chart-in 与在榜推算两种口径提供说明文案。
- 类型 `ResolvedMilestone`（`src/lib/types.ts`）；文档 21；`.preview/smoke_v09.mjs`（92 项全部通过）。
- 单曲页周记录表头标注 `N WEEKS · 最新在上`，两张周记录表切歌时以 key 重置滚动位置。

### Changed

- **里程碑 3D 场景重写**：507 个台阶共享一份几何与按色系共享材质，stem 合并为单个 `LineSegments(vertexColors)`、glow 合并为单个 `Points`，重叠点哈希抖动分散，raycast 仅检测台阶并用 `lastHoverKey` 去重。分组阶梯列表在组内限高 `560px` 滚动。
- **长表格限高滚动**：周榜页 / 流媒榜页 `.rank-table-wrap` 限高 `clamp(420px, 72vh, 760px)` 内滚动，表头 sticky 于 `top: 0` 且改用不透明背景，切周 / 搜索 / 筛选自动回顶；单曲页周记录表限高 `540px` 内滚动 + sticky 表头，并改为**最新在上**。
- **流线图降密**：`RankSparkline` 分桶降采样（96px → 48 桶、保留峰值，单图命令数 ≤ 48）；`RankChart` 密集轨迹（> 60 周）仅标注峰值与最新周圆点；`PointsTrace` 密集模式加宽柱距、取消圆角与缺失周基线刻度。
- **周切换不再重建页面**：`App.vue` 中 `RouterView` 的 key 由 `$route.fullPath` 改为 `$route.path`。此前仅 `?week=` 变化也会触发 420ms 离场过渡并重建整页，导致周榜页按 `←` 后在过渡期间按 `→` 丢失键盘事件；现 ← / → 连按稳定，深链同步由页面内 `route.query.week` 监听保持。
- 版本号统一为 `0.9.0`（package.json、package-lock、页脚）。

### Data notes

- 数据文件与管线零改动：`chart.json`、`hot100_archive.json`、`streaming.json`、`songs.json`、`milestones.json` 与 v0.8 完全一致。
- 里程碑 810 条带日期事件中 507 条具备周数（S1 4 / S2 150 / S3 353；阈值 1–13 億分布 173 / 99 / 62 / 52 / 44 / 22 / 20 / 14 / 9 / 6 / 4 / 1 / 1；最大周数 414），303 条待补全保持 `—`。

## [0.8.0] - 2026-12-16

### Added

- **Hot 100 历史归档回溯至 2022-01-05**：窗口 103 → **259 周**（2022-01-05 → 2026-12-16），与 Streaming Songs 同窗、无缺口；259 周 × 100 行官方逐周数据（名次 / 点数 / 上期排位 / 官方 NEW / chart-in）全部入归档，259/259 周均有 50 行点数。
- **`hot100_archive.json`（schema 1，622,692 B）**：逐周归档从 `chart.json` 拆出为独立文件（`{ schema, dates, song_ids, weeks }`），仅由 `archive.ts` 引入并随 `/charts` 懒加载（`ChartsPage-*.js` 635.68 kB / gzip 204.42 kB），首屏不下载。
- 数据快照：Hot 100 有轨迹单曲 1,397 → **2,931 首**（25,900 行在榜记录）；`songs.json` 2,243 → **3,546 首**（615 首仅状态/事件）；双榜在榜 1,421 首；148 首冠军曲（アイドル / YOASOBI 22 周、Bling-Bang-Bang-Born / Creepy Nuts 19 周、IRIS OUT / 米津玄師 14 周）；窗口满勤 259 周：点描の唄、水平線、怪獣の花唄。
- 文档 20；`.preview/prefetch_hot100.py`（并行补抓 + 单页校验）；`.preview/smoke_v08.mjs`（65 项全部通过）。

### Changed

- `scripts/fetch_seed_data.py`：`WINDOW_START = "2022-01-05"`；`chart.json` 升 **schema 3**（移除 `archive` 字段）；新增写出 `hot100_archive.json`。
- `src/lib/types.ts`：`ChartData` 去掉 `archive`，新增 `Hot100ArchiveData`；`src/lib/archive.ts` 改为直接引入 `hot100_archive.json`。
- 周榜页 259 根周轨道、`#/charts?week=2022-01-05` 深链第 1 周（一途 / King Gnu）；单曲页 Hot 100 轨迹横轴 259 周（怪獣の花唄 259 行周记录）；首页 / 页眉 / 页脚 / 方法页周数与 2,931 首有轨迹单曲自动更新。
- 版本号统一为 `0.8.0`（package.json、package-lock、页脚）。

### Data notes

- 官方并列页 `2023-11-22` 两首 #69（ハッピーエンド、向日葵）并跳过 #70，按官方原值保留；次日官方「前回」对其中一首写 70，属官网原值差异，不改写。
- 810 条里程碑事件 / 507 条可算周数 / 303 条待补全保持不变；全部事件 `song_id` 落在 `songs.json`。

### Known limitations

- 主 chunk `index-*.js` 2,705.69 kB（gzip 457.13 kB）仍超 1200 kB 警告线，主要来自 `songs.json`（1,859,152 B）；后续可把 `songs.json` 也改为按需加载。

## [0.7.0] - 2026-12-16

### Added

- **Streaming Songs 周榜成为一等数据**：`streaming.json`（schema 1，903,516 B）收录 2022-01-05 → 2026-12-16 共 **259 周** × 100 行的官方归档（名次 / 上期排位 / 官方 NEW / 官方 chart-in）、258 条周脉冲、1,493 首曲目窗口事实（峰值 / 峰值周 / 首次与最近在榜 / 最长连续 / 回榜 / Top3 / Top10）与最新周 100 行；ID 与 Hot 100 共用 `song_id()`。
- **`/streaming` 流媒周榜页**：259 周轨道（柱高 = 当周新进，不触发周构建）、← → 按钮 / 键盘切周 / 深链 `#/streaming?week=YYYY-MM-DD`、摘要条（新进 / 离开 / Top 10 留存 / 换手率）、Rank Skyline、100 行完整周榜（PEAK / WKS / MOVE / 259 周 TRACE）、搜索与筛选（全部 / 前十 / 新进）。
- **`src/lib/streaming.ts`**：`streamingWeekAt(index)` 按周懒构建并缓存，`streamingSparkline(id)` 稀疏 → dense 轨迹，`streamingFact / streamingRows / streamingTrace`；独立懒加载 chunk `streaming-*.js`（905.67 kB / gzip 218.15 kB），主包不引入 `streaming.json`。
- **单曲页整合**：新增「流媒体周榜轨迹」区块（`RankChart` + 流媒体周记录 + FACTS 侧卡 + 峰值周「看该周榜 →」）；`heroStats` 在 Hot 100 与 Streaming Songs 间自动切换；流媒体专属单曲（574 首，如 ヨワネハキ）可打开单曲页并使用流媒体轨迹渲染 3D `RankHelixScene`。
- 导航新增「流媒榜 / Streaming」（桌面 + 移动共 5 项）；首页 Hero 新增流媒榜入口；搜索面板首次打开时动态加载流媒体曲库（新增 `PEAK #N` 展示分支）。
- 方法页新增「02 流媒体周榜」小节（3 张数据源卡、259 周 / 1,493 首 / 单周 100 行 / chart-in 原值），后续小节顺延至 07。
- 文档 19；`.preview/smoke_v07.mjs`（57 项全部通过）。

### Changed

- **Hot 100 窗口顺延至 103 周**（2025-01-01 → 2026-12-16）：新增最新周（21 首新进、21 首离开、Top 10 留存 5 席，#1 KEY TERUYA2 〜キテルヤツ〜 / KEY TO LIT）；`songs.json` 2,231 → 2,243 首（1,397 首带轨迹）。
- **里程碑周数补全**：`streaming_window` 2024-07-31 → 2022-01-05（124 → 259 周）；带周数事件 372 → **507**（`official_stated` 13 / `official_chart` 212 / `computed_chart` 282），未解析 438 → 303（`never_on_streaming_chart_in_window` 375 → 285、`first_stream_appearance_after_event` 27 → 18、`chart_page_not_published` 36 → 0）。
- 管线 `fetch_seed_data.py`：`WINDOW_END / STREAMING_START / STREAMING_END` 推进到 2026-12-16，`parse_streaming_chart()` 增 `previous_rank / is_new`；新增 `streaming_page_url()`、`fetch_streaming_window()`（缓存优先、校验页面公开日期）、`build_streaming_payload()`；`main()` 第 3 步先补窗口再建索引，第 5 步写出 `streaming.json`。
- 周榜页 Hero 周数文案改为动态 `chart.coverage.weeks_in_window`；版本号统一为 `0.7.0`（package.json、package-lock、页脚）。

### Known limitations

- 主 chunk 1,971.98 kB（gzip 368.05 kB）仍超 1200 kB 警告线；`chart / songs / milestones` 三份 JSON 后续可改为运行时按需加载。
- 旧 `smoke_v06.mjs` / `smoke_v05.mjs` 中硬编码的 102 周与 2026-12-09 断言随窗口推进失效，以 `smoke_v07.mjs` 为准。

## [0.6.0] - 2026-12-16

### Added

- **日间模式成为默认主题**：`index.html` 内联启动脚本在首帧前读取 `localStorage['bb-atlas-theme']`（缺省 `light`），写入 `<html data-theme>` 并同步 `theme-color`；页头新增主题切换按钮，暗色选择持久化到下次访问。
- 双套主题 token：`main.css` 提供 `:root`（日间）与 `:root[data-theme="dark"]`（暗色），新增 `--panel-2 / --overlay / --hover / --chip / --grid-line / --track / --thumb / --shadow / --text-gradient` 等语义 token，页面与组件硬编码颜色改为引用 token。
- Three.js 场景日间舞台：`.hero-visual / .scene-wrap / .song-visual` 在日间模式下保留深色舞台底与辉光，加色混合的网格、粒子与发光元素在浅底上保持可读；场景材质与交互不变。
- 文档 18：双主题与文案呈现优化；`.preview/smoke_v06.mjs`（39 项，桌面 + 移动）、`.preview/stage_v06.mjs`（日间 3D 舞台截图）。

### Changed

- **全站文案正向化**：移除边界、缺失与禁止类强调表述；空态与占位改为中性指引，占位统一显示 `—`；方法页只保留允许的口径分组。
- **页面标题名词化**：Hero、区块与侧卡标题统一为名词性短语（如「流媒体里程碑索引」「周数事件库」「档位分布」「统计口径」「数据概览」）。
- 版本号统一为 `0.6.0`（package.json、package-lock、页脚）。

### Known limitations

- 主 chunk 1,958.71 kB（gzip 364.54 kB）；三份 JSON 后续可改为运行时按需加载。
- 2026-12-16 周报的 36 条事件待下期 Streaming Songs 周榜发布后重跑管线补全周数。

## [0.5.0] - 2026-12-16

### Added

- **Hot 100 周榜页支持窗口内全部 102 周切换**：点击时间轨道（102 根柱，柱高 = 当周新进曲数）、← / → 按钮、键盘 `←` / `→`；URL 深链 `#/charts?week=YYYY-MM-DD`（最新周保持 `#/charts`），浏览器前进后退可用；移动端轨道横向滚动并自动居中选中周。
- `chart.json` 新增 `archive` 字段（schema 2 向后兼容）：102 周 × 100 行的官方逐周字段 `[songIndex, rank, points, previous_rank, is_new, weeks_on_chart]`；管线新增每周 100 行硬校验。`chart.json` 83 KB → 327,770 B（gzip 91,392 B），主 chunk gzip 284 → 364 kB。
- 新模块 `src/lib/archive.ts`：展开 `weekCharts`（官方脉冲 summary、points_published、new_count）与轨道月份分段 `monthSegments`。
- 周榜页随周联动：Hero 标题（最新「本周 100 个位置。」/ 归档「第 N 周 100 个位置。」）、日期卡片（PUBLISHED / ARCHIVE WEEK、ISO 周号、ENTRIES / POINTS / NEW / WEEKS、「回到最新 ↩」）、摘要条、Rank Skyline、完整周榜 100 行、筛选项计数、官方原始页历史链接、`document.title`；切换动画与 `prefers-reduced-motion` 降级。
- 单曲页 FACTS「峰值周」新增「看该周榜 →」，直达该单曲峰值周的周榜归档。
- 文档 17：周榜归档与交互增强；`.preview/smoke_v05.mjs`（32 项，桌面 + 移动）。

### Changed

- 周榜每行 WKS / MOVE / NEW 从「仅最新周」变为**全部 102 周均为官方页面原始字段**（累计在榜周数、上期排位、官方 NEW 徽标）；放弃此前用 `songs.json` trace 差集反推的方案——实测 4 个周因标题转写差异（如 `Hachik? / 藤井風`）与官方 NEW 矛盾。
- 周切换状态改为本地 `selectedIndex` 同步驱动界面、`router.replace` 镜像到 URL，修复首版经路由 query 往返导致的 200–300 ms DOM 更新延迟。

### Fixed

- 修复周榜长表粘性表头错位：`.rank-table-wrap` 由 `overflow: hidden` 改为 `overflow: clip`，表头不再下移 84px 压在首行上，滚动中段稳定吸附在 `top: 84px`。
- 版本号统一为 `0.5.0`（package.json、页脚）。

### Known limitations

- 归档仅覆盖 2025-01-01 → 2026-12-09 窗口；更早历史周未回溯。
- 主 chunk 升至 1,957.61 kB（gzip 364.24 kB）；后续应把数据 JSON 改为运行时按需加载。
- 第 1 周（2025-01-01）无上一周脉冲，EXITS / TOP 10 RETENTION 显示 `—`，NEW 取官方 is_new 计数。

## [0.4.0] - 2026-12-16

### Added

- **Hot 100 窗口从 8 周扩到 102 周**（2025-01-01 → 2026-12-09）：沿 `＜ LastWeek` 链回溯，周差 ≠ 7 天直接抛异常；`chart.json` 升 schema 2，新增 `coverage.weeks_in_window / window_from / window_to`、`entries[].sparkline`（102 周 dense）、`weekly[101]` 周脉冲（new / exits / top10_retention / turnover，无点数汇总）。
- **周报突破事件管线**：`search/dailynews.json?search_word=ストリーミングまとめ` 106 篇周报，状态机解析 804 条（1 篇标题与正文数量不符以正文为准），去重后与 13 条 FEATURED 合并为 **810 条**带日期事件；日期优先取 `集計期間` 结束日 + 3 天，其次 `YYYY年M月D日公開`，再次按发布日推周三。
- **Streaming Songs 124 周锚点**（2024-07-31 → 2026-12-09）：解析 `チャートイン：N`，按「精确 (title, artist) → 全期唯一标题 → 去括号唯一」匹配。
- **周数解析链**：`official_stated` 13 / `official_chart` 207 / `computed_chart` 152 / 未解析 438（`never_on_streaming_chart_in_window` 375、`first_stream_appearance_after_event` 27、`chart_page_not_published` 36），恒等式校验 207 ok / 0 mismatched。
- **里程碑页新增「周数事件库」**：13 档阈值覆盖率条、搜索、4 个证据过滤器（全部 / 官方证据 / 在榜周推算 / 无周数）、阈值与 regime 下拉、16 条一页的事件表（51 页），默认显示官方证据 220 条。
- 单曲页事件列表改为自写行：周数或 `— / NO WEEKS`、basis 说明、regime、周报/单曲稿徽标、原文外链；FACTS 侧卡新增窗口内首次/最近在榜、峰值周、最长连续、回榜、Top3/Top10、点数覆盖。
- `isoWeekNumber()`（ISO-8601 周号）；文档 16（v0.4 数据扩展与覆盖率报告）；docs/14、docs/05 增加 v0.4 实现注记。
- `.preview/smoke_v04.mjs`：本地 preview + Playwright 桌面/移动双视口 20 组检查。

### Changed

- `songs.json` 升 schema 2：2,231 首（1,385 首稀疏 `trace` + 846 首轻量），聚合字段改为 `peak / peak_date / weeks_in_window / weeks_on_chart / top3_weeks / top10_weeks / longest_run / reentries / points_max / points_available_weeks` 等；`milestones.json` 升 schema 2（`summary` / `regimes` / `featured` 13 / `events` 810 / `status` 1,050）。
- 首页、周榜、页头页脚全部改为读取动态窗口（`WEEK 50 / WINDOW 102 WEEKS`），周榜筛选项动态为 全部 100 / 有点数 50 / 新进 17。
- 密集轨迹图表适配 102 周：`RankChart` 最多 7 个刻度，`PointsTrace` 隐藏值标签与缺失 `—` 文本，`RankSparkline` 写入动态 aria-label。
- 方法论页 index 06 改为「数据边界」6 格：窗口 102 周、轨迹歌曲 1,385、事件 810、可算周数 372、专题状态 1,050、锚点 124 周。
- 周报事件 `cohort = "unknown"`，仅 FEATURED 保留 `new_release / catalog`；`computed_span` / `computed_release` 本期未启用。

### Fixed

- 周号计算改用 ISO-8601 周号：2026-12-09 显示为第 50 周（旧算法给出 49）。
- 里程碑事件表默认筛选「官方证据」，避免首屏被 2026-12-16 的 36 条待发布事件（`—`）占满。

### Known limitations

- 2026-12-16 周报的 36 条事件因该期 Streaming Songs 周榜尚未发布暂无周数，下周重跑管线可解析。
- 锚点窗口起点 2024-07-31 之前首秀的老歌（375 + 27 条）无法读到官方 `チャートイン`，保持未解析。
- 仍不统计总点数、平均、份额、HHI/Gini/熵；点数只做单曲自身轨迹与合格 cohort。
- 主 chunk 1.71 MB（gzip 284 kB），Vite 体积警告未处理。

## [0.3.0] - 2026-12-15

### Added

- Vue 3.5 + Vite 7 + TypeScript 首版应用：首页、周榜、里程碑、单曲档案、统计口径、404 六个路由。
- Three.js 场景：黑胶奇点（首页）、发光阶梯（里程碑）、Rank Orbit（单曲）。
- 设计系统：深色底、铬银文字、洋红/青色霓虹、玻璃面板、噪点网格、滚动进度、光标辉光、页面转场、reduced-motion。
- 8 周真实 Hot 100 种子数据（2026-10-21—2026-12-09）：100 行/周、前 50 名点数、17 首新进/17 首离开。
- 227 首单曲档案（217 首轨迹）、1,050 首官方里程碑状态、13 条官方周数事件。
- `scripts/fetch_seed_data.py`：标准库抓取、4 次重试、递增退避、HTML 缓存、JSON 产出。
- 搜索面板：227 首单曲 + 1,050 条里程碑。
- `.github/workflows/deploy.yml`：typecheck + build + GitHub Pages 部署。
- 文档 15：首版实现与验收。

### Changed

- 首页从「排行榜首页」改为「数据图谱入口」：只展示周榜脉冲、Top 10、S2 官方周数样本和口径。
- 周榜表保留 51–100 名名次，点数显示 `—`；不补零、不估算。
- 里程碑页按 S1/S2/S3 分组展示官方周数，组内排序、跨组不排名。
- 单曲页把「状态」与「事件」分开：有日期才画实心阶梯，只有最高档则画空心阶梯。

### Fixed

- 修复日期格式化的时区偏移：`2026-12-09` 不再显示为 `2026-12-08`。
- 修复里程碑列表 `RouterLink` 内嵌套 `<a>` 的非法结构；来源链接移到选中面板与单曲页。
- 修复黑胶场景绕 Y 轴整圈旋转导致移动端出现「侧视椭圆」的问题；改为盘面内旋转 + 轻微摆动。
- 修复 `SongCover` 首字使用百分比字号导致过小的问题；改用容器查询单位 `cqw`。
- 修复无轨迹单曲仍渲染空周记录表的问题。
- 修复 favicon 在 Pages 子路径下可能失效的问题，改用 `%BASE_URL%`。
- 修复 `HomePage` 未使用导入导致的 typecheck 失败。

### Known limitations

- 仅 8 周种子窗口，不是 2008 年以来的全量历史；全量管线尚未接入。
- 官方专题页没有日期，1,050 首中只有 13 首有可核实的官方周数事件；其余只显示最高档空心阶梯。
- 点数只覆盖前 50 名；不做总点数、平均点数、份额、HHI/Gini/熵。
- 未做浏览器自动化回归（仅本地 1440px / 390px 截图与 console 检查）；未做 Lighthouse/真机性能验收。
- GitHub Pages 已通过 GitHub Actions 完成首次线上部署。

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