<script setup lang="ts">
import { computed, onMounted } from 'vue'
import SectionHeading from '@/components/SectionHeading.vue'
import StatCard from '@/components/StatCard.vue'
import SongCover from '@/components/SongCover.vue'
import RankSparkline from '@/components/RankSparkline.vue'
import DeltaBadge from '@/components/DeltaBadge.vue'
import MilestoneLadderList from '@/components/MilestoneLadderList.vue'
import VinylScene from '@/components/VinylScene.vue'
import { chart, chartedSongCount, milestones } from '@/lib/data'
import { hot100Records } from '@/lib/rankings'
import { formatDate, formatNumber, isoWeekNumber } from '@/lib/format'

const top10 = computed(() => chart.entries.slice(0, 10))
const champion = computed(() => chart.entries[0])
const featuredS2 = computed(() =>
  milestones.featured
    .filter((event) => event.regime === 'S2')
    .sort((a, b) => a.weeks - b.weeks)
    .slice(0, 4),
)

const weeksCoverage = computed(() =>
  Math.round((milestones.summary.events_with_weeks / Math.max(milestones.summary.events, 1)) * 100),
)

const weekNumber = computed(() => isoWeekNumber(chart.date))

const championLine = computed(() => {
  const entry = champion.value
  if (!entry) return ''
  const move =
    entry.is_new || entry.previous_rank === null
      ? '新进空降第 1 名'
      : entry.previous_rank === 1
        ? '守住第 1 名'
        : `从第 ${entry.previous_rank} 名升至第 1 名`
  return `${entry.artist}「${entry.title}」${move}。右侧为近 ${chart.coverage.weeks_in_window} 周名次轨迹。`
})

const tickerItems = computed(() => {
  const items = chart.entries.slice(0, 5).map((entry) => {
    return `NO.${entry.rank} ${entry.title} / ${entry.artist}${entry.points ? ` / ${formatNumber(entry.points)} PTS` : ''}`
  })
  return [
    ...items,
    `${formatNumber(milestones.summary.songs)} STREAMING MILESTONES`,
    `${milestones.summary.artists} ARTISTS`,
    `${formatNumber(milestones.summary.events_with_weeks)} DATED WEEK COUNTS`,
    'SELF-TRACKED POINTS',
  ]
})

onMounted(() => {
  document.title = 'J-Chart Atlas · Billboard JAPAN 数据图谱'
})
</script>

