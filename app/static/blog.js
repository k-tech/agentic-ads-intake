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

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* storage unavailable */ } },
};

const LABELS = {
  zh: {
    siteName: '智能体广告观察',
    footerDesc: 'FeedMob 对智能体广告的持续观察。每日简报由 AI 根据原文自动整理，每篇文章都附原文出处。',
    loading: '加载中…',
    loadFailed: '内容暂时无法加载，请稍后刷新重试。',
    eyebrow: 'FeedMob Research',
    lede: '追踪 AI 智能体如何进入广告投放、程序化交易与协议标准：平台发布了什么、走到了哪一步、还缺什么。',
    postsCount: n => `共 ${n} 篇`,
    updated: d => `最近更新 ${d}`,
    subscribe: 'RSS 订阅',
    featured: '精选',
    latestDaily: '最新简报',
    allDaily: '查看全部简报',
    archive: '全部文章',
    all: '全部',
    research: '深度研究',
    daily: '每日简报',
    search: '搜索标题、摘要或公司…',
    noMatch: '没有符合条件的文章。',
    clear: '清除筛选',
    read: '阅读全文',
    minRead: n => `${n} 分钟阅读`,
    sources: n => `${n} 条出处`,
    back: '全部文章',
    notFound: '没有找到这篇文章，可能已下线或链接有误。',
    toc: '目录',
    players: '涉及公司',
    refs: '参考来源',
    refsNote: '摘要由系统根据原文生成，引文为原文摘录，事实以原文为准。',
    summary: '摘要与原文摘录',
    tags: '标签',
    newer: '较新',
    older: '较早',
    protocol: '协议标准',
    platform: '平台动态',
    buy_sell_agent: '买卖方 Agent',
    mcp_tools: 'MCP 工具',
    market_map: '市场地图',
  },
  en: {
    siteName: 'Agentic Ads Observatory',
    footerDesc: 'FeedMob’s ongoing watch on agentic advertising. Daily briefs are compiled by AI from primary sources; every post links to its sources.',
    loading: 'Loading…',
    loadFailed: 'Content could not be loaded. Please refresh in a moment.',
    eyebrow: 'FeedMob Research',
    lede: 'Tracking how AI agents are entering ad buying, programmatic trading and industry protocols: what shipped, how far it got, and what is still missing.',
    postsCount: n => `${n} posts`,
    updated: d => `Updated ${d}`,
    subscribe: 'Subscribe via RSS',
    featured: 'Featured',
    latestDaily: 'Latest briefs',
    allDaily: 'All daily briefs',
    archive: 'All posts',
    all: 'All',
    research: 'Deep dives',
    daily: 'Daily briefs',
    search: 'Search titles, summaries or companies…',
    noMatch: 'No posts match.',
    clear: 'Clear filters',
    read: 'Read',
    minRead: n => `${n} min read`,
    sources: n => `${n} sources`,
    back: 'All posts',
    notFound: 'This post could not be found. It may have been removed or the link is wrong.',
    toc: 'Contents',
    players: 'Companies',
    refs: 'Sources',
    refsNote: 'Summaries are machine-generated from the original text; quotes are verbatim excerpts. The original source is authoritative.',
    summary: 'Summary and excerpt',
    tags: 'Tags',
    newer: 'Newer',
    older: 'Older',
    protocol: 'Protocols',
    platform: 'Platforms',
    buy_sell_agent: 'Buy/sell agents',
    mcp_tools: 'MCP tools',
    market_map: 'Market map',
  },
};

let lang = store.get('blog_lang') === 'en' ? 'en' : 'zh';
let posts = null;
const postCache = new Map();
const state = { kind: 'all', q: '' };

const t = (key, ...args) => {
  const v = LABELS[lang][key];
  return typeof v === 'function' ? v(...args) : (v ?? key);
};

const kindOf = p => (/daily/i.test(p.author_name || '') ? 'daily' : 'research');
const dateOf = p => p.published_at || p.updated_at;
const titleOf = p => (lang === 'en' && p.title_en) ? p.title_en : p.title;
const excerptOf = p => (lang === 'en' && p.excerpt_en) ? p.excerpt_en : (p.excerpt || '');

function kicker(p) {
  const parts = [t(kindOf(p))];
  if (p.category && p.category !== 'briefing' && LABELS[lang][p.category]) parts.push(t(p.category));
  return parts.join(' · ');
}

