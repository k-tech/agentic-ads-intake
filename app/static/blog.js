const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));

const safeUrl = url => {
  try {
    const u = new URL(String(url || ''), location.origin);
    return (u.protocol === 'https:' || u.protocol === 'http:') ? u.href : '#';
  } catch {
    return '#';
  }
};

const LABELS = {
  zh: {
    brandSub: 'Agentic Ads Observatory · 智能体广告观察站',
    navHome: '深度专栏',
    navSignals: '信号雷达',
    navPlayers: '玩家图谱',
    navSources: '监测信源',
    adminLink: '控制面板',
    footerDesc: '常驻信源抓取 × 原文证据核验 × 人工编辑成稿。专注 CTV、效果广告、AdCP / IAB AAMP 与广告 MCP 生态。',
    eyebrow: 'FEEDMOB RESEARCH · CTV · PERFORMANCE · AGENTIC AD TECH',
    heroTitle: '智能体正在重写广告投放、协议标准与媒介交易',
    heroSub: '由常驻采集器与人工编辑共同维护：追踪 Meta、Google、TikTok、Amazon、TTD、AdCP 与 IAB AAMP 等一线玩家到底做到了哪一步。',
    statPosts: '篇深度成稿',
    statSignals: '条原文核验信号',
    statPlayers: '个追踪玩家',
    statSources: '个活跃信源',
    featuredTag: '主推专题 · Featured Briefing',
    readFull: '阅读全文 →',
    latestCited: '本文引用的核心动态',
    briefingsTitle: '深度专栏与观察成稿',
    briefingsSub: '基于原文证据撰写的结构化研报与行业观察，每篇均关联可溯源的一手信号。',
    allCats: '全部分类',
    briefing: '深度综述',
    platform: '平台动态',
    protocol: '协议标准',
    buy_sell_agent: '买卖方 Agent',
    mcp_tools: 'MCP 工具',
    market_map: '市场地图',
    available: '已上线 Available',
    release_candidate: '候选发布 RC',
    beta: '测试中 Beta',
    announced: '已公布 Announced',
    machine_source_grounded: '机器核对原文',
    human_edited: '人工已审编辑',
    research_observation: '研究线索',
    unverified: '待核验',
    rss: 'RSS / Atom',
    html: '官方栏目',
    github: 'GitHub Releases',
    manual: '社媒 / 手动',
    reddit: 'Reddit / TikHub',
    searchPostsPlaceholder: '搜索专栏文章…',
    searchSignalsPlaceholder: '搜索标题、摘要、玩家…',
    latestSignalsTitle: '最新行业信号预览',
    latestSignalsSub: '来自 15 个持续监测信源的已核验结构化动态，实时同步至观察站。',
    viewAllSignals: '进入信号雷达 →',
    radarTitle: '行业信号雷达',
    radarSub: '按分类、成熟度、信息渠道与玩家筛选所有经过原文核验的行业动态。',
    allMaturity: '全部成熟度',
    allChannels: '全部渠道',
    clearPlayer: '清除玩家筛选',
    editorialAngle: 'FeedMob 选题视角',
    evidenceSummary: '查看原文证据摘录',
    otherLangSummary: '查看英文原文摘要',
    openOriginal: '查看原文出处 ↗',
    playersTitle: '玩家与成熟度图谱',
    playersSub: '回答核心问题：哪些玩家在做智能体广告？目前已经推进到什么阶段？',
    filterByPlayer: '查看全部信号 →',
    signalsCount: '条信号',
    sourcesTitle: '持续监测信源名录',
    sourcesSub: '自动采集信源经人工批准后启用，也支持人工核验后补录。',
    lastSuccess: '最近采集',
    lastItemAt: '最近更新',
    noItemsYet: '暂无内容入库',
    itemsIngested: '已入库',
    itemsUnit: '条',
    pendingCheck: '待首次采集',
    manualMode: '手动核验补录（不自动采集）',
    backHome: '← 返回深度专栏',
    tocTitle: '文章目录',
    playersInvolved: '涉及玩家',
    citedSignalsTitle: '本文引用的核验信源',
    citedSignalsSub: '点击任意原文链接可核查一手发布内容与摘录证据。',
    noPosts: '当前筛选下暂无已发布专栏文章。可前往信号雷达浏览最新行业动态。',
    noSignals: '没有符合筛选条件的行业信号。',
    minRead: '分钟阅读',
    citedCount: '条引用信源',
    allPlayers: '全部玩家',
    logout: '退出',
  },
  en: {
    brandSub: 'Agentic Ads Observatory',
    navHome: 'Briefings',
    navSignals: 'Signal Radar',
    navPlayers: 'Player Matrix',
    navSources: 'Sources',
    adminLink: 'Control Panel',
    footerDesc: 'Always-on source collection, verbatim evidence grounding, and human-edited briefings across CTV, performance ads, AdCP / IAB AAMP, and ad MCP tooling.',
    eyebrow: 'FEEDMOB RESEARCH · CTV · PERFORMANCE · AGENTIC AD TECH',
    heroTitle: 'How AI Agents Are Rewriting Ad Buying, Protocols & Workflows',
    heroSub: 'Maintained by continuous source monitors and human editors: tracking what Meta, Google, TikTok, Amazon, The Trade Desk, AdCP, and IAB Tech Lab have actually shipped.',
    statPosts: 'Published Briefings',
    statSignals: 'Grounded Signals',
    statPlayers: 'Tracked Players',
    statSources: 'Active Sources',
    featuredTag: 'Featured Briefing',
    readFull: 'Read Briefing →',
    latestCited: 'Key Grounded Signals Cited',
    briefingsTitle: 'Editorial Briefings & Deep Dives',
    briefingsSub: 'Human-reviewed essays and roundups linked directly to primary-source evidence.',
    allCats: 'All Categories',
    briefing: 'Briefing',
    platform: 'Platforms',
    protocol: 'Protocols',
    buy_sell_agent: 'Buy/Sell Agents',
    mcp_tools: 'MCP Tools',
    market_map: 'Market Map',
    available: 'Available',
    release_candidate: 'Release Candidate',
    beta: 'Beta',
    announced: 'Announced',
    machine_source_grounded: 'Source-Grounded',
    human_edited: 'Human Edited',
    research_observation: 'Research Note',
    unverified: 'Unverified',
    rss: 'RSS / Atom',
    html: 'Official Web',
    github: 'GitHub Releases',
    manual: 'Social / Manual',
    reddit: 'Reddit / TikHub',
    searchPostsPlaceholder: 'Search briefings…',
    searchSignalsPlaceholder: 'Search titles, summaries, players…',
    latestSignalsTitle: 'Latest Grounded Signals',
    latestSignalsSub: 'Continuously updated intelligence from 15 approved industry and social sources.',
    viewAllSignals: 'Open Signal Radar →',
    radarTitle: 'Industry Signal Radar',
    radarSub: 'Filter source-grounded intelligence by category, shipping maturity, channel, and player.',
    allMaturity: 'All Maturity',
    allChannels: 'All Channels',
    clearPlayer: 'Clear player filter',
    editorialAngle: 'FeedMob Editorial Angle',
    evidenceSummary: 'Verbatim Evidence Quote',
    otherLangSummary: 'Chinese Summary',
    openOriginal: 'Primary Source ↗',
    playersTitle: 'Player & Maturity Matrix',
    playersSub: 'Who is building agentic advertising capabilities, and how far along are they?',
    filterByPlayer: 'View Signals →',
    signalsCount: 'signals',
    sourcesTitle: 'Monitored Sources Directory',
    sourcesSub: 'Automated feeds require human approval. Reviewed items can also be added manually.',
    lastSuccess: 'Last collected',
    lastItemAt: 'Last new item',
    noItemsYet: 'No items ingested yet',
    itemsIngested: 'ingested',
    itemsUnit: '',
    pendingCheck: 'Pending first run',
    manualMode: 'Manual intake (not auto-collected)',
    backHome: '← Back to Briefings',
    tocTitle: 'On This Page',
    playersInvolved: 'Players Mentioned',
    citedSignalsTitle: 'Cited Grounded Signals',
    citedSignalsSub: 'Every factual claim links back to a source-grounded signal and original URL.',
    noPosts: 'No published briefings match this filter yet.',
    noSignals: 'No signals match your current filters.',
    minRead: 'min read',
    citedCount: 'cited signals',
    allPlayers: 'All Players',
    logout: 'Sign out',
  },
};

