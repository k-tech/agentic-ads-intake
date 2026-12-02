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
    rss: 'RSS',
    footerDesc: '人工编辑的深度专栏，追踪智能体广告、CTV、效果广告与协议标准的一线进展。',
    eyebrow: 'FEEDMOB RESEARCH · CTV · PERFORMANCE · AGENTIC AD TECH',
    heroTitle: '智能体正在重写广告投放、协议标准与媒介交易',
    heroSub: '由人工编辑维护的深度成稿：追踪 Meta、Google、TikTok、Amazon、TTD、AdCP 与 IAB AAMP 等一线玩家到底做到了哪一步。',
    statPosts: '篇深度成稿',
    featuredTag: '主推专题 · Featured Briefing',
    readFull: '阅读全文 →',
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
    searchPostsPlaceholder: '搜索专栏文章…',
    editorialAngle: 'FeedMob 选题视角',
    evidenceSummary: '查看原文证据摘录',
    otherLangSummary: '查看英文原文摘要',
    openOriginal: '查看原文出处 ↗',
    backHome: '← 返回深度专栏',
    tocTitle: '文章目录',
    playersInvolved: '涉及玩家',
    citedSignalsTitle: '本文引用的核验信源',
    citedSignalsSub: '点击任意原文链接可核查一手发布内容与摘录证据。',
    noPosts: '当前筛选下暂无已发布专栏文章。',
    minRead: '分钟阅读',
    citedCount: '条引用信源',
  },
  en: {
    brandSub: 'Agentic Ads Observatory',
    navHome: 'Briefings',
    rss: 'RSS',
    footerDesc: 'Human-edited briefings on agentic advertising, CTV, performance ads, and industry protocols.',
    eyebrow: 'FEEDMOB RESEARCH · CTV · PERFORMANCE · AGENTIC AD TECH',
    heroTitle: 'How AI Agents Are Rewriting Ad Buying, Protocols & Workflows',
    heroSub: 'Human-edited briefings tracking what Meta, Google, TikTok, Amazon, The Trade Desk, AdCP, and IAB Tech Lab have actually shipped.',
    statPosts: 'Published Briefings',
    featuredTag: 'Featured Briefing',
    readFull: 'Read Briefing →',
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
    searchPostsPlaceholder: 'Search briefings…',
    editorialAngle: 'FeedMob Editorial Angle',
    evidenceSummary: 'Verbatim Evidence Quote',
    otherLangSummary: 'Chinese Summary',
    openOriginal: 'Primary Source ↗',
    backHome: '← Back to Briefings',
    tocTitle: 'On This Page',
    playersInvolved: 'Players Mentioned',
    citedSignalsTitle: 'Cited Grounded Signals',
    citedSignalsSub: 'Every factual claim links back to a source-grounded signal and original URL.',
    noPosts: 'No published briefings match this filter yet.',
    minRead: 'min read',
    citedCount: 'cited signals',
  },
};

const CATEGORIES = ['briefing', 'platform', 'protocol', 'buy_sell_agent', 'mcp_tools', 'market_map'];

let lang = localStorage.getItem('blog_lang') === 'en' ? 'en' : 'zh';
let overview = null;
let state = { postCat: '', postQ: '' };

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

function playerChips(players, limit = 8) {
  return (players || []).slice(0, limit).map(pl => `<span class="player-chip">${esc(pl)}</span>`).join('');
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
    ${(s.players && s.players.length) ? `<div class="chip-list">${playerChips(s.players)}</div>` : ''}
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
  document.querySelectorAll('[data-tab]').forEach(a => { a.textContent = t('navHome'); });
  document.querySelectorAll('[data-foot="home"]').forEach(a => { a.textContent = t('navHome'); });
  document.querySelectorAll('[data-foot="rss"]').forEach(a => { a.textContent = t('rss'); });
  $('#footer-desc').textContent = t('footerDesc');
  $('#lang-toggle').textContent = lang === 'zh' ? 'EN / 中文' : '中文 / EN';
}

function renderHome() {
  const { stats, posts } = overview;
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
      ${(featured.players && featured.players.length) ? `<div class="chip-list" style="margin-bottom:20px">${playerChips(featured.players, 7)}</div>` : ''}
      <a class="btn-primary" href="/post/${esc(featured.slug)}" data-nav="/post/${esc(featured.slug)}">${esc(t('readFull'))}</a>
    </div>
    <aside class="featured-aside">
      <div class="meta-row" style="justify-content:space-between;padding-top:10px">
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
            ${(p.players && p.players.length) ? `<div class="chip-list">${playerChips(p.players, 5)}</div>` : ''}
          </div>
          <div class="card-footer">
            <span>${esc(p.author_name)} · ${esc((p.source_item_ids || []).length)} ${esc(t('citedCount'))}</span>
            <a href="/post/${esc(p.slug)}" data-nav="/post/${esc(p.slug)}">${esc(t('readFull'))}</a>
          </div>
        </article>
      `).join('')}</div>` : `<div class="empty-box">${esc(t('noPosts'))}</div>`}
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
          ${(post.players && post.players.length) ? `<div class="chip-list">${playerChips(post.players)}</div>` : ''}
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
          <div class="chip-list">${playerChips(post.players)}</div>
        </div>` : ''}
      </aside>
    </div>
  `;
}

async function routeTo(path, push) {
  renderChrome();
  if (!overview) {
    const r = await fetch('/api/public/overview');
    if (!r.ok) {
      $('#app').innerHTML = `<div class="empty-box">加载失败（${r.status}）。请稍后重试。</div>`;
      return;
    }
    overview = await r.json();
  }
  if (push) history.pushState(null, '', path);
  const postMatch = path.match(/^\/post\/([^/]+)/);
  if (postMatch) {
    await renderPostDetail(decodeURIComponent(postMatch[1]));
    return;
  }
  document.title = 'FeedMob · Agentic Ads Observatory | 智能体广告观察站';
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
  if (postCat) { state.postCat = postCat.dataset.postCat; renderHome(); }
});

$('#lang-toggle').addEventListener('click', () => {
  lang = lang === 'zh' ? 'en' : 'zh';
  localStorage.setItem('blog_lang', lang);
  routeTo(location.pathname, false);
});

window.addEventListener('popstate', () => { routeTo(location.pathname, false); });

routeTo(location.pathname, false).catch(err => {
  $('#app').innerHTML = `<div class="empty-box">加载失败：${esc(err.message)}</div>`;
});
