<script setup lang="ts">
import { onMounted } from 'vue'
import { chart, chartedSongCount, milestones, regimeMeta } from '@/lib/data'
import { formatDate, formatNumber } from '@/lib/format'

const basisItems = [
  {
    id: 'official_stated',
    label: '官方明示',
    jp: 'official_stated',
    text: '单曲稿原文直接写「チャートインN週目」。置信度最高，13 条 featured 均以此为准。',
    tone: 'hot',
  },
  {
    id: 'official_chart',
    label: '突破周在榜数',
    jp: 'official_chart',
    text: '突破当周的 Streaming Songs 周榜显示「チャートイン：N」。同一周报里的 1 億→N億 事件几乎都落在这里。',
    tone: 'cold',
  },
  {
    id: 'computed_chart',
    label: '在榜周推算',
    jp: 'computed_chart',
    text: '突破周不在榜时，取该曲最近一次官方在榜周的 chart-in。chart-in 只在在榜周递增、缺周不涨；本期用官方在榜事件反推 207/207 一致。',
    tone: 'amber',
  },
  {
    id: 'computed_span',
    label: '日历跨度',
    jp: 'computed_span',
    text: '首周与突破周的日历差，除以 7 后加 1；允许中间有缺周。本期未启用为默认口径。',
    tone: 'violet',
  },
  {
    id: 'computed_release',
    label: '发行起算',
    jp: 'computed_release',
    text: '从发行日到突破周计算；只能和同口径比较，不能混入 chart-in。本期未启用为默认口径。',
    tone: 'mint',
  },
]

function basisCount(id: string) {
  return milestones.summary.basis.find((item) => item.basis === id)?.count ?? 0
}

const regimes = [
  { ...regimeMeta.S1, id: 'S1', from: '2017.01', to: '2021.06' },
  { ...regimeMeta.S2, id: 'S2', from: '2021.06', to: '2025.06' },
  { ...regimeMeta.S3, id: 'S3', from: '2025.07', to: '现在' },
]

onMounted(() => {
  document.title = '统计口径与方法 · J-Chart Atlas'
})
</script>