<template>
  <div class="home">
    <section class="hero">
      <div class="hero-grid container-wide">
        <div class="hero-copy">
          <div class="hero-kicker">
            <span class="live-dot"></span>
            BILLBOARD JAPAN / DATA ATLAS
            <span class="hero-kicker-line"></span>
            <span>2008 → 2026</span>
          </div>

          <h1 class="hero-title">
            <span class="hero-jp">ビルボード</span>
            <span class="hero-en chrome-text">JAPAN<br />ATLAS</span>
          </h1>

          <p class="hero-lede">
            把十八年的榜单，<br />
            <em>折叠成一片星系。</em>
          </p>

          <p class="hero-sub">
            可复核的名次轨迹、流媒体里程碑与计算口径，按单曲自身脉络依次呈现。
          </p>

          <div class="hero-actions">
            <RouterLink to="/milestones" class="btn btn-primary">
              进入里程碑
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </RouterLink>
            <RouterLink to="/charts" class="btn btn-ghost">浏览本周 Hot 100</RouterLink>
            <RouterLink to="/streaming" class="btn btn-ghost">浏览本周流媒榜</RouterLink>
            <RouterLink to="/artists" class="btn btn-ghost">浏览艺人图谱</RouterLink>
          </div>

          <div class="hero-meta">
            <span><i></i> CHART {{ formatDate(chart.date) }}</span>
            <span>WEEK {{ weekNumber }}</span>
            <span>WINDOW {{ chart.coverage.weeks_in_window }} WEEKS</span>
          </div>
        </div>

        <div class="hero-visual">
          <VinylScene />
          <div class="orbit-tag orbit-tag-top">
            <span>STREAMING</span>
            <strong>{{ formatNumber(milestones.summary.songs) }}</strong>
            <small>songs / 1億+</small>
          </div>
          <div class="orbit-tag orbit-tag-bottom">
            <span>MARKET SIGNAL</span>
            <strong>{{ chart.summary.new }}</strong>
            <small>new entries</small>
          </div>
        </div>
      </div>

      <div class="hero-side" aria-hidden="true">
        <span>SCROLL TO EXPLORE</span>
        <i></i>
        <span>35.6762° N / 139.6503° E</span>
      </div>

      <div class="hero-footer container-wide">
        <div class="hero-stat">
          <span>MILESTONE SONGS</span>
          <strong>{{ formatNumber(milestones.summary.songs) }}</strong>
        </div>
        <div class="hero-stat">
          <span>ARTISTS</span>
          <strong>{{ formatNumber(milestones.summary.artists) }}</strong>
        </div>
        <div class="hero-stat">
          <span>HOT 100 ENTRIES</span>
          <strong>{{ chart.coverage.entries }}</strong>
        </div>
        <div class="hero-stat">
          <span>POINTS TRACKED</span>
          <strong>{{ chart.coverage.points_published }}</strong>
        </div>
        <div class="hero-scroll">
          <span>↓</span>
          <span>向下探索</span>
        </div>
      </div>
    </section>

    <div class="ticker" aria-label="本周榜单摘要">
      <div class="ticker-track">
        <template v-for="copy in 2" :key="copy">
          <span v-for="item in tickerItems" :key="`${copy}-${item}`" class="ticker-item">
            {{ item }}
            <i></i>
          </span>
        </template>
      </div>
    </div>

    <section class="section">
      <div class="container">
        <SectionHeading
          index="01"
          :eyebrow="`WEEKLY PULSE / ${chart.date.replaceAll('-', '.')}`"
          tone="hot"
          link="/charts"
          link-label="打开完整周榜"
        >
          <template #title>
            本周<span class="hot-text">名次脉冲</span>
          </template>
          <template #description>
            新进 {{ chart.summary.new }} 首，换手 {{ Math.round(chart.summary.turnover * 100) }}%，Top 10 留住
            {{ chart.summary.top10_retention }} 席。
          </template>
        </SectionHeading>

        <div class="pulse-grid">
          <StatCard
            label="NEW ENTRIES / 新进"
            :value="chart.summary.new"
            suffix="首"
            accent="magenta"
            :meter="chart.summary.turnover * 100"
            :note="`换手率 ${(chart.summary.turnover * 100).toFixed(0)}% · 与上周 100 名对比`"
          />
          <StatCard
            label="TOP 10 RETENTION"
            :value="`${chart.summary.top10_retention}/10`"
            accent="cyan"
            :meter="chart.summary.top10_retention * 10"
            note="上周 Top 10 仍在 Top 10 的席位"
          />
          <StatCard
            label="POINTS TRACKED"
            :value="chart.coverage.points_published"
            accent="amber"
            :meter="chart.coverage.points_ratio * 100"
            note="综合点数随单曲轨迹展开"
          />
          <StatCard
            label="WEEKS TO MILESTONE"
            :value="formatNumber(milestones.summary.events_with_weeks)"
            suffix="条"
            accent="violet"
            :meter="weeksCoverage"
            :note="`${formatNumber(milestones.summary.events)} 条带日期突破事件中的周数样本占比`"
          />
        </div>
      </div>
    </section>

    <section class="section section-tight">
      <div class="container">
        <SectionHeading
          index="02"
          eyebrow="HOT 100 / THIS WEEK"
          link="/charts"
          link-label="查看 100 名"
        >
          <template #title>
            本周<span class="cold-text">冠军</span>
          </template>
          <template #description>
            {{ championLine }}
          </template>
        </SectionHeading>

        <div class="chart-table">
          <div class="chart-head">
            <span>RANK</span>
            <span></span>
            <span>SONG / ARTIST</span>
            <span>{{ chart.coverage.weeks_in_window }}W TRACE</span>
            <span class="align-right">POINTS</span>
            <span class="align-right">MOVE</span>
            <span></span>
          </div>
          <RouterLink
            v-for="entry in top10"
            :key="entry.id"
            :to="`/songs/${entry.id}`"
            class="chart-row"
          >
            <span class="rank" :class="{ 'is-first': entry.rank === 1 }">
              {{ String(entry.rank).padStart(2, '0') }}
            </span>
            <SongCover :title="entry.title" :artist="entry.artist" size="sm" :rank="entry.rank" />
            <span class="song">
              <strong>{{ entry.title }}</strong>
              <small>{{ entry.artist }}</small>
            </span>
            <span class="trace">
              <RankSparkline
                :values="entry.sparkline"
                :width="108"
                :height="30"
                :color="entry.rank === 1 ? 'var(--magenta)' : 'var(--cyan)'"
              />
            </span>
            <span class="points">
              <strong>{{ formatNumber(entry.points) }}</strong>
              <small>PTS</small>
            </span>
            <DeltaBadge :delta="entry.delta" :is-new="entry.is_new" />
            <svg class="row-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>
      </div>
    </section>

    <section class="section section-tight records-section">
      <div class="container">
        <SectionHeading
          index="03"
          :eyebrow="`ALL-TIME RECORDS / ${chart.coverage.weeks_in_window} WEEKS`"
          tone="hot"
          link="/charts"
          link-label="查看历史总榜"
        >
          <template #title>
            历史<span class="hot-text">纪录</span>
          </template>
          <template #description>
            以 {{ chart.coverage.weeks_in_window }} 周 Hot 100 归档窗口为范围，按单曲口径取各项历史最高值；完整排名见周榜页的历史总榜。
          </template>
        </SectionHeading>

        <div class="record-grid">
          <RouterLink
            v-for="record in hot100Records"
            :key="record.key"
            :to="`/songs/${record.song.id}`"
            class="record-tile"
          >
            <div class="record-top">
              <span class="eyebrow">{{ record.en }}</span>
              <span class="record-value">{{ record.value }}</span>
            </div>
            <h3>{{ record.label }}</h3>
            <div class="record-song">
              <strong>{{ record.song.title }}</strong>
              <small>{{ record.song.artist }} · {{ record.note }}</small>
            </div>
            <span class="record-arrow">查看单曲 →</span>
          </RouterLink>
        </div>
      </div>
    </section>

    <section class="section records-divider">
      <div class="container">
        <div class="milestone-panel panel">
          <div class="milestone-copy">
            <span class="eyebrow is-hot">MILESTONES / S2 COHORT</span>
            <h2 class="section-title">
              破亿<span class="hot-text">轨迹</span>
            </h2>
            <p class="section-lede">
              官方明示周数优先收录；其余按统一 chart-in 规则计算。同一 regime、同一窗口的样本归入同一速度表。
            </p>
            <div class="milestone-total">
              <strong>{{ formatNumber(milestones.summary.songs) }}</strong>
              <span>首歌曲已进入官方 1 億+ 索引<br />其中 {{ milestones.summary.artists }} 位艺人 · {{ formatNumber(milestones.summary.events) }} 条带日期突破事件</span>
            </div>
            <RouterLink to="/milestones" class="btn btn-ghost">
              查看完整里程碑
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </RouterLink>
          </div>
          <div class="milestone-list">
            <div class="milestone-list-head">
              <span>S2 · 同一口径内的官方周数样本</span>
              <span>WEEKS TO 1億</span>
            </div>
            <MilestoneLadderList :events="featuredS2" />
            <p class="milestone-note">
              S1 / S3 样本在里程碑页独立成组，各 regime 分别索引。
            </p>
          </div>
        </div>
      </div>
    </section>

    <section class="section method-section">
      <div class="container method-grid">
        <div class="method-lead">
          <span class="eyebrow">METHOD / 统计口径</span>
          <h2 class="section-title">
            单曲<span class="cold-text">轨迹视角</span>
          </h2>
          <p class="section-lede">
            综合点数沿单曲自身轨迹展开；首周指数用于呈现走势形状。同一窗口、同一 regime、覆盖率完整的样本归入同一对照图。
          </p>
          <RouterLink to="/methodology" class="link-arrow">
            阅读完整口径
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>
        <div class="method-cards">
          <article class="method-card">
            <span>01</span>
            <h3>单曲轨迹</h3>
            <p>每首歌的点数对照自身历史轨迹；首周 = 100 指数呈现走势形状。</p>
          </article>
          <article class="method-card">
            <span>02</span>
            <h3>同组对照</h3>
            <p>同一窗口、同一 regime、点数覆盖率 100%、最多 12 首，归入同一张对照图。</p>
          </article>
          <article class="method-card">
            <span>03</span>
            <h3>五种周数口径</h3>
            <p>官方明示、突破周在榜、在榜周去重、日历跨度、发行起算，同 family 内比较。</p>
          </article>
        </div>
      </div>
    </section>

    <section class="section closing">
      <div class="container closing-inner">
        <div>
          <span class="eyebrow is-hot">NEXT / 2008 → 2026</span>
          <h2 class="display-md">
            这只是<span class="chrome-text">第一片星云</span>。
          </h2>
        </div>
        <p>
          当前接入 {{ chart.coverage.weeks_in_window }} 周 Hot 100（{{ chart.coverage.window_from }} →
          {{ chart.coverage.window_to }}）、{{ formatNumber(chartedSongCount) }} 首有轨迹单曲、{{
            formatNumber(milestones.summary.songs)
          }}
          首官方里程碑索引，以及 {{ formatNumber(milestones.summary.events) }} 条带日期的突破事件。2008 年以来的更早周榜持续接入。
        </p>
        <RouterLink to="/charts" class="btn btn-primary">
          从本周开始
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </RouterLink>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home {
  overflow: hidden;
}