function toDate(v) {
  if (!v) return null;
  const d = /^\d{4}-\d{2}-\d{2}$/.test(v) ? new Date(v + 'T12:00:00+08:00') : new Date(v);
  return Number.isNaN(d.getTime()) ? null : d;
}

function fmtDate(v, opts = { year: 'numeric', month: 'short', day: 'numeric' }) {
  const d = toDate(v);
  if (!d) return '';
  return d.toLocaleDateString(lang === 'zh' ? 'zh-CN' : 'en-US', { timeZone: 'Asia/Shanghai', ...opts });
}

function dateStack(v) {
  const d = toDate(v);
  if (!d) return '';
  const md = fmtDate(v, { month: 'short', day: 'numeric' });
  const y = fmtDate(v, { year: 'numeric' });
  return `<time class="row-date" datetime="${esc(d.toISOString())}"><span>${esc(md)}</span><small>${esc(y)}</small></time>`;
}

/* ---------- Markdown ---------- */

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
    const rows = tableRows.filter(r => !/^\|?[\s:-]+\|[\s:|-]*$/.test(r.trim()));
    if (rows.length) {
      const parseRow = r => r.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(c => c.trim());
      const head = parseRow(rows[0]);
      const body = rows.slice(1).map(parseRow);
      html.push('<div class="table-wrap"><table><thead><tr>' + head.map(c => `<th>${renderInlineMd(c)}</th>`).join('') + '</tr></thead><tbody>'
        + body.map(r => '<tr>' + r.map(c => `<td>${renderInlineMd(c)}</td>`).join('') + '</tr>').join('')
        + '</tbody></table></div>');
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
    if (line.startsWith('|')) {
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
    const hMatch = line.match(/^(#{1,4})\s+(.+)$/);
    if (hMatch) {
      flushList();
      const level = Math.min(Math.max(hMatch[1].length, 2), 4);
      const text = hMatch[2].replace(/\*\*/g, '');
      const id = 'sec-' + (toc.length + 1);
      if (level <= 3) toc.push({ id, level, text });
      html.push(`<h${level} id="${id}">${renderInlineMd(text)}</h${level}>`);
      continue;
    }
    const ulMatch = line.match(/^[-*]\s+(.+)$/);
    if (ulMatch) {
      if (inList !== 'ul') { flushList(); inList = 'ul'; html.push('<ul>'); }
      html.push(`<li>${renderInlineMd(ulMatch[1])}</li>`);
      continue;
    }
    const olMatch = line.match(/^\d+[.)]\s+(.+)$/);
    if (olMatch) {
      if (inList !== 'ol') { flushList(); inList = 'ol'; html.push('<ol>'); }
      html.push(`<li>${renderInlineMd(olMatch[1])}</li>`);
      continue;
    }
    if (/^(-{3,}|\*{3,})$/.test(line)) { flushList(); html.push('<hr>'); continue; }
    flushList();
    html.push(`<p>${renderInlineMd(line)}</p>`);
  }
  flushList(); flushQuote(); flushTable();
  if (inCode) html.push(`<pre><code>${esc(codeLines.join('\n'))}</code></pre>`);
  return { html: html.join('\n'), toc };
}

/* ---------- Shared chrome ---------- */

function setMeta(title, description) {
  document.title = title;
  const m = document.querySelector('meta[name="description"]');
  if (m && description) m.setAttribute('content', description);
}

function renderChrome() {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  $('#brand-name').textContent = t('siteName');
  $('#footer-desc').textContent = t('footerDesc');
  document.querySelectorAll('[data-lang]').forEach(b => {
    b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
  });
}

const byDate = (a, b) => (toDate(dateOf(b))?.getTime() || 0) - (toDate(dateOf(a))?.getTime() || 0);

/* ---------- Home ---------- */

function postRow(p) {
  return `<article class="row">
    ${dateStack(dateOf(p))}
    <div class="row-body">
      <p class="kicker kind-${kindOf(p)}">${esc(kicker(p))}</p>
      <h3><a href="/post/${esc(p.slug)}" data-nav="/post/${esc(p.slug)}">${esc(titleOf(p))}</a></h3>
      <p class="row-excerpt">${esc(excerptOf(p))}</p>
      <p class="byline">${esc(p.author_name)} · ${esc(t('minRead', p.reading_minutes || 1))}</p>
    </div>
  </article>`;
}

function filteredPosts() {
  const q = state.q.trim().toLowerCase();
  return posts.filter(p => {
    if (state.kind !== 'all' && kindOf(p) !== state.kind) return false;
    if (!q) return true;
    const hay = [p.title, p.title_en, p.excerpt, p.excerpt_en, ...(p.players || []), ...(p.tags || [])].join(' ').toLowerCase();
    return hay.includes(q);
  });
}

function renderList() {
  const list = filteredPosts();
  $('#post-list').innerHTML = list.length
    ? list.map(postRow).join('')
    : `<div class="state-box">${esc(t('noMatch'))} <button type="button" class="link-btn" data-clear>${esc(t('clear'))}</button></div>`;
  document.querySelectorAll('[data-kind]').forEach(b => {
    b.setAttribute('aria-pressed', String(b.dataset.kind === state.kind));
  });
}

function renderHome() {
  const counts = { all: posts.length, research: 0, daily: 0 };
  posts.forEach(p => { counts[kindOf(p)] += 1; });
  const featured = posts.find(p => p.featured) || posts.find(p => kindOf(p) === 'research') || posts[0];
  const latest = posts.filter(p => kindOf(p) === 'daily' && p !== featured).slice(0, 4);
  const newest = posts[0];

  setMeta(lang === 'zh' ? '智能体广告观察 · FeedMob' : 'Agentic Ads Observatory · FeedMob', t('lede'));

  const featureHtml = featured ? `<article class="feature">
      <p class="kicker kind-${kindOf(featured)}">${esc(t('featured'))} · ${esc(kicker(featured))}</p>
      <h2><a href="/post/${esc(featured.slug)}" data-nav="/post/${esc(featured.slug)}">${esc(titleOf(featured))}</a></h2>
      <p class="feature-excerpt">${esc(excerptOf(featured))}</p>
      <p class="byline">${esc(featured.author_name)} · ${esc(fmtDate(dateOf(featured)))} · ${esc(t('minRead', featured.reading_minutes || 1))} · ${esc(t('sources', (featured.source_item_ids || []).length))}</p>
      <a class="btn" href="/post/${esc(featured.slug)}" data-nav="/post/${esc(featured.slug)}">${esc(t('read'))} <span aria-hidden="true">→</span></a>
    </article>` : '';

  const latestHtml = latest.length ? `<aside class="latest" aria-labelledby="latest-h">
      <h2 id="latest-h">${esc(t('latestDaily'))}</h2>
      <ol>
        ${latest.map(p => `<li>
          <time datetime="${esc(dateOf(p) || '')}">${esc(fmtDate(dateOf(p), { month: 'short', day: 'numeric' }))}</time>
          <a href="/post/${esc(p.slug)}" data-nav="/post/${esc(p.slug)}">${esc(titleOf(p))}</a>
        </li>`).join('')}
      </ol>
      <button type="button" class="link-btn" data-jump-kind="daily">${esc(t('allDaily'))} →</button>
    </aside>` : '';

  $('#app').innerHTML = `
    <section class="intro">
      <p class="eyebrow">${esc(t('eyebrow'))}</p>
      <h1>${esc(t('siteName'))}</h1>
      <p class="lede">${esc(t('lede'))}</p>
      <p class="intro-meta">
        <span>${esc(t('postsCount', posts.length))}</span>
        ${newest ? `<span>${esc(t('updated', fmtDate(dateOf(newest))))}</span>` : ''}
        <a href="/feed.xml">${esc(t('subscribe'))}</a>
      </p>
    </section>

    ${featured ? `<section class="top ${latest.length ? '' : 'top-single'}">${featureHtml}${latestHtml}</section>` : ''}

    <section class="archive" id="archive" aria-labelledby="archive-h">
      <div class="archive-head">
        <h2 id="archive-h">${esc(t('archive'))}</h2>
        <div class="archive-tools">
          <div class="seg" role="group" aria-label="${esc(t('archive'))}">
            ${['all', 'research', 'daily'].map(k => `<button type="button" data-kind="${k}" aria-pressed="${state.kind === k}">${esc(t(k))}<span class="count">${counts[k]}</span></button>`).join('')}
          </div>
          <input id="post-search" class="search" type="search" placeholder="${esc(t('search'))}" aria-label="${esc(t('search'))}" value="${esc(state.q)}">
        </div>
      </div>
      <div id="post-list" class="rows"></div>
    </section>
  `;
  renderList();
  $('#post-search').addEventListener('input', e => { state.q = e.target.value; renderList(); });
}

/* ---------- Post ---------- */

function signalSummary(s) {
  return lang === 'en' ? (s.summary_en || s.summary_zh || '') : (s.summary_zh || s.summary_en || '');
}

function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return ''; }
}