<template>
  <div class="page method-page">
    <section class="method-hero">
      <div class="container">
        <div class="method-hero-grid">
          <div>
            <span class="eyebrow is-hot">METHODOLOGY / READ ME FIRST</span>
            <h1 class="display-lg">
              先读口径，<br />
              再看<span class="cold-text">榜单</span>。
            </h1>
            <p class="section-lede">
              这不是一个「谁总分更高」的站。Billboard JAPAN 只公开 Hot 100 前 50 名综合点数，
              任何总点数、平均点数、份额、HHI 都会把未公开误读为零。我们只做能复核的事。
            </p>
          </div>
          <div class="method-index panel">
            <span class="eyebrow">ON THIS PAGE</span>
            <a href="#source">01 / 数据源</a>
            <a href="#points">02 / 点数只做轨迹</a>
            <a href="#weeks">03 / 五种周数</a>
            <a href="#regime">04 / 统计制度断点</a>
            <a href="#status">05 / 状态与事件</a>
            <a href="#seed">06 / 数据边界</a>
          </div>
        </div>
      </div>
    </section>

    <section id="source" class="method-section">
      <div class="container method-section-grid">
        <div class="method-section-label">
          <span>01</span>
          <h2>数据源</h2>
        </div>
        <div class="method-content">
          <p class="lead">
            周榜来自 Billboard JAPAN 的服务端渲染 HTML，没有公开 JSON API。我们保存原始 HTML，
            解析后写成静态 JSON；页面不依赖运行时爬取。
          </p>
          <div class="source-grid">
            <a :href="chart.source_root" target="_blank" rel="noreferrer" class="source-card">
              <span>CHART</span>
              <strong>JAPAN HOT 100</strong>
              <small>每周 100 行 · 前 50 名有点数 · {{ formatDate(chart.date) }}</small>
            </a>
            <a :href="milestones.source" target="_blank" rel="noreferrer" class="source-card">
              <span>MILESTONE</span>
              <strong>ストリーミング1億回突破曲一覧</strong>
              <small>{{ formatNumber(milestones.summary.songs) }} 曲 · {{ formatNumber(milestones.summary.artists) }} 位艺人 · 只列最高档</small>
            </a>
          </div>
          <div class="fact-strip">
            <div><span>HOT 100 ROWS</span><strong>{{ chart.coverage.entries }}</strong></div>
            <div><span>POINTS PUBLISHED</span><strong>{{ chart.coverage.points_published }}</strong></div>
            <div><span>WINDOW WEEKS</span><strong>{{ chart.coverage.weeks_in_window }}</strong></div>
            <div><span>DATED EVENTS</span><strong>{{ formatNumber(milestones.summary.events) }}</strong></div>
          </div>
        </div>
      </div>
    </section>

    <section id="points" class="method-section alt">
      <div class="container method-section-grid">
        <div class="method-section-label">
          <span>02</span>
          <h2>点数只做轨迹</h2>
        </div>
        <div class="method-content">
          <p class="lead">
            点数可以画一首歌自己的形状，但不能拿来加总。51–100 名没有公开点数，缺失不是 0。
          </p>
          <div class="do-dont">
            <div class="do-card">
              <span class="badge badge-mint">ALLOWED</span>
              <ul>
                <li>单曲自身随时间的点数轨迹</li>
                <li>单曲自身指数：首周 = 100</li>
                <li>同窗口、同 regime、覆盖率 100%、最多 12 首的 cohort 形状对比</li>
              </ul>
            </div>
            <div class="dont-card">
              <span class="badge badge-hot">NOT ALLOWED</span>
              <ul>
                <li>总点数、平均点数、生涯总点数</li>
                <li>本周市场总点数、点数份额</li>
                <li>基于点数的 HHI、Gini、熵、总点数排行榜</li>
              </ul>
            </div>
          </div>
          <blockquote>
            「未公开」是一个事实，不是零。把缺失补零，是最常见的数据造假。
          </blockquote>
        </div>
      </div>
    </section>

    <section id="weeks" class="method-section">
      <div class="container method-section-grid">
        <div class="method-section-label">
          <span>03</span>
          <h2>五种周数</h2>
        </div>
        <div class="method-content">
          <p class="lead">
            「破亿用了多少周」至少有五种算法。它们不是同一个变量，不能放进同一张速度表。
          </p>
          <div class="basis-grid">
            <article v-for="item in basisItems" :key="item.id" class="basis-card" :class="`tone-${item.tone}`">
              <span class="basis-code">{{ item.jp }}</span>
              <h3>{{ item.label }}</h3>
              <p>{{ item.text }}</p>
            </article>
          </div>
          <div class="rule-box">
            <span>COMPARISON RULE</span>
            <p>
              比较键为 <code>threshold × regime × weeks_family × cohort</code>。任一不同，就不进同一张图。
              <code>chart_in</code> 家族包含 official_stated / official_chart / computed_chart；
              <code>calendar_span</code> 与 <code>since_release</code> 各自独立。
            </p>
          </div>
        </div>
      </div>
    </section>

    <section id="regime" class="method-section alt">
      <div class="container method-section-grid">
        <div class="method-section-label">
          <span>04</span>
          <h2>统计制度断点</h2>
        </div>
        <div class="method-content">
          <p class="lead">
            流媒体累计的统计范围变过两次。跨断点的「最快破亿」不是速度差异，而是口径差异。
          </p>
          <div class="regime-table">
            <div v-for="regime in regimes" :key="regime.id" class="regime-row">
              <span class="regime-id">{{ regime.id }}</span>
              <span class="regime-period">{{ regime.from }} — {{ regime.to }}</span>
              <strong>{{ regime.scope }}</strong>
              <p>{{ regime.note }}</p>
            </div>
          </div>
          <p class="fine-print">
            2021-06-30 起统计对象由前 100 扩大到前 300；2025-07 起把榜外歌曲也纳入累计。
            本站不会输出跨 S1/S2/S3 的「史上最快」结论。
          </p>
        </div>
      </div>
    </section>

    <section id="status" class="method-section">
      <div class="container method-section-grid">
        <div class="method-section-label">
          <span>05</span>
          <h2>状态与事件</h2>
        </div>
        <div class="method-content">
          <p class="lead">
            官方专题页说「最高到过几亿」，新闻文章说「哪一周突破」。这是两种不同的证据。
          </p>
          <div class="status-compare">
            <div>
              <span class="badge badge-amber">STATUS</span>
              <h3>已突破，但日期未知</h3>
              <p>来自 {{ formatNumber(milestones.summary.songs) }} 首专题索引。UI 画空心阶梯，写「日期未公布」，不生成假日期。</p>
            </div>
            <div>
              <span class="badge badge-mint">EVENT</span>
              <h3>有日期，可算周数</h3>
              <p>
                来自 {{ milestones.summary.articles.featured }} 篇单曲稿与 {{ milestones.summary.articles.weekly_surveys }}
                篇《ストリーミングまとめ》周报：{{ formatNumber(milestones.summary.events) }} 条带日期事件，其中
                {{ formatNumber(milestones.summary.events_with_weeks) }} 条算出了周数。
              </p>
            </div>
          </div>
          <div class="evidence-line">
            <span>EVIDENCE PRIORITY</span>
            <p>
              官方明示周数（{{ basisCount('official_stated') }}）→ 突破周官方在榜数（{{ basisCount('official_chart') }}）→
              在榜周推算（{{ basisCount('computed_chart') }}）。三者同属 chart-in 家族，但优先用更强证据；日历跨度与发行起算单独成家，不混用。
            </p>
          </div>
        </div>
      </div>
    </section>

    <section id="seed" class="method-section alt">
      <div class="container method-section-grid">
        <div class="method-section-label">
          <span>06</span>
          <h2>数据边界</h2>
        </div>
        <div class="method-content">
          <p class="lead">
            这是可审计的公开数据快照，不是全量历史。页面把边界写清楚，避免把样本当成全集。
          </p>
          <div class="boundary-grid">
            <div>
              <span>周榜窗口</span>
              <strong>{{ chart.coverage.weeks_in_window }} 周</strong>
              <p>{{ chart.coverage.window_from }} 至 {{ chart.coverage.window_to }}</p>
            </div>
            <div>
              <span>轨迹歌曲</span>
              <strong>{{ formatNumber(chartedSongCount) }} 首</strong>
              <p>窗口内至少上榜 1 周的歌曲</p>
            </div>
            <div>
              <span>带日期突破事件</span>
              <strong>{{ formatNumber(milestones.summary.events) }} 条</strong>
              <p>
                {{ milestones.summary.articles.featured }} 篇单曲稿 +
                {{ milestones.summary.articles.weekly_surveys }} 篇周报解析
              </p>
            </div>
            <div>
              <span>其中可算周数</span>
              <strong>{{ formatNumber(milestones.summary.events_with_weeks) }} 条</strong>
              <p>
                stated {{ basisCount('official_stated') }} · chart {{ basisCount('official_chart') }} · computed
                {{ basisCount('computed_chart') }}
              </p>
            </div>
            <div>
              <span>专题状态</span>
              <strong>{{ formatNumber(milestones.summary.songs) }} 首</strong>
              <p>只证明最高档，不生成日期</p>
            </div>
            <div>
              <span>在榜锚点窗口</span>
              <strong>{{ milestones.summary.streaming_window.weeks }} 周</strong>
              <p>
                Streaming Songs 周榜 {{ milestones.summary.streaming_window.from }} →
                {{ milestones.summary.streaming_window.to }}
              </p>
            </div>
          </div>
          <div class="compliance-note">
            <span>COMPLIANCE / 非商业</span>
            <p>
              本站不转载榜单正文与封面，只展示事实字段与短引；公开构成指标最多展示前 20 名；
              署名 Billboard JAPAN；收到权利人异议将及时下架相关内容。
            </p>
          </div>
        </div>
      </div>
    </section>

    <section class="method-cta">
      <div class="container method-cta-inner">
        <div>
          <span class="eyebrow is-hot">NOW READ THE DATA</span>
          <h2 class="display-md">口径清楚了，<br />再进入星系。</h2>
        </div>
        <div class="method-cta-actions">
          <RouterLink to="/charts" class="btn btn-primary">浏览周榜</RouterLink>
          <RouterLink to="/milestones" class="btn btn-ghost">打开里程碑</RouterLink>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.method-page {
  padding-top: 112px;
}