.hero {
  position: relative;
  min-height: 100svh;
  padding-top: 96px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.hero::before {
  content: "";
  position: absolute;
  top: 12%;
  right: -10%;
  width: 62vw;
  height: 62vw;
  max-width: 920px;
  max-height: 920px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(139, 92, 246, 0.13), transparent 68%);
  filter: blur(24px);
  pointer-events: none;
}

.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.02fr) minmax(420px, 0.98fr);
  align-items: center;
  gap: clamp(24px, 4vw, 80px);
  position: relative;
  z-index: 2;
  padding-top: 40px;
  padding-bottom: 24px;
}

.hero-copy {
  position: relative;
  z-index: 3;
  padding-top: 12px;
}

.hero-kicker {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.16em;
  line-height: 1.5;
  text-transform: uppercase;
}

.live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--magenta);
  box-shadow: 0 0 14px rgba(255, 45, 111, 0.8);
  animation: pulse-dot 2.4s ease-in-out infinite;
}

.hero-kicker-line {
  width: 34px;
  height: 1px;
  background: linear-gradient(90deg, var(--cyan), transparent);
}

.hero-kicker span:last-child {
  color: var(--chrome-600);
}

.hero-title {
  display: flex;
  flex-direction: column;
  margin-top: clamp(24px, 3vw, 44px);
  line-height: 0.82;
}