function renderRef(s, i) {
  const url = safeUrl(s.url);
  const source = s.source_name || hostOf(s.url);
  const date = fmtDate(s.published_at || s.published_date);
  const sum = signalSummary(s);
  return `<li id="ref-${i + 1}">
    <a class="ref-title" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(s.title)}<span aria-hidden="true"> ↗</span></a>
    <span class="ref-meta">${esc([source, date].filter(Boolean).join(' · '))}</span>
    ${(sum || s.evidence) ? `<details>
      <summary>${esc(t('summary'))}</summary>
      ${sum ? `<p>${esc(sum)}</p>` : ''}
      ${s.evidence ? `<blockquote>${esc(s.evidence)}</blockquote>` : ''}
    </details>` : ''}
  </li>`;
}

function neighborNav(post) {
  const sorted = [...posts].sort(byDate);
  const i = sorted.findIndex(p => p.slug === post.slug);
  if (i < 0) return '';
  const newer = sorted[i - 1];
  const older = sorted[i + 1];
  const link = (p, label, cls) => p ? `<a class="${cls}" href="/post/${esc(p.slug)}" data-nav="/post/${esc(p.slug)}">
      <small>${esc(label)}</small><span>${esc(titleOf(p))}</span></a>` : '<span></span>';
  if (!newer && !older) return '';
  return `<nav class="post-nav">${link(newer, '← ' + t('newer'), 'newer')}${link(older, t('older') + ' →', 'older')}</nav>`;
}