.method-hero {
  padding-top: clamp(34px, 5vw, 72px);
  padding-bottom: clamp(38px, 6vw, 80px);
}

.method-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(280px, 0.85fr);
  gap: clamp(32px, 6vw, 100px);
  align-items: end;
}

.method-hero .display-lg {
  margin-top: 20px;
}

.method-hero .section-lede {
  margin-top: 24px;
}

.method-index {
  display: flex;
  flex-direction: column;
  gap: 0;
  padding: 22px 24px;
}

.method-index .eyebrow {
  margin-bottom: 12px;
}

.method-index a {
  padding: 9px 0;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.05em;
  transition: color var(--motion-fast);
}

.method-index a:hover {
  color: var(--cyan);
}

.method-section {
  border-top: 1px solid var(--line-soft);
  padding-block: clamp(54px, 7vw, 92px);
}

.method-section.alt {
  background: rgba(7, 9, 16, 0.4);
}

.method-section-grid {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr);
  gap: clamp(28px, 6vw, 96px);
  align-items: start;
}

.method-section-label {
  position: sticky;
  top: 112px;
}

.method-section-label > span {
  color: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.12em;
}

.method-section-label h2 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.04em;
}

.method-content {
  max-width: 940px;
}

.method-content .lead {
  max-width: 760px;
  color: var(--chrome-200);
  font-size: clamp(17px, 1.9vw, 23px);
  font-weight: 500;
  line-height: 1.7;
  letter-spacing: -0.02em;
}