.hero-jp {
  color: var(--chrome-400);
  font-family: var(--font-display);
  font-size: clamp(24px, 3vw, 40px);
  font-weight: 500;
  letter-spacing: 0.2em;
  line-height: 1;
}

.hero-en {
  margin-top: 10px;
  font-family: var(--font-mono);
  font-size: clamp(58px, 9.2vw, 144px);
  font-weight: 500;
  letter-spacing: -0.09em;
  line-height: 0.79;
}

.hero-lede {
  margin-top: clamp(30px, 4vw, 52px);
  color: var(--chrome-100);
  font-family: var(--font-display);
  font-size: clamp(30px, 3.8vw, 54px);
  font-weight: 700;
  letter-spacing: -0.04em;
  line-height: 1.22;
}

.hero-lede em {
  font-style: normal;
  color: var(--magenta-soft);
}

.hero-sub {
  max-width: 560px;
  margin-top: 22px;
  color: var(--chrome-400);
  font-size: 13px;
  line-height: 1.9;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 32px;
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  margin-top: 30px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.hero-meta span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.hero-meta i {
  display: block;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--mint);
}

.hero-visual {
  position: relative;
  z-index: 2;
  min-width: 0;
  margin-right: -3%;
}

.orbit-tag {
  position: absolute;
  z-index: 4;
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--overlay);
  backdrop-filter: blur(10px);
  pointer-events: none;
}

.orbit-tag span {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.13em;
}

.orbit-tag strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 21px;
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1.1;
}

.orbit-tag small {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.06em;
}

.orbit-tag-top {
  top: 18%;
  right: 0;
}

.orbit-tag-bottom {
  bottom: 19%;
  left: 0;
}

.hero-side {
  position: absolute;
  top: 50%;
  right: 18px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.18em;
  writing-mode: vertical-rl;
  transform: translateY(-50%);
  pointer-events: none;
}

.hero-side i {
  display: block;
  width: 1px;
  height: 54px;
  background: linear-gradient(var(--cyan), transparent);
}

.hero-footer {
  position: relative;
  z-index: 3;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr)) auto;
  gap: 20px;
  align-items: end;
  margin-top: auto;
  padding-top: 22px;
  padding-bottom: 26px;
  border-top: 1px solid var(--line-soft);
}

.hero-stat {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.hero-stat span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.hero-stat strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1;
}