async function loadPost(slug) {
  if (postCache.has(slug)) return postCache.get(slug);
  const res = await fetch('/api/public/posts/' + encodeURIComponent(slug));
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(String(res.status));
  const post = await res.json();
  postCache.set(slug, post);
  return post;
}

async function renderPost(slug) {
  $('#app').innerHTML = `<div class="state-box">${esc(t('loading'))}</div>`;
  const post = await loadPost(slug);
  if (!post) {
    setMeta(t('siteName') + ' · FeedMob');
    $('#app').innerHTML = `<div class="state-box"><p>${esc(t('notFound'))}</p><a class="btn" href="/" data-nav="/">${esc(t('back'))}</a></div>`;
    return;
  }
  const bodyMd = (lang === 'en' && post.content_en_md) ? post.content_en_md : (post.content_md || post.content_en_md);
  const { html, toc } = renderMarkdown(bodyMd);
  const refs = post.cited_signals || [];
  const players = post.players || [];
  const tags = post.tags || [];
  setMeta(`${titleOf(post)} · FeedMob`, excerptOf(post));

  $('#app').innerHTML = `
    <div class="post-grid">
      <article class="post">
        <a class="back" href="/" data-nav="/">← ${esc(t('back'))}</a>
        <header class="post-head">
          <p class="kicker kind-${kindOf(post)}">${esc(kicker(post))}</p>
          <h1>${esc(titleOf(post))}</h1>
          ${excerptOf(post) ? `<p class="post-lede">${esc(excerptOf(post))}</p>` : ''}
          <p class="byline">
            <span>${esc(post.author_name)}</span>
            <span>${esc(fmtDate(dateOf(post)))}</span>
            <span>${esc(t('minRead', post.reading_minutes || 1))}</span>
            ${refs.length ? `<a href="#refs">${esc(t('sources', refs.length))}</a>` : ''}
          </p>
        </header>

        <div class="prose">${html}</div>

        ${refs.length ? `<section class="refs" id="refs" aria-labelledby="refs-h">
          <h2 id="refs-h">${esc(t('refs'))} <span class="count">${refs.length}</span></h2>
          <ol>${refs.map(renderRef).join('')}</ol>
          <p class="refs-note">${esc(t('refsNote'))}</p>
        </section>` : ''}

        ${tags.length ? `<div class="tags" aria-label="${esc(t('tags'))}">${tags.slice(0, 12).map(x => `<span>${esc(x)}</span>`).join('')}</div>` : ''}

        ${neighborNav(post)}
      </article>

      ${(toc.length || players.length) ? `<aside class="post-aside">
        ${toc.length > 1 ? `<nav class="toc" aria-labelledby="toc-h">
          <h2 id="toc-h">${esc(t('toc'))}</h2>
          ${toc.map(h => `<a href="#${h.id}" class="${h.level > 2 ? 'sub' : ''}">${esc(h.text)}</a>`).join('')}
        </nav>` : ''}
        ${players.length ? `<div class="aside-block">
          <h2>${esc(t('players'))}</h2>
          <p class="players">${players.slice(0, 16).map(esc).join('<span aria-hidden="true"> · </span>')}${players.length > 16 ? ` <span class="muted">+${players.length - 16}</span>` : ''}</p>
        </div>` : ''}
      </aside>` : ''}
    </div>
  `;
  trackToc();
}

