import { createPublicAnalytics } from './analytics.js?v=ai3103-1';
import { applyMeta, listingMeta, syncArticleTimes, syncAboutLink } from './seo-meta.js?v=ai3103-1';

const analytics = createPublicAnalytics();
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));

const editionMeta = JSON.parse(document.getElementById('edition-meta')?.textContent || '{"zh":{},"en":{}}');

const store = {
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* storage unavailable */ } },
};

const LABELS = {
  zh: {
    siteName: '智能体广告洞察', subtitle: '来自 FeedMob 广告从业者的解读、判断与实践。', retry: '重新加载',
    home: '本期精选', cover: '封面文章', start: '从这篇开始读', more: '继续阅读', browse: '浏览全部',
    footerDesc: 'FeedMob 对智能体广告的持续观察。每日简报由 AI 根据原文自动整理，每篇文章都附原文出处。',
    loading: '加载中…',
    loadFailed: '内容暂时无法加载。',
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
    back: '全部文章',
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
    loading: 'Loading…',
    loadFailed: 'Content could not be loaded.',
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
    back: 'All posts',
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

/* ---------- Shared chrome ---------- */

function setMeta(title, description) {
  applyMeta(document, title, description || t('lede'));
}

function setEditionLinks(urls = {}) {
  document.head.querySelectorAll('link[rel="canonical"], link[rel="alternate"][hreflang]').forEach(link => link.remove());
  document.head.querySelector('meta[property="og:url"]')?.remove();
  const canonical = urls[lang] || urls.en || urls.zh;
  if (!canonical) return;
  const link = document.createElement('link');
  link.rel = 'canonical';
  link.href = canonical;
  document.head.append(link);
  const ogUrl = document.createElement('meta');
  ogUrl.setAttribute('property', 'og:url');
  ogUrl.content = canonical;
  document.head.append(ogUrl);
  const alternates = { ...urls, 'x-default': urls['x-default'] || urls.en || urls.zh };
  for (const [language, href] of Object.entries(alternates)) {
    const alternate = document.createElement('link');
    alternate.rel = 'alternate';
    alternate.hreflang = language;
    alternate.href = href;
    document.head.append(alternate);
  }
}

function setStructuredMetadata(page) {
  const type = page?.head.querySelector('meta[property="og:type"]')?.content;
  document.head.querySelector('meta[property="og:type"]').content = type || 'website';
  syncArticleTimes(document, page);
  document.head.querySelector('script[type="application/ld+json"]')?.remove();
  const structuredData = page?.head.querySelector('script[type="application/ld+json"]');
  if (structuredData) document.head.append(structuredData);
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
  $('link[type="application/rss+xml"]').title = t('siteName');
  $('#brand-sub').textContent = t('subtitle');
  $('.lang-switch').setAttribute('aria-label', lang === 'en' ? 'Language' : '语言');
  $('.sections').setAttribute('aria-label', lang === 'en' ? 'Sections' : '栏目');
  document.querySelectorAll('[data-section]').forEach(link => {
    link.textContent = t(link.dataset.section === 'all' ? 'archive' : link.dataset.section);
  });
  $('#footer-desc').textContent = t('footerDesc');
  syncAboutLink($('#about-link'), editionMeta, lang);
  document.querySelectorAll('[data-lang]').forEach(b => {
    const active = b.dataset.lang === lang;
    if (b.tagName === 'A') {
      if (active) b.setAttribute('aria-current', 'page');
      else b.removeAttribute('aria-current');
    } else {
      b.setAttribute('aria-pressed', String(active));
    }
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
  const meta = listingMeta(editionMeta, lang, null);
  setMeta(meta.title, meta.description);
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
  const meta = listingMeta(editionMeta, lang, section, t('siteName'), label);
  setMeta(meta.title, meta.description);
  $('#app').innerHTML = `<section class="archive" id="archive"><div class="archive-head">
    <div><p class="kicker">FeedMob Research</p><h1>${esc(label)}</h1></div>
    <input id="post-search" class="search" type="search" placeholder="${esc(t('search'))}" aria-label="${esc(t('search'))}" value="${esc(state.q)}">
    </div><div id="post-list" class="rows"></div></section>`;
  renderList();
  $('#post-search').oninput = event => { state.q = event.target.value; renderList(); };
}

/* ---------- Post ---------- */

function neighborNav(slug) {
  if (!posts) return '';
  const sorted = editionPosts().sort(byDate);
  const i = sorted.findIndex(p => p.slug === slug);
  if (i < 0) return '';
  const newer = sorted[i - 1];
  const older = sorted[i + 1];
  const link = (p, label, cls) => p ? `<a class="${cls}" href="${esc(editionPath(postPath(p)))}" data-nav="${esc(postPath(p))}">
      <small>${esc(label)}</small><span>${esc(titleOf(p))}</span></a>` : '<span></span>';
  if (!newer && !older) return '';
  return `<nav class="post-nav">${link(newer, '← ' + t('newer'), 'newer')}${link(older, t('older') + ' →', 'older')}</nav>`;
}

async function loadArticle(path, signal) {
  const response = await fetch(path, { signal });
  if (!response.ok && response.status !== 404) throw new Error(String(response.status));
  const page = new DOMParser().parseFromString(await response.text(), 'text/html');
  if (!page.querySelector('#app[data-article-page]')) throw new Error('Invalid article response');
  return page;
}

function showArticle(page) {
  const editions = [...page.querySelectorAll('head link[hreflang]')].map(link => [link.hreflang, link.href]);
  setEditionLinks(Object.fromEntries(editions));
  setMeta(page.title, page.querySelector('meta[name="description"]')?.content);
  setStructuredMetadata(page);
  $('#app').replaceChildren(...page.querySelector('#app').childNodes);
}

function setUpArticle(article, signal) {
  markSection(article?.dataset.articleSection);
  if (!article) return;
  trackToc();
  const referenceIds = new Map([...article.querySelectorAll('.refs [data-source-id]')]
    .map(link => [link.href, link.dataset.sourceId]));
  article.querySelectorAll('.prose a[href]').forEach((link, i) => {
    if (!link.host || !['https:', 'http:'].includes(link.protocol) || link.origin === location.origin) return;
    link.dataset.aaSource = 'body';
    link.dataset.sourceId = referenceIds.get(link.href) || `body-${i + 1}`;
  });

  const overview = posts ? Promise.resolve() : loadOverview(signal).catch(() => {});
  overview.then(() => {
    if (signal.aborted || !article.isConnected) return;
    article.insertAdjacentHTML('beforeend', neighborNav(article.dataset.articleSlug));
    updateProgress();
  });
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
  const base = new URL(currentPath(), location.origin);
  for (const link of document.querySelectorAll('a[data-lang]')) {
    const next = new URL(base.href);
    next.searchParams.set('lang', link.dataset.lang);
    link.href = next.pathname + next.search;
  }
}

async function loadOverview(signal) {
  const response = await fetch('/api/public/overview', { signal });
  if (!response.ok) throw new Error(String(response.status));
  const overview = await response.json();
  if (!signal.aborted) posts = overview.posts.sort(byDate);
}

async function go(path, push = false) {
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
  const isArticle = /^\/post\/[^/]+$/.test(url.pathname);
  const section = url.searchParams.get('section');
  const isArchive = ['daily', 'research', 'all'].includes(section);
  const firstArticle = isArticle && !renderedPath && $('#app').hasAttribute('data-article-page');
  const routeChanged = renderedPath && renderedPath !== currentPath();
  if (url.searchParams.get('lang') !== lang) {
    history.replaceState(null, '', editionPath(path + location.hash));
  }
  renderedPath = currentPath();
  if (push) window.scrollTo({ top: 0, behavior: 'instant' });
  try {
    if (routeChanged) {
      setEditionLinks();
      setStructuredMetadata();
      $('#app').innerHTML = `<div class="state-box">${esc(t('loading'))}</div>`;
    }

    let articleId = '';
    if (isArticle) {
      if (!firstArticle) {
        const page = await loadArticle(renderedPath, signal);
        if (signal.aborted) return;
        showArticle(page);
      }
      const article = $('#app [data-article-id]');
      articleId = article?.dataset.articleId || '';
      setUpArticle(article, signal);
    } else {
      await loadOverview(signal);
      if (signal.aborted) return;
      setEditionLinks(listingEditions(isArchive ? section : undefined));
      if (isArchive) renderArchive(section);
      else renderHome();
    }

    updateLinks();
    if (!isArticle || articleId) {
      analytics.pageView({ href: location.href, title: document.title, language: lang, articleId,
        pageType: isArticle ? 'article' : (isArchive ? 'archive' : 'home') });
    }
    if (push) $('#app').focus({ preventScroll: true });
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  } catch (error) {
    if (signal.aborted) return;
    markSection(null);
    setEditionLinks();
    setStructuredMetadata();
    setMeta(t('siteName'), t('lede'));
    $('#app').innerHTML = `<div class="state-box"><p>${esc(t('loadFailed'))}</p>
      <button class="link-btn" type="button" data-retry>${esc(t('retry'))}</button></div>`;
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
    retry.disabled = true;
    go(currentPath());
    return;
  }
  const l = e.target.closest('[data-lang]');
  if (l && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    if (l.dataset.lang !== lang) {
      lang = l.dataset.lang;
      store.set('blog_lang', lang);
      history.replaceState(null, '', editionPath(currentPath() + location.hash));
      go(currentPath());
    }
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