const CATEGORIES = ['briefing', 'platform', 'protocol', 'buy_sell_agent', 'mcp_tools', 'market_map'];
const SIGNAL_CATEGORIES = ['platform', 'protocol', 'buy_sell_agent', 'mcp_tools', 'market_map'];
const MATURITIES = ['available', 'release_candidate', 'beta', 'announced'];

let lang = localStorage.getItem('blog_lang') === 'en' ? 'en' : 'zh';
let me = null;
let loginConfig = null;
let overview = null;
let state = {
  postCat: '',
  postQ: '',
  sigCat: '',
  sigMat: '',
  sigChan: '',
  sigPlayer: '',
  sigQ: '',
  playerCat: '',
};

const t = key => LABELS[lang][key] || key;

function formatDate(v) {
  if (!v) return lang === 'zh' ? '近期' : 'Recent';
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return String(v);
  return d.toLocaleDateString(lang === 'zh' ? 'zh-CN' : 'en-US', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

function catLabel(c) { return t(c || 'briefing'); }
function matLabel(m) { return m ? t(m) : ''; }

function renderInlineMd(text) {
  let s = esc(text);
  s = s.replace(/`([^`]+)`/g, (_, code) => `<code>${code}</code>`);
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, (_, label, url) =>
    `<a href="${esc(safeUrl(url))}" target="_blank" rel="noopener noreferrer">${label}</a>`
  );
  return s;
}

function renderMarkdown(md) {
  const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
  const html = [];
  const toc = [];
  let inCode = false, codeLines = [];
  let inList = null;
  let quoteLines = [];
  let tableRows = [];

  const flushList = () => {
    if (inList) { html.push(`</${inList}>`); inList = null; }
  };
  const flushQuote = () => {
    if (quoteLines.length) {
      html.push(`<blockquote>${quoteLines.map(renderInlineMd).join('<br>')}</blockquote>`);
      quoteLines = [];
    }
  };
  const flushTable = () => {
    if (!tableRows.length) return;
    const rows = tableRows.filter(r => !/^\|?[\s:-]+\|/.test(r.trim()));
    if (rows.length) {
      const parseRow = r => r.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(c => c.trim());
      const head = parseRow(rows[0]);
      const body = rows.slice(1).map(parseRow);
      html.push('<table><thead><tr>' + head.map(c => `<th>${renderInlineMd(c)}</th>`).join('') + '</tr></thead><tbody>'
        + body.map(r => '<tr>' + r.map(c => `<td>${renderInlineMd(c)}</td>`).join('') + '</tr>').join('')
        + '</tbody></table>');
    }
    tableRows = [];
  };

  for (const raw of lines) {
    if (raw.trim().startsWith('```')) {
      flushList(); flushQuote(); flushTable();
      if (!inCode) { inCode = true; codeLines = []; }
      else { html.push(`<pre><code>${esc(codeLines.join('\n'))}</code></pre>`); inCode = false; }
      continue;
    }
    if (inCode) { codeLines.push(raw); continue; }
    const line = raw.trim();
    if (!line) { flushList(); flushQuote(); flushTable(); continue; }
    if (line.startsWith('|') && line.includes('|')) {
      flushList(); flushQuote();
      tableRows.push(line);
      continue;
    }
    flushTable();
    if (line.startsWith('>')) {
      flushList();
      quoteLines.push(line.replace(/^>\s?/, ''));
      continue;
    }
    flushQuote();
    const hMatch = line.match(/^(#{1,3})\s+(.+)$/);
    if (hMatch) {
      flushList();
      const level = hMatch[1].length === 1 ? 2 : hMatch[1].length;
      const text = hMatch[2];
      const id = 'sec-' + (toc.length + 1);
      toc.push({ id, level, text });
      html.push(`<h${level} id="${id}">${renderInlineMd(text)}</h${level}>`);
      continue;
    }
    const ulMatch = line.match(/^[-*]\s+(.+)$/);
    if (ulMatch) {
      if (inList !== 'ul') { flushList(); inList = 'ul'; html.push('<ul>'); }
      html.push(`<li>${renderInlineMd(ulMatch[1])}</li>`);
      continue;
    }
    const olMatch = line.match(/^\d+\.\s+(.+)$/);
    if (olMatch) {
      if (inList !== 'ol') { flushList(); inList = 'ol'; html.push('<ol>'); }
      html.push(`<li>${renderInlineMd(olMatch[1])}</li>`);
      continue;
    }
    flushList();
    html.push(`<p>${renderInlineMd(line)}</p>`);
  }
  flushList(); flushQuote(); flushTable();
  if (inCode) html.push(`<pre><code>${esc(codeLines.join('\n'))}</code></pre>`);
  return { html: html.join('\n'), toc };
}

function postTitle(p) { return (lang === 'en' && p.title_en) ? p.title_en : p.title; }
function postExcerpt(p) { return (lang === 'en' && p.excerpt_en) ? p.excerpt_en : (p.excerpt || p.title); }
function signalSummary(s) {
  if (lang === 'en') return s.summary_en || s.summary_zh || '';
  return s.summary_zh || s.summary_en || '';
}
function signalAltSummary(s) {
  if (lang === 'en') return s.summary_zh || '';
  return s.summary_en || '';
}
function signalAngle(s) {
  if (lang === 'en') return s.angle_en || s.angle_zh || '';
  return s.angle_zh || s.angle_en || '';
}

function renderSignalCard(s) {
  const sum = signalSummary(s);
  const alt = signalAltSummary(s);
  const angle = signalAngle(s);
  const dt = s.published_at || s.published_date || s.collected_at;
  const colon = lang === 'en' ? ': ' : '：';
  return `<article class="signal-card">
    <div class="meta-row">
      <span class="badge cat-${esc(s.category || 'platform')}">${esc(catLabel(s.category || 'platform'))}</span>
      ${s.maturity ? `<span class="badge mat-${esc(s.maturity)}">${esc(matLabel(s.maturity))}</span>` : ''}
      <span class="badge verified">${esc(t(s.verification || 'machine_source_grounded'))}</span>
      <span>${esc(s.source_name || 'Official')} · ${esc(s.source_channel || 'official')}</span>
      <span>${esc(formatDate(dt))}</span>
    </div>
    <h3><a href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">${esc(s.title)}</a></h3>
    <p class="signal-summary">${esc(sum)}</p>
    ${angle ? `<div class="angle-callout"><strong>${esc(t('editorialAngle'))}${colon}</strong>${esc(angle)}</div>` : ''}
    ${(s.players && s.players.length) ? `<div class="chip-list">${s.players.slice(0, 8).map(pl =>
      `<button type="button" class="player-chip" data-player="${esc(pl)}">${esc(pl)}</button>`
    ).join('')}</div>` : ''}
    ${(s.evidence || alt) ? `<details class="signal-details">
      <summary>${esc(t('evidenceSummary'))}</summary>
      ${s.evidence ? `<div class="evidence-quote">${esc(s.evidence)}</div>` : ''}
      ${alt ? `<p class="muted" style="margin-top:10px"><strong>${esc(t('otherLangSummary'))}${colon}</strong>${esc(alt)}</p>` : ''}
      <p style="margin-top:10px"><a href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">${esc(t('openOriginal'))}</a></p>
    </details>` : ''}
  </article>`;
}

function renderChrome() {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  $('#brand-sub').textContent = t('brandSub');
  const map = { home: 'navHome', signals: 'navSignals', players: 'navPlayers', sources: 'navSources', admin: 'adminLink' };
  document.querySelectorAll('[data-tab]').forEach(a => { a.textContent = t(map[a.dataset.tab]); });
  document.querySelectorAll('[data-foot]').forEach(a => { a.textContent = t(map[a.dataset.foot]); });
  document.querySelector('.admin-link').textContent = t('adminLink');
  $('#footer-desc').textContent = t('footerDesc');
  $('#lang-toggle').textContent = lang === 'zh' ? 'EN / 中文' : '中文 / EN';
  $('#blog-logout').textContent = t('logout');
}

function setActiveNav(route) {
  const active = route.startsWith('/signals') ? 'signals'
    : route.startsWith('/players') ? 'players'
    : route.startsWith('/sources') ? 'sources'
    : 'home';
  document.querySelectorAll('[data-tab]').forEach(a => a.classList.toggle('active', a.dataset.tab === active));
}

function renderHome() {
  const { stats, posts, signals } = overview;
  const featured = posts.find(p => p.featured) || posts[0];
  const filteredPosts = posts.filter(p => {
    if (state.postCat && p.category !== state.postCat) return false;
    if (state.postQ) {
      const q = state.postQ.toLowerCase();
      const hay = `${p.title} ${p.title_en} ${p.excerpt} ${p.excerpt_en} ${(p.players || []).join(' ')}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
  const gridPosts = (state.postCat || state.postQ) ? filteredPosts : filteredPosts.filter(p => !featured || p.id !== featured.id);
  const latestSignals = signals.slice(0, 4);

  const featuredHtml = featured ? `<section class="featured-card">
    <div class="featured-main">
      <div class="meta-row">
        <span class="badge cat-${esc(featured.category)}">${esc(t('featuredTag'))}</span>
        <span class="badge">${esc(catLabel(featured.category))}</span>
        <span>${esc(formatDate(featured.published_at || featured.updated_at))}</span>
        <span>${esc(featured.reading_minutes)} ${esc(t('minRead'))}</span>
      </div>
      <h2><a href="/post/${esc(featured.slug)}" data-nav="/post/${esc(featured.slug)}">${esc(postTitle(featured))}</a></h2>
      <p class="featured-excerpt">${esc(postExcerpt(featured))}</p>
      <div class="chip-list" style="margin-bottom:20px">
        ${(featured.players || []).slice(0, 7).map(pl => `<button type="button" class="player-chip" data-player="${esc(pl)}">${esc(pl)}</button>`).join('')}
      </div>
      <a class="btn-primary" href="/post/${esc(featured.slug)}" data-nav="/post/${esc(featured.slug)}">${esc(t('readFull'))}</a>
    </div>
    <aside class="featured-aside">
      <div>
        <h3>${esc(t('latestCited'))}</h3>
        ${signals.filter(s => (featured.source_item_ids || []).includes(s.id)).slice(0, 3).map(s => `
          <div class="mini-signal">
            <strong>${esc(s.title)}</strong>
            <span>${esc(s.source_name || 'Official')} · ${esc(catLabel(s.category))}${s.maturity ? ' · ' + esc(matLabel(s.maturity)) : ''}</span>
          </div>
        `).join('') || signals.slice(0, 3).map(s => `
          <div class="mini-signal">
            <strong>${esc(s.title)}</strong>
            <span>${esc(s.source_name || 'Official')} · ${esc(catLabel(s.category))}</span>
          </div>
        `).join('')}
      </div>
      <div class="meta-row" style="justify-content:space-between;padding-top:10px;border-top:1px solid var(--line)">
        <span>${esc(featured.author_name)}</span>
        <span>${esc((featured.source_item_ids || []).length)} ${esc(t('citedCount'))}</span>
      </div>
    </aside>
  </section>` : '';

  $('#app').innerHTML = `
    <section class="editorial-hero">
      <div class="eyebrow"><span class="pulse-dot" aria-hidden="true"></span>${esc(t('eyebrow'))}</div>
      <h1>${esc(t('heroTitle'))}</h1>
      <p class="hero-sub">${esc(t('heroSub'))}</p>
      <div class="metrics-strip">
        <div class="metric-card"><strong>${esc(stats.published_posts)}</strong><span>${esc(t('statPosts'))}</span></div>
        <div class="metric-card"><strong>${esc(stats.verified_signals)}</strong><span>${esc(t('statSignals'))}</span></div>
        <div class="metric-card"><strong>${esc(stats.tracked_players)}</strong><span>${esc(t('statPlayers'))}</span></div>
        <div class="metric-card"><strong>${esc(stats.approved_sources)}</strong><span>${esc(t('statSources'))}</span></div>
      </div>
    </section>

    ${featuredHtml}

    <section>
      <div class="section-head">
        <div>
          <h2>${esc(t('briefingsTitle'))}</h2>
          <p>${esc(t('briefingsSub'))}</p>
        </div>
      </div>
      <div class="filter-toolbar">
        <div class="pill-row">
          <button type="button" class="pill-btn ${state.postCat === '' ? 'active' : ''}" data-post-cat="">${esc(t('allCats'))}</button>
          ${CATEGORIES.map(c => `<button type="button" class="pill-btn ${state.postCat === c ? 'active' : ''}" data-post-cat="${c}">${esc(catLabel(c))}</button>`).join('')}
        </div>
        <input id="post-search" class="search-input" type="search" placeholder="${esc(t('searchPostsPlaceholder'))}" value="${esc(state.postQ)}">
      </div>
      ${gridPosts.length ? `<div class="posts-grid">${gridPosts.map(p => `
        <article class="post-card">
          <div>
            <div class="meta-row">
              <span class="badge cat-${esc(p.category)}">${esc(catLabel(p.category))}</span>
              <span>${esc(formatDate(p.published_at || p.updated_at))}</span>
              <span>${esc(p.reading_minutes)} ${esc(t('minRead'))}</span>
            </div>
            <h3><a href="/post/${esc(p.slug)}" data-nav="/post/${esc(p.slug)}">${esc(postTitle(p))}</a></h3>
            <p>${esc(postExcerpt(p))}</p>
            ${(p.players && p.players.length) ? `<div class="chip-list">${p.players.slice(0, 5).map(pl =>
              `<button type="button" class="player-chip" data-player="${esc(pl)}">${esc(pl)}</button>`
            ).join('')}</div>` : ''}
          </div>
          <div class="card-footer">
            <span>${esc(p.author_name)} · ${esc((p.source_item_ids || []).length)} ${esc(t('citedCount'))}</span>
            <a href="/post/${esc(p.slug)}" data-nav="/post/${esc(p.slug)}">${esc(t('readFull'))}</a>
          </div>
        </article>
      `).join('')}</div>` : `<div class="empty-box">${esc(t('noPosts'))}</div>`}
    </section>

    <section>
      <div class="section-head">
        <div>
          <h2>${esc(t('latestSignalsTitle'))}</h2>
          <p>${esc(t('latestSignalsSub'))}</p>
        </div>
        <a class="btn-secondary" href="/signals" data-nav="/signals">${esc(t('viewAllSignals'))}</a>
      </div>
      <div class="signals-grid">
        ${latestSignals.map(renderSignalCard).join('')}
      </div>
    </section>
  `;

  $('#post-search')?.addEventListener('input', e => {
    state.postQ = e.target.value;
    renderHome();
    const inp = $('#post-search');
    if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
  });
}

async function renderPostDetail(slug) {
  $('#app').innerHTML = '<div class="loading-state">正在加载文章…</div>';
  const res = await fetch('/api/public/posts/' + encodeURIComponent(slug));
  if (res.status === 401) {
    await bootstrap();
    return;
  }
  if (!res.ok) {
    $('#app').innerHTML = `<div class="empty-box"><p>未找到该篇文章或文章尚未发布。</p><a class="btn-primary" href="/" data-nav="/">${esc(t('backHome'))}</a></div>`;
    return;
  }
  const post = await res.json();
  const bodyMd = (lang === 'en' && post.content_en_md) ? post.content_en_md : (post.content_md || post.content_en_md);
  const { html, toc } = renderMarkdown(bodyMd);
  document.title = `${postTitle(post)} · FeedMob`;

  $('#app').innerHTML = `
    <a class="back-link" href="/" data-nav="/">${esc(t('backHome'))}</a>
    <div class="article-layout">
      <div class="article-main">
        <header class="article-header">
          <div class="meta-row">
            <span class="badge cat-${esc(post.category)}">${esc(catLabel(post.category))}</span>
            <span>${esc(formatDate(post.published_at || post.updated_at))}</span>
            <span>${esc(post.reading_minutes)} ${esc(t('minRead'))}</span>
            <span>${esc(post.author_name)}</span>
          </div>
          <h1>${esc(postTitle(post))}</h1>
          <p class="article-excerpt">${esc(postExcerpt(post))}</p>
          ${(post.players && post.players.length) ? `<div class="chip-list">${post.players.map(pl =>
            `<button type="button" class="player-chip" data-player="${esc(pl)}">${esc(pl)}</button>`
          ).join('')}</div>` : ''}
        </header>
        <div class="article-body">${html}</div>

        ${(post.cited_signals && post.cited_signals.length) ? `<section class="cited-section">
          <h2>${esc(t('citedSignalsTitle'))} (${post.cited_signals.length})</h2>
          <p class="muted" style="margin-bottom:16px">${esc(t('citedSignalsSub'))}</p>
          <div class="signals-list">${post.cited_signals.map(renderSignalCard).join('')}</div>
        </section>` : ''}
      </div>

      <aside class="article-sidebar">
        ${toc.length ? `<div class="side-box">
          <h3>${esc(t('tocTitle'))}</h3>
          <nav class="toc-list">
            ${toc.map(h => `<a href="#${h.id}" class="${h.level > 2 ? 'toc-sub' : ''}">${esc(h.text)}</a>`).join('')}
          </nav>
        </div>` : ''}
        ${(post.players && post.players.length) ? `<div class="side-box">
          <h3>${esc(t('playersInvolved'))}</h3>
          <div class="chip-list">${post.players.map(pl =>
            `<button type="button" class="player-chip" data-player="${esc(pl)}">${esc(pl)}</button>`
          ).join('')}</div>
        </div>` : ''}
      </aside>
    </div>
  `;
}

function renderSignals() {
  const { signals } = overview;
  const channels = [...new Set(signals.map(s => s.source_channel || 'official'))].sort();
  const filtered = signals.filter(s => {
    if (state.sigCat && s.category !== state.sigCat) return false;
    if (state.sigMat && s.maturity !== state.sigMat) return false;
    if (state.sigChan && (s.source_channel || 'official') !== state.sigChan) return false;
    if (state.sigPlayer) {
      const needle = state.sigPlayer.toLowerCase();
      if (!(s.players || []).some(p => String(p).toLowerCase() === needle)) return false;
    }
    if (state.sigQ) {
      const q = state.sigQ.toLowerCase();
      const hay = `${s.title} ${s.summary_zh} ${s.summary_en} ${s.angle_zh} ${s.angle_en} ${(s.players || []).join(' ')} ${(s.tags || []).join(' ')}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  $('#app').innerHTML = `
    <div class="section-head" style="margin-top:0">
      <div>
        <h1 style="margin:0;font-size:1.9rem">${esc(t('radarTitle'))}</h1>
        <p>${esc(t('radarSub'))}</p>
      </div>
      <span class="badge">${filtered.length} / ${signals.length}</span>
    </div>

    <div class="filter-toolbar">
      <div class="pill-row">
        <button type="button" class="pill-btn ${state.sigCat === '' ? 'active' : ''}" data-sig-cat="">${esc(t('allCats'))}</button>
        ${SIGNAL_CATEGORIES.map(c => `<button type="button" class="pill-btn ${state.sigCat === c ? 'active' : ''}" data-sig-cat="${c}">${esc(catLabel(c))}</button>`).join('')}
      </div>
      <div class="search-controls">
        <input id="sig-search" class="search-input" type="search" placeholder="${esc(t('searchSignalsPlaceholder'))}" value="${esc(state.sigQ)}">
        <select id="sig-mat" class="select-input" aria-label="Maturity">
          <option value="">${esc(t('allMaturity'))}</option>
          ${MATURITIES.map(m => `<option value="${m}" ${state.sigMat === m ? 'selected' : ''}>${esc(matLabel(m))}</option>`).join('')}
        </select>
        <select id="sig-chan" class="select-input" aria-label="Channel">
          <option value="">${esc(t('allChannels'))}</option>
          ${channels.map(ch => `<option value="${esc(ch)}" ${state.sigChan === ch ? 'selected' : ''}>${esc(ch)}</option>`).join('')}
        </select>
      </div>
    </div>

    ${state.sigPlayer ? `<div style="margin-bottom:16px;display:flex;align-items:center;gap:10px">
      <span class="badge cat-briefing">${esc(state.sigPlayer)}</span>
      <button type="button" class="pill-btn" id="clear-player">${esc(t('clearPlayer'))}</button>
    </div>` : ''}

    ${filtered.length ? `<div class="signals-list">${filtered.map(renderSignalCard).join('')}</div>`
      : `<div class="empty-box">${esc(t('noSignals'))}</div>`}
  `;

  $('#sig-search')?.addEventListener('input', e => {
    state.sigQ = e.target.value;
    renderSignals();
    const inp = $('#sig-search');
    if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
  });
  $('#sig-mat')?.addEventListener('change', e => { state.sigMat = e.target.value; renderSignals(); });
  $('#sig-chan')?.addEventListener('change', e => { state.sigChan = e.target.value; renderSignals(); });
  $('#clear-player')?.addEventListener('click', () => { state.sigPlayer = ''; renderSignals(); });
}

function renderPlayers() {
  const { players } = overview;
  const filtered = players.filter(p => !state.playerCat || (p.categories || []).includes(state.playerCat));

  $('#app').innerHTML = `
    <div class="section-head" style="margin-top:0">
      <div>
        <h1 style="margin:0;font-size:1.9rem">${esc(t('playersTitle'))}</h1>
        <p>${esc(t('playersSub'))}</p>
      </div>
      <span class="badge">${filtered.length} ${esc(t('statPlayers'))}</span>
    </div>

    <div class="filter-toolbar">
      <div class="pill-row">
        <button type="button" class="pill-btn ${state.playerCat === '' ? 'active' : ''}" data-player-cat="">${esc(t('allCats'))}</button>
        ${SIGNAL_CATEGORIES.map(c => `<button type="button" class="pill-btn ${state.playerCat === c ? 'active' : ''}" data-player-cat="${c}">${esc(catLabel(c))}</button>`).join('')}
      </div>
    </div>

    <div class="players-grid">
      ${filtered.map(p => `<article class="player-card">
        <div>
          <div class="player-card-head">
            <h3>${esc(p.name)}</h3>
            ${p.latest_maturity ? `<span class="badge mat-${esc(p.latest_maturity)}">${esc(matLabel(p.latest_maturity))}</span>` : ''}
          </div>
          <div class="meta-row" style="margin:8px 0 12px">
            <span><strong>${p.count}</strong> ${esc(t('signalsCount'))}</span>
            ${(p.categories || []).map(c => `<span class="badge cat-${esc(c)}">${esc(catLabel(c))}</span>`).join('')}
          </div>
          ${(p.sample_titles && p.sample_titles.length) ? `<ul class="player-samples">${p.sample_titles.map(ti => `<li>${esc(ti)}</li>`).join('')}</ul>` : ''}
        </div>
        <div class="card-footer">
          <span>${esc(formatDate(p.latest_date))}</span>
          <button type="button" class="pill-btn" data-player="${esc(p.name)}">${esc(t('filterByPlayer'))}</button>
        </div>
      </article>`).join('')}
    </div>
  `;
}

function renderSources() {
  const { sources } = overview;
  $('#app').innerHTML = `
    <div class="section-head" style="margin-top:0">
      <div>
        <h1 style="margin:0;font-size:1.9rem">${esc(t('sourcesTitle'))}</h1>
        <p>${esc(t('sourcesSub'))}</p>
      </div>
      <span class="badge">${sources.length} ${esc(t('statSources'))}</span>
    </div>
    <div class="sources-grid">
      ${sources.map(s => `<article class="source-card">
        <div class="meta-row">
          <span class="badge">${esc(t(s.mode))}</span>
          <span class="badge cat-briefing">${esc(s.channel)}</span>
        </div>
        <h3>${esc(s.name)}</h3>
        <a href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">${esc(s.url)}</a>
        <div class="source-meta-times muted">
          <div>${s.last_success_at ? `${esc(t('lastSuccess'))}：${esc(formatDate(s.last_success_at))}` : esc(t(s.mode === 'manual' ? 'manualMode' : 'pendingCheck'))}</div>
          <div>${esc(t('lastItemAt'))}：${s.last_item_at ? `${esc(formatDate(s.last_item_at))} · ${lang === 'zh' ? `${esc(t('itemsIngested'))} ${s.item_count || 0} ${esc(t('itemsUnit'))}` : `${s.item_count || 0} ${esc(t('itemsIngested'))}`}` : esc(t('noItemsYet'))}</div>
        </div>
      </article>`).join('')}
    </div>
  `;
}

async function routeTo(path, push = false) {
  if (push) history.pushState({}, '', path);
  renderChrome();
  setActiveNav(path);
  window.scrollTo(0, 0);
  if (!overview) {
    const r = await fetch('/api/public/overview');
    if (r.status === 401) {
      await bootstrap();
      return;
    }
    if (!r.ok) throw new Error('加载观察站数据失败');
    overview = await r.json();
  }
  const postMatch = path.match(/^\/post\/([^/?#]+)/);
  if (postMatch) {
    await renderPostDetail(decodeURIComponent(postMatch[1]));
    return;
  }
  document.title = 'FeedMob · Agentic Ads Observatory | 智能体广告观察站';
  if (path.startsWith('/signals')) return renderSignals();
  if (path.startsWith('/players')) return renderPlayers();
  if (path.startsWith('/sources')) return renderSources();
  return renderHome();
}

document.addEventListener('click', e => {
  const nav = e.target.closest('[data-nav]');
  if (nav && !e.metaKey && !e.ctrlKey && !e.shiftKey) {
    e.preventDefault();
    routeTo(nav.dataset.nav, true);
    return;
  }
  const postCat = e.target.closest('[data-post-cat]');
  if (postCat) { state.postCat = postCat.dataset.postCat; renderHome(); return; }
  const sigCat = e.target.closest('[data-sig-cat]');
  if (sigCat) { state.sigCat = sigCat.dataset.sigCat; renderSignals(); return; }
  const pCat = e.target.closest('[data-player-cat]');
  if (pCat) { state.playerCat = pCat.dataset.playerCat; renderPlayers(); return; }
  const playerBtn = e.target.closest('[data-player]');
  if (playerBtn) {
    state.sigPlayer = playerBtn.dataset.player;
    routeTo('/signals', true);
  }
});

$('#lang-toggle').addEventListener('click', () => {
  lang = lang === 'zh' ? 'en' : 'zh';
  localStorage.setItem('blog_lang', lang);
  routeTo(location.pathname, false);
});

$('#blog-logout').addEventListener('click', async () => {
  if (!me) return;
  await fetch('/api/v1/logout', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': me.csrf }, body: '{}' });
  me = null;
  overview = null;
  await bootstrap();
});

window.addEventListener('popstate', () => { if (me) routeTo(location.pathname, false); });

async function doLogin(path, body = {}) {
  const r = await fetch('/auth/' + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': loginConfig.csrf },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(data.detail || '登录失败');
  await bootstrap();
}

async function bootstrap() {
  try {
    const res = await fetch('/api/v1/me');
    if (!res.ok) throw new Error('unauthenticated');
    me = await res.json();
    $('#blog-login').hidden = true;
    $('#blog-shell').hidden = false;
    $('#user-badge').textContent = me.email;
    $('#user-badge').hidden = false;
    $('#blog-logout').hidden = false;
    await routeTo(location.pathname, false);
  } catch {
    me = null;
    overview = null;
    $('#blog-shell').hidden = true;
    $('#blog-login').hidden = false;
    loginConfig = await (await fetch('/auth/config')).json();
    $('#dev-login').hidden = !loginConfig.dev_login;
    $('#dev-login').onclick = () => doLogin('dev').catch(e => { $('#login-note').textContent = e.message; });
    if (loginConfig.google_client_id) {
      const init = () => {
        google.accounts.id.initialize({
          client_id: loginConfig.google_client_id,
          hd: loginConfig.domain,
          callback: r => doLogin('google', { credential: r.credential }).catch(e => { $('#login-note').textContent = e.message; }),
        });
        $('#google-signin').replaceChildren();
        google.accounts.id.renderButton($('#google-signin'), { theme: 'outline', size: 'large', text: 'signin_with', locale: 'zh_CN' });
      };
      if (window.google) init();
      else {
        const script = document.createElement('script');
        script.src = 'https://accounts.google.com/gsi/client';
        script.onload = init;
        script.onerror = () => { $('#login-note').textContent = 'Google 登录组件未加载，请检查网络后刷新。'; };
        document.head.append(script);
      }
    } else {
      $('#login-note').textContent = loginConfig.dev_login ? '开发环境：仅本机可使用开发登录。' : 'Google 登录尚未配置，请联系管理员。';
    }
  }
}

bootstrap().catch(err => {
  $('#app').innerHTML = `<div class="empty-box">加载失败：${esc(err.message)}</div>`;
});