.hero-stat strong small {
  color: var(--chrome-600);
  font-size: 10px;
}

.hero-scroll {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.hero-scroll span:first-child {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border: 1px solid var(--line);
  border-radius: 50%;
  color: var(--cyan);
  animation: scroll-bounce 2.4s ease-in-out infinite;
}

.ticker {
  position: relative;
  z-index: 3;
  overflow: hidden;
  border-top: 1px solid var(--line-soft);
  border-bottom: 1px solid var(--line-soft);
  background: var(--panel-2);
}

.ticker-track {
  display: flex;
  width: max-content;
  animation: ticker 42s linear infinite;
}

.ticker:hover .ticker-track {
  animation-play-state: paused;
}

.ticker-item {
  display: inline-flex;
  align-items: center;
  gap: 22px;
  padding: 13px 22px;
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.1em;
  white-space: nowrap;
}

.ticker-item i {
  width: 4px;
  height: 4px;
  background: var(--magenta);
  transform: rotate(45deg);
  box-shadow: 0 0 8px rgba(255, 45, 111, 0.7);
}

.pulse-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.chart-table {
  border-top: 1px solid var(--line);
}

.chart-head,
.chart-row {
  display: grid;
  grid-template-columns: 56px 42px minmax(0, 1fr) 124px 104px 58px 18px;
  align-items: center;
  gap: 14px;
}

.chart-head {
  padding: 12px 8px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.chart-head .align-right {
  text-align: right;
}

.chart-row {
  position: relative;
  min-height: 72px;
  padding: 8px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-200);
  transition:
    background var(--motion-fast),
    padding var(--motion-fast);
}

.chart-row:hover {
  background: var(--hover);
  padding-left: 14px;
}

.rank {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 500;
  letter-spacing: -0.06em;
}

.rank.is-first {
  color: var(--magenta-soft);
  text-shadow: 0 0 22px rgba(255, 45, 111, 0.35);
}

.song {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.song strong {
  overflow: hidden;
  font-size: 14px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.song small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.3;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.trace {
  display: flex;
  justify-content: flex-end;
}

.points {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 1px;
}

.points strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 500;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.points small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.1em;
}

.row-arrow {
  width: 14px;
  height: 14px;
  color: var(--chrome-600);
  opacity: 0;
  transform: translateX(-4px);
  transition:
    opacity var(--motion-fast),
    transform var(--motion-fast);
}

.chart-row:hover .row-arrow {
  opacity: 1;
  transform: none;
  color: var(--cyan);
}

.record-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.record-tile {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--panel);
  transition:
    border-color var(--motion-fast),
    transform var(--motion-fast),
    background var(--motion-fast);
}

.record-tile:hover {
  border-color: var(--magenta);
  background: var(--panel-solid);
  transform: translateY(-2px);
}

.record-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.record-top .eyebrow {
  font-size: 7px;
  letter-spacing: 0.08em;
  line-height: 1.5;
}

.record-value {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(20px, 2.2vw, 28px);
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1;
  white-space: nowrap;
}

.record-tile h3 {
  color: var(--chrome-300);
  font-family: var(--font-display);
  font-size: 14px;
  font-weight: 600;
}

.record-song {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  padding-top: 10px;
  border-top: 1px solid var(--line-soft);
}

.record-song strong {
  overflow: hidden;
  color: var(--chrome-200);
  font-size: 13px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-song small {
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.55;
}

.record-arrow {
  margin-top: auto;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
  transition: color var(--motion-fast);
}

.record-tile:hover .record-arrow {
  color: var(--magenta);
}

.records-divider {
  padding-top: 0;
}

.milestone-panel {
  display: grid;
  grid-template-columns: 0.82fr 1.18fr;
  gap: clamp(32px, 6vw, 96px);
  padding: clamp(30px, 5vw, 64px);
}

.milestone-copy .section-title {
  margin-top: 20px;
}

.milestone-copy .section-lede {
  margin-top: 22px;
  font-size: 13px;
}

.milestone-total {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 30px;
  padding-top: 22px;
  border-top: 1px solid var(--line-soft);
}

.milestone-total strong {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 54px;
  font-weight: 500;
  letter-spacing: -0.07em;
  line-height: 0.9;
}

.milestone-total span {
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.6;
}

.milestone-copy .btn {
  margin-top: 28px;
}

.milestone-list-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.milestone-list-head span:first-child {
  color: var(--chrome-400);
}

.milestone-note {
  margin-top: 14px;
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.6;
}

.method-section {
  border-top: 1px solid var(--line-soft);
  border-bottom: 1px solid var(--line-soft);
  background:
    radial-gradient(60% 80% at 80% 30%, rgba(53, 230, 255, 0.055), transparent 70%),
    var(--panel-2);
}

.method-grid {
  display: grid;
  grid-template-columns: 0.9fr 1.1fr;
  gap: clamp(36px, 7vw, 120px);
  align-items: start;
}

.method-lead .section-title {
  margin-top: 20px;
}

.method-lead .section-lede {
  margin-top: 24px;
  font-size: 13px;
}

.method-lead .link-arrow {
  margin-top: 28px;
}

.method-cards {
  display: grid;
  gap: 0;
  border-top: 1px solid var(--line);
}

.method-card {
  display: grid;
  grid-template-columns: 38px minmax(0, 1fr);
  gap: 18px;
  padding: 24px 0;
  border-bottom: 1px solid var(--line-soft);
}

.method-card > span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
}

.method-card h3 {
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.03em;
}

.method-card p {
  grid-column: 2;
  color: var(--chrome-500);
  font-size: 12px;
  line-height: 1.8;
}

.closing {
  padding-bottom: 110px;
}

.closing-inner {
  display: grid;
  grid-template-columns: 1.1fr 0.9fr auto;
  align-items: center;
  gap: clamp(28px, 5vw, 80px);
}

.closing-inner h2 {
  margin-top: 18px;
}

.closing-inner p {
  color: var(--chrome-500);
  font-size: 12px;
  line-height: 1.9;
}

@keyframes ticker {
  from {
    transform: translateX(0);
  }
  to {
    transform: translateX(-50%);
  }
}

@keyframes scroll-bounce {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(4px);
  }
}