.source-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 28px;
}

.source-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: rgba(232, 236, 244, 0.02);
  transition:
    border-color var(--motion-fast),
    background var(--motion-fast);
}

.source-card:hover {
  border-color: var(--line-strong);
  background: rgba(232, 236, 244, 0.045);
}

.source-card > span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.source-card strong {
  color: var(--chrome-100);
  font-size: 13px;
  font-weight: 500;
}

.source-card small {
  color: var(--chrome-500);
  font-size: 9px;
  line-height: 1.6;
}

.fact-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0;
  margin-top: 28px;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}

.fact-strip > div {
  padding: 14px 16px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.fact-strip span {
  display: block;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.1em;
}

.fact-strip strong {
  display: block;
  margin-top: 3px;
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 500;
  letter-spacing: -0.05em;
}

.do-dont {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 28px;
}

.do-card,
.dont-card {
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: rgba(232, 236, 244, 0.02);
}

.do-card {
  border-color: rgba(61, 255, 181, 0.14);
}

.dont-card {
  border-color: rgba(255, 45, 111, 0.14);
}

.do-card ul,
.dont-card ul {
  margin: 16px 0 0;
  padding-left: 16px;
  color: var(--chrome-400);
  font-size: 11px;
  line-height: 1.9;
}

.do-card li::marker {
  color: var(--mint);
}

.dont-card li::marker {
  color: var(--magenta);
}

blockquote {
  margin: 34px 0 0;
  padding: 20px 0 20px 24px;
  border-left: 2px solid var(--magenta);
  color: var(--chrome-200);
  font-family: var(--font-display);
  font-size: clamp(20px, 2.6vw, 30px);
  font-weight: 500;
  letter-spacing: -0.03em;
  line-height: 1.5;
}

.basis-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 28px;
}

