import { createPublicAnalytics } from './analytics.js?v=ai3102-1';

const analytics = createPublicAnalytics();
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
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* storage unavailable */ } },
};

const LABELS = {
  zh: {
    siteName: '智能体广告洞察', subtitle: '来自 FeedMob 广告从业者的解读、判断与实践。', retry: '重新加载',
    home: '本期精选', cover: '封面文章', start: '从这篇开始读', more: '继续阅读', browse: '浏览全部',
    footerDesc: 'FeedMob 对智能体广告的持续观察。每日简报由 AI 根据原文自动整理，每篇文章都附原文出处。',
    unavailable: '暂无此语言版本。',
    loading: '加载中…',
    loadFailed: '内容暂时无法加载。',
    bodyLoadFailed: '正文暂时无法加载。',
    eyebrow: 'FeedMob Research',
    lede: '来自 FeedMob 广告从业者的解读、判断与实践。',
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
    siteName: 'Agentic Ads Insights', subtitle: 'Insights and field notes on AI agents in advertising, by FeedMob.', retry: 'Try again',
    home: 'Highlights', cover: 'Cover story', start: 'Start with this story', more: 'Further reading', browse: 'Browse all',
    footerDesc: 'FeedMob’s ongoing watch on agentic advertising. Daily briefs are compiled by AI from primary sources; every post links to its sources.',
    unavailable: 'This edition is unavailable.',
    loading: 'Loading…',
    loadFailed: 'Content could not be loaded.',
    bodyLoadFailed: 'The article body could not be loaded.',
    eyebrow: 'FeedMob Research',
    lede: 'Insights and field notes on AI agents in advertising, by FeedMob.',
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

function preferredLanguage() {
  const requested = new URLSearchParams(location.search).get('lang');
  if (requested === 'zh' || requested === 'en') return requested;
  // The first HTTP response already selected the available edition for a bare article.
  return document.documentElement.lang === 'zh-CN' ? 'zh' : 'en';
}

let lang = preferredLanguage();
let posts = null;
const state = { kind: 'all', q: '' };

const t = (key, ...args) => {
  const v = LABELS[lang][key];
  return typeof v === 'function' ? v(...args) : (v ?? key);
};

const kindOf = p => (/daily/i.test(p.author_name || '') ? 'daily' : 'research');
const dateOf = p => p.published_at || p.updated_at;
const titleOf = p => lang === 'en' ? p.display_title_en : p.title;
const excerptOf = p => lang === 'en' ? p.display_excerpt_en : p.excerpt;
const editionPosts = () => posts.filter(p => p.edition_urls[lang]);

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
  const format = value => esc(value)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>');
  const links = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g;
  let html = '';
  let end = 0;
  for (const match of text.matchAll(links)) {
    const [markup, label, url] = match;
    html += format(text.slice(end, match.index));
    html += `<a href="${esc(safeUrl(url))}" target="_blank" rel="noopener noreferrer">${format(label)}</a>`;
    end = match.index + markup.length;
  }
  return html + format(text.slice(end));
}

function renderMarkdown(md) {
  const lines = String(md || '').replace(/\r\n/g, '\n').split('\n');
  const html = [];
  const toc = [];
  let headingCount = 0;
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
      const id = 'sec-' + (++headingCount);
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
  for (const tag of document.querySelectorAll('meta[name="description"], meta[property="og:description"], meta[name="twitter:description"]')) {
    tag.content = description || t('lede');
  }
  for (const tag of document.querySelectorAll('meta[property="og:title"], meta[name="twitter:title"]')) {
    tag.content = title;
  }
}

function setEditionLinks(urls = {}) {
  document.head.querySelectorAll('link[rel="canonical"], link[rel="alternate"][hreflang]').forEach(link => link.remove());
  const canonical = urls[lang] || Object.values(urls)[0];
  if (!canonical) return;
  const link = document.createElement('link');
  link.rel = 'canonical';
  link.href = canonical;
  document.head.append(link);
  for (const [language, href] of Object.entries(urls)) {
    const alternate = document.createElement('link');
    alternate.rel = 'alternate';
    alternate.hreflang = language;
    alternate.href = href;
    document.head.append(alternate);
  }
}

function listingEditions(section) {
  const url = new URL('/', document.querySelector('meta[name="aa-analytics"]').dataset.publicOrigin);
  if (['daily', 'research', 'all'].includes(section)) url.searchParams.set('section', section);
  return Object.fromEntries(['zh', 'en'].map(language => {
    url.searchParams.set('lang', language);
    return [language, url.href];
  }));
}

function renderChrome() {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  $('#brand-name').textContent = t('siteName');
  $('#brand-sub').textContent = t('subtitle');
  $('.lang-switch').setAttribute('aria-label', lang === 'en' ? 'Language' : '语言');
  $('.sections').setAttribute('aria-label', lang === 'en' ? 'Sections' : '栏目');
  document.querySelectorAll('[data-section]').forEach(link => {
    link.textContent = t(link.dataset.section === 'all' ? 'archive' : link.dataset.section);
  });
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
      <h3><a href="${esc(editionPath(postPath(p)))}" data-nav="/post/${esc(p.slug)}">${esc(titleOf(p))}</a></h3>
      <p class="row-excerpt">${esc(excerptOf(p))}</p>
      <p class="byline">${esc(p.author_name)} · ${esc(t('minRead', p.reading_minutes || 1))}</p>
    </div>
  </article>`;
}

function filteredPosts() {
  const q = state.q.trim().toLowerCase();
  return editionPosts().filter(p => {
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

}

function postPath(post) {
  return '/post/' + encodeURIComponent(post.slug);
}

function markSection(section) {
  document.querySelectorAll('[data-section]').forEach(link => {
    if (link.dataset.section === section) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
}

function storyCard(post) {
  const image = { protocol: 'protocol', mcp_tools: 'tools', buy_sell_agent: 'buying' }[post.category] || 'buying';
  const path = esc(postPath(post));
  return `<article class="story-card"><a href="${path}" data-nav="${path}">
    <div class="story-art"><img src="/static/press-${image}.webp" alt="" loading="lazy"></div>
    <div class="card-copy"><p class="kicker">${esc(kicker(post))}</p>
    <h3>${esc(titleOf(post))}</h3><p>${esc(excerptOf(post))}</p>
    <small>${esc(fmtDate(dateOf(post)))} · ${esc(t('minRead', post.reading_minutes || 1))}</small></div></a></article>`;
}

function renderHome() {
  markSection('home');
  setMeta(t('siteName'), t('lede'));
  const available = editionPosts();
  const lead = available.find(p => p.featured) || available.find(p => kindOf(p) === 'research') || available[0];
  if (!lead) {
    $('#app').innerHTML = `<div class="state-box">${esc(lang === 'en' ? 'No English articles yet.' : '暂无中文文章。')}</div>`;
    return;
  }
  const path = esc(postPath(lead));
  const related = available.filter(p => p !== lead && kindOf(p) === 'research').slice(0, 3);
  const briefs = available.filter(p => p !== lead && kindOf(p) === 'daily').slice(0, 3);
  $('#app').innerHTML = `
    <section class="cover" aria-labelledby="cover-title">
      <div class="cover-copy">
        <p class="kicker cover-kicker">${esc(t('cover'))} <span> / </span> ${esc(kicker(lead))}</p>
        <h1 id="cover-title"><a href="${path}" data-nav="${path}">${esc(titleOf(lead))}</a></h1>
        <p class="deck">${esc(excerptOf(lead))}</p>
        <div class="cover-actions"><a class="btn" href="${path}" data-nav="${path}">${esc(t('start'))} <span aria-hidden="true">→</span></a>
        <small>${esc(t('minRead', lead.reading_minutes || 1))}</small></div>
      </div>
      <a class="cover-art" href="${path}" data-nav="${path}" aria-label="${esc(titleOf(lead))}"><img src="/static/edition-cover.webp" alt="" fetchpriority="high"></a>
    </section>
    ${related.length ? `<section class="shelf"><div class="shelf-head"><h2>${esc(t('research'))}</h2>
      <a href="/?section=research" data-nav="/?section=research">${esc(t('browse'))} →</a></div>
      <div class="story-grid">${related.map(storyCard).join('')}</div></section>` : ''}
    ${briefs.length ? `<section class="shelf"><div class="shelf-head"><h2>${esc(t('latestDaily'))}</h2>
      <a href="/?section=daily" data-nav="/?section=daily">${esc(t('allDaily'))} →</a></div>${briefs.map(postRow).join('')}</section>` : ''}
  `;
}

function renderArchive(section) {
  state.kind = section;
  markSection(section);
  const label = t(section === 'all' ? 'archive' : section);
  setMeta(label + ' · ' + t('siteName'), t('lede'));
  $('#app').innerHTML = `<section class="archive" id="archive"><div class="archive-head">
    <div><p class="kicker">FeedMob Research</p><h1>${esc(label)}</h1></div>
    <input id="post-search" class="search" type="search" placeholder="${esc(t('search'))}" aria-label="${esc(t('search'))}" value="${esc(state.q)}">
    </div><div id="post-list" class="rows"></div></section>`;
  renderList();
  $('#post-search').oninput = event => { state.q = event.target.value; renderList(); };
}

/* ---------- Post ---------- */

function signalSummary(s) {
  return lang === 'en' ? (s.display_summary_en || '') : (s.summary_zh || s.summary_en || '');
}

function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return ''; }
}

function renderRef(s, i) {
  const url = safeUrl(s.url);
  const source = s.source_name || hostOf(s.url);
  const date = fmtDate(s.published_at || s.published_date);
  const sum = signalSummary(s);
  const title = lang === 'en' && /\p{Script=Han}/u.test(s.title) ? s.title_en || hostOf(s.url) : s.title;
  return `<li id="ref-${i + 1}">
    <a class="ref-title" href="${esc(url)}" data-aa-source="references" data-source-id="${esc(s.id || `ref-${i + 1}`)}" target="_blank" rel="noopener noreferrer">${esc(title)}<span aria-hidden="true"> ↗</span></a>
    <span class="ref-meta">${esc([source, date].filter(Boolean).join(' · '))}</span>
    ${(sum || s.evidence) ? `<details>
      <summary>${esc(t('summary'))}</summary>
      ${sum ? `<p>${esc(sum)}</p>` : ''}
      ${s.evidence ? `<small>${esc(lang === 'en' ? 'Original quotation' : '原文摘录')}</small><blockquote>${esc(s.evidence)}</blockquote>` : ''}
    </details>` : ''}
  </li>`;
}

function neighborNav(post) {
  if (!posts) return '';
  const sorted = editionPosts().sort(byDate);
  const i = sorted.findIndex(p => p.slug === post.slug);
  if (i < 0) return '';
  const newer = sorted[i - 1];
  const older = sorted[i + 1];
  const link = (p, label, cls) => p ? `<a class="${cls}" href="${esc(editionPath(postPath(p)))}" data-nav="/post/${esc(p.slug)}">
      <small>${esc(label)}</small><span>${esc(titleOf(p))}</span></a>` : '<span></span>';
  if (!newer && !older) return '';
  return `<nav class="post-nav">${link(newer, '← ' + t('newer'), 'newer')}${link(older, t('older') + ' →', 'older')}</nav>`;
}

async function loadPost(slug, signal) {
  const res = await fetch('/api/public/posts/' + encodeURIComponent(slug), { signal });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}

function renderPost(post) {
  if (!post) {
    setMeta(t('siteName'));
    $('#app').innerHTML = `<div class="state-box"><p>${esc(t('notFound'))}</p><a class="btn" href="/?section=all" data-nav="/?section=all">${esc(t('back'))}</a></div>`;
    return;
  }
  const hasEdition = Boolean(post.edition_urls[lang]);
  const headline = hasEdition ? titleOf(post) : t('unavailable');
  const summary = hasEdition ? excerptOf(post).trim() : '';
  const bodyMd = hasEdition ? (lang === 'en' ? post.content_en_md : post.content_md) : '';
  const alternate = !hasEdition && Object.entries(post.edition_urls)[0];
  markSection(kindOf(post));
  const { html, toc } = renderMarkdown(bodyMd);
  const refs = hasEdition ? post.cited_signals || [] : [];
  const players = hasEdition ? post.players || [] : [];
  const tags = hasEdition ? (post.tags || []).filter(tag => lang === 'zh' || !/\p{Script=Han}/u.test(tag)) : [];
  setMeta(hasEdition ? `${headline} · ${t('siteName')}` : t('siteName'), summary);

  $('#app').innerHTML = `
    <div class="post-grid">
      <article class="post">
        <a class="back" href="/?section=all" data-nav="/?section=all">← ${esc(t('back'))}</a>
        <header class="post-head">
          <p class="kicker kind-${kindOf(post)}">${esc(kicker(post))}</p>
          <h1>${esc(headline)}</h1>
          ${summary ? `<p class="post-lede">${esc(summary)}</p>` : ''}
          <p class="byline">
            <span>${esc(post.author_name)}</span>
            <span>${esc(fmtDate(dateOf(post)))}</span>
            <span>${esc(t('minRead', post.reading_minutes || 1))}</span>
            ${refs.length ? `<a href="#refs">${esc(t('sources', refs.length))}</a>` : ''}
          </p>
        </header>

        <div class="prose">${html}${alternate
          ? `<a href="${esc(alternate[1])}" hreflang="${esc(alternate[0])}">${esc(alternate[0] === 'zh' ? 'Read in Chinese' : '阅读英文版')}</a>`
          : ''}</div>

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

function currentPath() { return location.pathname + location.search; }

let navigation;
let renderedPath;

function editionPath(path) {
  const url = new URL(path, location.origin);
  url.searchParams.set('lang', lang);
  return url.pathname + url.search + url.hash;
}

function updateLinks() {
  for (const link of document.querySelectorAll('[data-nav]')) {
    link.href = editionPath(link.dataset.nav);
  }
}

async function loadOverview(signal) {
  const response = await fetch('/api/public/overview', { signal });
  if (!response.ok) throw new Error(String(response.status));
  const overview = await response.json();
  if (!signal.aborted) posts = overview.posts.sort(byDate);
}

async function go(path, push = false, { retryBody = false } = {}) {
  analytics.beginNavigation();
  navigation?.abort();
  navigation = new AbortController();
  const { signal } = navigation;
  if (push && path !== currentPath()) history.pushState(null, '', path);
  lang = preferredLanguage();
  renderChrome();
  updateLinks();
  tocObserver?.disconnect();
  const url = new URL(path, location.origin);
  const match = url.pathname.match(/^\/post\/([^/]+)$/);
  const section = url.searchParams.get('section');
  const routeChanged = renderedPath && renderedPath !== currentPath();
  if (routeChanged) setEditionLinks();
  const previousPage = renderedPath?.split('?')[0];
  const serverBodyStatus = $('[data-article-body-status]');
  const bodyStatus = match && !routeChanged ? serverBodyStatus : null;
  const retryButton = bodyStatus?.querySelector('[data-retry]');
  if (retryButton) retryButton.disabled = true;
  if (url.searchParams.get('lang') !== lang) {
    history.replaceState(null, '', editionPath(path + location.hash));
  }
  renderedPath = currentPath();
  if (push) window.scrollTo({ top: 0, behavior: 'instant' });
  try {
    if (routeChanged && (serverBodyStatus || previousPage !== url.pathname)) {
      $('#app').innerHTML = `<div class="state-box">${esc(t('loading'))}</div>`;
    }
    if (!match) await loadOverview(signal);
    if (signal.aborted) return;
    let articleId = '';
    if (match) {
      // The overview only supplies neighboring links on an article page.
      const overview = !posts && !retryBody ? loadOverview(signal).catch(() => {}) : undefined;
      const [post] = await Promise.all([loadPost(decodeURIComponent(match[1]), signal), overview]);
      if (signal.aborted) return;
      if (!post) markSection(null);
      setEditionLinks(post?.edition_urls);
      renderPost(post);
      if (post) {
        articleId = post.id;
        const referenceIds = new Map((post.cited_signals || []).map(s => [safeUrl(s.url), s.id]));
        document.querySelectorAll('.prose a[href]').forEach((link, i) => {
          const target = new URL(link.href);
          if (!['https:', 'http:'].includes(target.protocol) || target.origin === location.origin) return;
          link.dataset.aaSource = 'body';
          link.dataset.sourceId = referenceIds.get(link.href) || `body-${i + 1}`;
        });
      }
    } else if (['daily', 'research', 'all'].includes(section)) {
      setEditionLinks(listingEditions(section));
      renderArchive(section);
    } else {
      setEditionLinks(listingEditions());
      renderHome();
    }
    updateLinks();
    // A missing article is not a successful page view.
    if (!match || articleId) {
      analytics.pageView({ href: location.href, title: document.title, language: lang,
        articleId, pageType: match ? 'article' : (['daily', 'research', 'all'].includes(section) ? 'archive' : 'home') });
    }
    if (push || retryBody) $('#app').focus({ preventScroll: true });
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  } catch (error) {
    if (signal.aborted) return;
    const retryControl = `<button class="link-btn" type="button" data-retry>${esc(t('retry'))}</button>`;
    if (bodyStatus?.isConnected) {
      if (retryButton) {
        retryButton.disabled = false;
      } else {
        bodyStatus.innerHTML = `<p>${esc(t('bodyLoadFailed'))}</p>${retryControl}`;
        bodyStatus.hidden = false;
      }
    } else {
      markSection(null);
      setEditionLinks();
      setMeta(t('siteName'), t('lede'));
      $('#app').innerHTML = `<div class="state-box"><p>${esc(t('loadFailed'))}</p>${retryControl}</div>`;
    }
  }
  updateProgress();
}

document.addEventListener('click', e => {
  const nav = e.target.closest('[data-nav]');
  if (nav && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    state.q = '';
    go(editionPath(nav.dataset.nav), true);
    return;
  }
  if (e.target.closest('[data-clear]')) {
    if (!state.q) { go(editionPath('/?section=all'), true); return; }
    state.q = '';
    $('#post-search').value = '';
    renderList();
    return;
  }
  const retry = e.target.closest('[data-retry]');
  if (retry) {
    go(currentPath(), false, { retryBody: Boolean(retry.closest('[data-article-body-status]')) });
    return;
  }
  const l = e.target.closest('[data-lang]');
  if (l && l.dataset.lang !== lang) {
    lang = l.dataset.lang;
    store.set('blog_lang', lang);
    history.replaceState(null, '', editionPath(currentPath() + location.hash));
    go(currentPath());
  }
});

window.addEventListener('popstate', () => {
  if (currentPath() !== renderedPath) go(currentPath());
});
window.addEventListener('resize', updateProgress);

function trackSourceClick(event) {
  if (event.type === 'click' ? event.button !== 0 : event.button !== 1) return;
  const link = event.target.closest?.('a[data-aa-source]');
  if (!link) return;
  analytics.sourceClick({ href: link.href, sourceId: link.dataset.sourceId, position: link.dataset.aaSource });
}
document.addEventListener('click', trackSourceClick);
document.addEventListener('auxclick', trackSourceClick);

// The header grows when the slogan wraps; keep --header-h (anchor offsets, sticky aside) in step with it.
const siteHeader = document.querySelector('.site-header');
if (siteHeader && 'ResizeObserver' in window) {
  new ResizeObserver(() => {
    document.documentElement.style.setProperty('--header-h', `${Math.ceil(siteHeader.getBoundingClientRect().height)}px`);
  }).observe(siteHeader);
}

go(currentPath(), false);