@media (max-width: 1100px) {
  .hero-grid {
    grid-template-columns: minmax(0, 1fr) minmax(360px, 0.8fr);
  }

  .hero-en {
    font-size: clamp(54px, 9vw, 110px);
  }

  .pulse-grid,
  .record-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .milestone-panel {
    grid-template-columns: 1fr;
  }

  .milestone-list {
    border-top: 1px solid var(--line-soft);
    padding-top: 24px;
  }

  .method-grid {
    grid-template-columns: 1fr;
  }

  .closing-inner {
    grid-template-columns: 1fr auto;
  }

  .closing-inner p {
    grid-column: 1 / -1;
    order: 3;
  }
}

@media (max-width: 900px) {
  .hero {
    min-height: auto;
    padding-top: 104px;
  }

  .hero-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }

  .hero-copy {
    max-width: 620px;
  }

  .hero-visual {
    order: -1;
    width: min(100%, 520px);
    margin: -10px auto 12px;
  }

  .hero-en {
    font-size: clamp(64px, 18vw, 120px);
  }

  .hero-lede {
    font-size: clamp(30px, 7vw, 44px);
  }

  .hero-side {
    display: none;
  }

  .hero-footer {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    margin-top: 48px;
  }

  .hero-scroll {
    display: none;
  }

  .chart-head,
  .chart-row {
    grid-template-columns: 48px 38px minmax(0, 1fr) 96px 72px 52px;
  }

  .chart-head span:nth-child(4) {
    display: none;
  }

  .chart-row .trace {
    display: none;
  }

  .chart-head span:nth-child(5) {
    display: block;
  }

  .chart-head span:nth-child(6) {
    text-align: right;
  }

  .row-arrow {
    display: none;
  }
}

@media (max-width: 620px) {
  .hero-kicker span:last-child,
  .hero-kicker-line {
    display: none;
  }

  .hero-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .hero-actions .btn {
    width: 100%;
  }

  .pulse-grid,
  .record-grid {
    grid-template-columns: 1fr;
  }

  .chart-head {
    display: none;
  }

  .chart-row {
    grid-template-columns: 40px 38px minmax(0, 1fr) 52px;
    gap: 8px;
    min-height: 64px;
  }

  .chart-row .points,
  .chart-row .delta {
    display: none;
  }

  .song strong {
    font-size: 13px;
  }

  .milestone-panel {
    padding: 24px 18px;
  }

  .milestone-total strong {
    font-size: 42px;
  }

  .closing-inner {
    grid-template-columns: 1fr;
  }

  .closing-inner .btn {
    width: 100%;
  }
}
</style>