.basis-card {
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: rgba(232, 236, 244, 0.018);
  border-top-color: var(--accent);
}

.tone-hot {
  --accent: var(--magenta);
}
.tone-cold {
  --accent: var(--cyan);
}
.tone-amber {
  --accent: var(--amber);
}
.tone-violet {
  --accent: #b69cff;
}
.tone-mint {
  --accent: var(--mint);
}

.basis-card:last-child:nth-child(odd) {
  grid-column: 1 / -1;
}

.basis-code {
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
}

.basis-card h3 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.03em;
}

.basis-card p {
  margin-top: 8px;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.75;
}

.rule-box,
.evidence-line {
  margin-top: 24px;
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: rgba(53, 230, 255, 0.025);
}

.rule-box > span,
.evidence-line > span {
  color: var(--cyan);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.rule-box p,
.evidence-line p {
  margin-top: 7px;
  color: var(--chrome-400);
  font-size: 10px;
  line-height: 1.8;
}

.rule-box code {
  color: var(--cyan-soft);
  font-family: var(--font-mono);
  font-size: 9px;
}

.regime-table {
  margin-top: 28px;
  border-top: 1px solid var(--line);
}

.regime-row {
  display: grid;
  grid-template-columns: 42px 140px 170px minmax(0, 1fr);
  gap: 18px;
  align-items: baseline;
  padding: 16px 0;
  border-bottom: 1px solid var(--line-soft);
}

.regime-id {
  color: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
}

.regime-period {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
}

.regime-row strong {
  color: var(--chrome-200);
  font-size: 11px;
  font-weight: 500;
}

.regime-row p {
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.7;
}

.fine-print {
  margin-top: 16px;
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.8;
}

.status-compare {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 28px;
}

.status-compare > div {
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: rgba(232, 236, 244, 0.02);
}

.status-compare h3 {
  margin-top: 14px;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.03em;
}

.status-compare p {
  margin-top: 8px;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.75;
}

.boundary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0;
  margin-top: 28px;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}

.boundary-grid > div {
  padding: 16px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.boundary-grid span {
  display: block;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.1em;
}

.boundary-grid strong {
  display: block;
  margin-top: 6px;
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 20px;
  font-weight: 500;
  letter-spacing: -0.04em;
}

.boundary-grid p {
  margin-top: 4px;
  color: var(--chrome-500);
  font-size: 9px;
  line-height: 1.5;
}

.compliance-note {
  margin-top: 24px;
  padding: 16px 18px;
  border: 1px solid rgba(255, 179, 71, 0.16);
  border-radius: 10px;
  background: rgba(255, 179, 71, 0.03);
}

.compliance-note span {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.compliance-note p {
  margin-top: 7px;
  color: var(--chrome-400);
  font-size: 10px;
  line-height: 1.8;
}

.method-cta {
  padding-block: clamp(60px, 8vw, 110px);
}

.method-cta-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 40px;
}

.method-cta h2 {
  margin-top: 16px;
}

.method-cta-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

@media (max-width: 900px) {
  .method-page {
    padding-top: 96px;
  }

  .method-hero-grid,
  .method-section-grid {
    grid-template-columns: 1fr;
  }

  .method-index {
    max-width: 420px;
  }

  .method-section-label {
    position: static;
    display: flex;
    align-items: baseline;
    gap: 12px;
  }

  .method-section-label h2 {
    margin-top: 0;
  }

  .method-cta-inner {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (max-width: 700px) {
  .source-grid,
  .do-dont,
  .basis-grid,
  .status-compare {
    grid-template-columns: 1fr;
  }

  .basis-card:last-child:nth-child(odd) {
    grid-column: auto;
  }

  .fact-strip,
  .boundary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .regime-row {
    grid-template-columns: 38px 1fr;
    gap: 6px 12px;
  }

  .regime-row strong,
  .regime-row p {
    grid-column: 2;
  }
}
</style>