/* ---------- Reading progress & TOC highlight ---------- */

let tocObserver = null;
function trackToc() {
  tocObserver?.disconnect();
  const links = [...document.querySelectorAll('.toc a')];
  if (!links.length || !('IntersectionObserver' in window)) return;
  const map = new Map(links.map(a => [a.getAttribute('href').slice(1), a]));
  tocObserver = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (en.isIntersecting) {
        links.forEach(a => a.classList.remove('active'));
        map.get(en.target.id)?.classList.add('active');
      }
    });
  }, { rootMargin: '-80px 0px -70% 0px' });
  map.forEach((_, id) => { const el = document.getElementById(id); if (el) tocObserver.observe(el); });
}

function updateProgress() {
  const bar = $('#read-progress');
  const post = document.querySelector('.post');
  if (!post) { bar.style.transform = 'scaleX(0)'; return; }
  const rect = post.getBoundingClientRect();
  const total = rect.height - window.innerHeight;
  const ratio = total > 0 ? Math.min(Math.max(-rect.top / total, 0), 1) : 1;
  bar.style.transform = `scaleX(${ratio})`;
}
window.addEventListener('scroll', updateProgress, { passive: true });

/* ---------- Routing ---------- */

async function routeTo(path, push) {
  renderChrome();
  if (push) {
    if (path !== location.pathname) history.pushState(null, '', path);
    window.scrollTo(0, 0);
  }
  if (!posts) {
    const r = await fetch('/api/public/overview');
    if (!r.ok) throw new Error(String(r.status));
    posts = ((await r.json()).posts || []).sort(byDate);
  }
  const m = path.match(/^\/post\/([^/]+)/);
  if (m) await renderPost(decodeURIComponent(m[1]));
  else renderHome();
  updateProgress();
}

function go(path, push) {
  routeTo(path, push).catch(() => {
    $('#app').innerHTML = `<div class="state-box">${esc(t('loadFailed'))}</div>`;
  });
}

document.addEventListener('click', e => {
  const nav = e.target.closest('[data-nav]');
  if (nav && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    go(nav.dataset.nav, true);
    return;
  }
  const kind = e.target.closest('[data-kind]');
  if (kind) { state.kind = kind.dataset.kind; renderList(); return; }
  const jump = e.target.closest('[data-jump-kind]');
  if (jump) {
    state.kind = jump.dataset.jumpKind;
    state.q = '';
    const s = $('#post-search'); if (s) s.value = '';
    renderList();
    $('#archive')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }
  if (e.target.closest('[data-clear]')) {
    state.kind = 'all';
    state.q = '';
    const s = $('#post-search'); if (s) s.value = '';
    renderList();
    return;
  }
  const l = e.target.closest('[data-lang]');
  if (l && l.dataset.lang !== lang) {
    lang = l.dataset.lang;
    store.set('blog_lang', lang);
    const y = window.scrollY;
    routeTo(location.pathname, false).then(() => window.scrollTo(0, y)).catch(() => go(location.pathname, false));
  }
});

window.addEventListener('popstate', () => go(location.pathname, false));

go(location.pathname, false);
