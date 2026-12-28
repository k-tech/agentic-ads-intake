import { rivalSites } from './rivals.js?v=agentic-insights-3';
// "效果": which articles AI assistants cite and where the others are stuck. "竞争对手": who covers the same ground. Data comes from /api/v1/performance.
const TEXT = {
  zh: {
    nav: '效果', head: '文章效果', lead: (n, k) => `${n} 篇文章里，<strong>${k} 篇</strong>被 AI 引用过。`, leadNext: n => `另有 <strong>${n} 篇</strong>搜索排得上、还没被引用，可以先改这一批。`,
    fresh: (d, a, n) => `数据更新到 ${d}　${a} 以来共 ${n} 次浏览`,
    stages: {
      cited: ['已被 AI 引用', '目前效果最好的一批。', '下一步：保持更新，改其他文章时作为参考。'],
      ranked: ['排得上，未被引用', '搜索能进前 10，但 AI 回答时没有用到。', '下一步：对照 AI 引用的网站，修改内容。'],
      behind: ['搜得到，排名靠后', '前 10 名里没有我们。', '下一步：对照排第 1 的网页，修改标题和角度。'],
      missing: ['还搜不到', '排名以搜索引擎 Tavily 为准，它还搜不到这些文章。', '下一步：先解决收录，暂时不用改内容。'],
      waiting: ['刚发布，待检测', '还没有检测过。', '下一步：等待检测结果。'],
      all: ['全部文章', '点击列名，可以按不同指标排序。', ''],
    },
    cols: { article: '文章', question: '读者会问的问题', cited: '引用它的 AI', rank: '搜索排名', instead: 'AI 引用了谁', first: '排第 1 的网页', on: '能搜到', off: '搜不到', views: '浏览量', index: '能搜到的平台' },
    count: n => `${n} 篇`, topic: '专题', daily: '日报', rank: n => `第 ${n}`, out: n => `${n} 名以外`, notCited: '未引用', times: (k, n) => `${k} / ${n} 次`, comma: '、', colon: '：', empty: '暂无数据',
    rivals: {
      nav: '竞争对手', tabs: { sites: '盯住的网站', articles: '每篇文章的竞争对手' }, updated: d => `更新到 ${d}`, lead: (n, k, f) => `把 ${n} 篇文章各总结成一句话去搜索，看谁在写同样的内容。搜索结果的前 10 名里，<strong>${k} 篇</strong>能找到我们，其中 <strong>${f} 篇</strong>排第 1。`,
      leadTop: (d, n) => `最常遇到的同类网站是 <strong>${d}</strong>，和我们的 ${n} 篇文章内容重合。`, fresh: d => `数据更新到 ${d}　搜索引擎 Tavily`,
      sites: '最常遇到的网站', sitesNote: (n, own) => `数的都是我们的文章，一共遇到过 ${n} 个网站，这里列最常见的。相似度表示网页和我们那句总结有多接近，最高 1${own ? `，我们自己平均 ${own}` : ''}。被 AI 引用：拿读者会问的问题去问 AI，回答里引用了它。`,
      cols: { site: '网站', seen: '内容重合', ahead: '排在我们前面', score: '相似度', cited: '被 AI 引用' }, others: n => `官方网站和社区平台（${n} 个）`, pages: '查看网页', close: '收起',
      theirPage: '对方的网页', theirRank: '对方排名', ourArticle: '我们的文章', ourRank: '我们的排名',
      articles: '每篇文章的竞争对手', groups: { out: '前 10 名没有我们', behind: '有我们，不是第 1', first: '我们排第 1', fresh: '有新出现的网页', all: '全部文章' },
      freshNote: '新出现：上次搜索同一句话时还没有的网页。', others3: '排在最前的其他网页', open: '查看前 10 名', isNew: '新出现',
    },
    platforms: '各平台情况', found: '能搜到的文章', citedRow: '引用过的文章',
    about: '数据说明', aboutItems: {
      cited: '引用：用读者会问的问题去问各家 AI，看回答的来源里有没有这篇文章。ChatGPT 的结果通过 OpenAI 的 Codex 提问得到。同一个 AI 近 4 周问满 5 次后，会显示“引用次数 / 提问次数”。',
      rank: '搜索排名：在搜索引擎 Tavily 上搜索读者会问的问题，取前 20 条结果。问题留空的几篇，题目正用于定期复查，暂不公开。', views: '浏览量：网站日志中判断为真人的打开次数，从 12-23 开始统计。', gap: d => `这几天日志不全，没有计入：${d}。`,
      index: '能不能搜到：Google、Bing 以站长后台为准，中英文有一个收录就算；ChatGPT、Claude 只在本站范围内搜标题；Muse、Tavily、Brave 直接搜标题，Tavily 在上面的排名搜索里出现过也算。', until: d => `更新到 ${d}。`,
    },
    back: '← 返回', open: '打开文章 ↗', say: {
      cited: l => `${l} 引用过这篇文章。`, ranked: (r, n) => `搜索排${r}${n ? `，问过的 ${n} 个 AI 都没有引用` : ''}。`, instead: l => `AI 引用的是 ${l} 等网站。`, behind: (r, d) => `搜索排在 ${r}${d ? `，排第 1 的是 ${d}` : ''}。`, missing: 'Tavily 还搜不到这篇文章。', waiting: '还没有检测结果。',
    },
    steps: { on: (a, b) => `${a} / ${b} 个平台`, cited: n => `${n} 个 AI`, views: n => `${n} 次` }, stepNames: ['能搜到', '搜索排名', '被引用', '浏览量'],
    results: '搜索结果', answers: 'AI 的回答', ours: '我们', more: n => `其余 ${n} 条`, citedUs: '引用了我们', citedBefore: '以前引用过，最近一次没有', citedOther: '回答其他问题时引用过', citesInstead: '引用的网站', noSources: '没有给出来源', recorded: d => `${d} 引用过`,
    summary: '谁在写同样的内容', summaryNote: '把全文概括成一句话去搜，看还有谁在写同样的内容。相似度表示网页和这句话有多接近，最高 1。', similarity: n => `相似度 ${n}`,
    raw: '原始记录', rawAnswers: '每次提问和来源', otherQ: '回答其他问题时引用了本文', history: '排名变化', exposure: 'Google AI 展示', exposureSum: (i, c, a, b) => `${a} 至 ${b}：展示 ${i} 次，点击 ${c} 次。包含我们自己测试产生的次数。`, selfDay: '当天测试过', en: '英文', zhv: '中文', withSite: '需加站名',
  },
  en: {
    nav: 'Performance', head: 'Article Performance', lead: (n, k) => `<strong>${k}</strong> of ${n} articles have been cited by AI.`, leadNext: n => ` Another <strong>${n}</strong> rank well in search but are not cited yet: start with these.`,
    fresh: (d, a, n) => `Updated ${d}　${n} views since ${a}`,
    stages: {
      cited: ['Cited by AI', 'The best performers so far.', 'Next: keep it current, and use it as a reference when revising other articles.'],
      ranked: ['Ranks well, not cited', 'In the top 10 of search, but AI answers do not use them.', 'Next: compare with the sites AI cites and revise the content.'],
      behind: ['Found, ranks low', 'Not in the top 10.', 'Next: compare with the first result and revise the title and angle.'],
      missing: ['Not found yet', 'Ranks come from the Tavily search engine, which cannot find these articles yet.', 'Next: get them indexed first; revising the content can wait.'],
      waiting: ['New, not checked', 'Not checked yet.', 'Next: wait for the results.'],
      all: ['All articles', 'Select a column name to sort by it.', ''],
    },
    cols: { article: 'Article', question: 'Question readers ask', cited: 'Cited by', rank: 'Search rank', instead: 'AI cites instead', first: 'First result', on: 'Found on', off: 'Not found on', views: 'Views', index: 'Platforms that find it' },
    count: n => `${n}`, topic: 'Research', daily: 'Daily', rank: n => `#${n}`, out: n => `Not in top ${n}`, notCited: 'Not cited', times: (k, n) => `${k} / ${n}`, comma: ', ', colon: ': ', empty: 'No data yet',
    rivals: {
      nav: 'Competitors', tabs: { sites: 'Sites we watch', articles: 'Competitors by article' }, updated: d => `Updated ${d}`, lead: (n, k, f) => `Each of ${n} articles is summed up in one sentence and searched, to see who covers the same ground. We are in the top 10 for <strong>${k}</strong> of them and first for <strong>${f}</strong>.`,
      leadTop: (d, n) => ` The similar site we meet most is <strong>${d}</strong>, overlapping with ${n} of our articles.`, fresh: d => `Updated ${d}　Tavily search engine`,
      sites: 'Sites we meet most', sitesNote: (n, own) => `Counted in our articles. ${n} sites turned up in all; the most frequent are listed. Similarity is how close a page is to our sentence, 1 at most${own ? `; ours average ${own}` : ''}. Cited by AI: an AI answer to the reader question cites the site.`,
      cols: { site: 'Site', seen: 'Same topic', ahead: 'Ahead of us', score: 'Similarity', cited: 'Cited by AI' }, others: n => `Official sites and community platforms (${n})`, pages: 'See pages', close: 'Close',
      theirPage: 'Their page', theirRank: 'Their rank', ourArticle: 'Our article', ourRank: 'Our rank',
      articles: 'Competitors by article', groups: { out: 'We are not in the top 10', behind: 'In the top 10, not first', first: 'We are first', fresh: 'With new pages', all: 'All articles' },
      freshNote: 'New: a page that the previous search for the same sentence did not return.', others3: 'Top pages from other sites', open: 'See top 10', isNew: 'New',
    },
    platforms: 'By platform', found: 'Articles found', citedRow: 'Articles cited',
    about: 'About the data', aboutItems: {
      cited: 'Citations: we ask each assistant a question readers would ask and check whether its sources include the article. ChatGPT results come from asking OpenAI Codex. Once an assistant has been asked 5 times in 4 weeks, "times cited / times asked" is shown.',
      rank: 'Search rank: the reader question on the Tavily search engine, top 20 results. Where the question is blank, it is in use for our regular checks and is not shown.', views: 'Views: opens in the site log that look human, counted from December 23.', gap: d => ` Days with an incomplete log are left out: ${d}.`,
      index: 'Found: Google and Bing come from their webmaster consoles, one indexed language counts. ChatGPT and Claude search the title within our site. Muse, Tavily and Brave search the title; for Tavily, turning up in the rank searches above also counts.', until: d => ` Updated ${d}.`,
    },
    back: '← Back', open: 'Open article ↗', say: {
      cited: l => `Cited by ${l}.`, ranked: (r, n) => `Ranks ${r} in search${n ? `; none of the ${n} assistants asked cites it` : ''}.`, instead: l => ` AI cites sites such as ${l}.`, behind: (r, d) => `${r} in search${d ? `; first is ${d}` : ''}.`, missing: 'Tavily cannot find this article yet.', waiting: 'Not checked yet.',
    },
    steps: { on: (a, b) => `${a} / ${b} platforms`, cited: n => `${n} assistants`, views: n => `${n}` }, stepNames: ['Found on', 'Search rank', 'Cited by', 'Views'],
    results: 'Search results', answers: 'AI answers', ours: 'Ours', more: n => `${n} more`, citedUs: 'Cites us', citedBefore: 'Cited us before, not last time', citedOther: 'Cited us for another question', citesInstead: 'Sites cited', noSources: 'No sources given', recorded: d => `Cited us on ${d}`,
    summary: 'Who covers the same ground', summaryNote: 'A search for the article summed up in one sentence, to see who else covers the same ground. Similarity is how close a page is to that sentence, 1 at most.', similarity: n => `similarity ${n}`,
    raw: 'Raw records', rawAnswers: 'Every question and its sources', otherQ: 'Cited when answering other questions', history: 'Rank history', exposure: 'Google AI impressions', exposureSum: (i, c, a, b) => `${a} to ${b}: ${i} impressions, ${c} clicks, including our own tests.`, selfDay: 'we tested that day', en: 'EN', zhv: 'ZH', withSite: 'with site name',
  },
};
const PLATFORM = { google: 'Google', bing: 'Bing', chatgpt: 'ChatGPT', claude: 'Claude', muse: 'Muse', tavily: 'Tavily', brave: 'Brave', gemini: 'Gemini', google_ai_mode: { zh: 'Google AI 模式', en: 'Google AI Mode' }, copilot: 'Copilot' };
const FINDS = ['google', 'bing', 'chatgpt', 'claude', 'muse', 'tavily', 'brave'];
const ASSISTANTS = ['google_ai_mode', 'gemini', 'chatgpt', 'claude', 'muse', 'copilot'];
const ALL_PLATFORMS = ['google', 'google_ai_mode', 'gemini', 'chatgpt', 'claude', 'muse', 'bing', 'copilot', 'tavily', 'brave'];
const assistant = e => (e === 'codex' ? 'chatgpt' : e);     // Codex asks on ChatGPT's behalf
const MIN_SAMPLE = 5;                                       // below this, a count would read like a rate
const TOP = 10, SHOWN = 5, RIVALS = 10;

// Where an article is stuck. Each stage has one next step, so an article belongs to the first that fits.
function stageOf({ cited, asked, question, summary, tavily }) {
  if (cited) return 'cited';
  if (!question && !asked) return 'waiting';
  if (question?.rank && question.rank <= TOP) return 'ranked';
  return tavily || question?.rank || summary?.rank ? 'behind' : 'missing';
}

// The title check can be older than a search that already returned the article, so either counts as found.
const tavilyFinds = (index, search) => { if (index.tavily && Object.values(search).some(s => s?.rank)) index.tavily.found = true; };

let stage = 'cited', sort = null, returnTo = null, from = 'performance';
let group = 'out', siteSort = 'seen', tab = '';
const opened = new Set();
export const performanceTitle = lang => TEXT[lang].nav;
export const competitorsTitle = lang => TEXT[lang].rivals.nav;

export async function performanceView({ lang, api, esc, root, heading, slug, page = 'performance' }) {
  const T = TEXT[lang];
  const name = e => (typeof PLATFORM[e] === 'object' ? PLATFORM[e][lang] : PLATFORM[e]) || e;
  const day = v => v ? new Date(v).toLocaleDateString('sv-SE', { timeZone: 'Asia/Shanghai' }) : '';
  const md = v => day(v).slice(5);
  const title = r => (lang === 'en' ? r.title_en || r.title : r.title || r.title_en);
  const small = s => s ? `<small class="muted">${esc(s)}</small>` : '';
  const chip = (s, on = true, tip = '') => `<span class="mark ${on ? 'yes' : ''}"${tip ? ` title="${esc(tip)}"` : ''}>${esc(s)}</span>`;
  const quiet = s => `<span class="muted">${esc(s)}</span>`;
  const link = (u, label) => /^https?:\/\//i.test(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : esc(label);
  const host = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return u; } };
  const uniq = list => [...new Set(list)];
  const newest = list => list.filter(Boolean).sort().pop();
  const place = s => s.rank ? T.rank(s.rank) : T.out(s.total);

  const T2 = T.rivals, similarity = n => (n == null ? '' : n.toFixed(2));
  const wire = (draw, sel, fn) => root.querySelectorAll(sel).forEach(b => b.onclick = () => { fn(b); draw(); });
  // After every redraw: remember which sections are open, and where the reader was when leaving for an article.
  const settle = () => {
    root.querySelectorAll('[data-keep]').forEach(x => x.ontoggle = () => { x.open ? opened.add(x.dataset.keep) : opened.delete(x.dataset.keep); });
    root.querySelectorAll('a[href^="#performance/"]').forEach(a => a.addEventListener('click', () => { returnTo = window.scrollY; }));
  };
  const cardRow = (labels, count, active, attr) => `<div class="perf-stages">${Object.keys(labels).filter(k => count(k) || k === 'all').map(k => `<button type="button" class="perf-stage ${active === k ? 'active' : ''}" data-${attr}="${k}" aria-pressed="${active === k}"><span>${esc(labels[k])}</span><strong>${esc(T.count(count(k)))}</strong></button>`).join('')}</div>`;
  const goBack = () => { if (returnTo !== null) { window.scrollTo(0, returnTo); returnTo = null; } };

  if (slug) return detailView();
  if (from !== page) { from = page; returnTo = null; }
  const D = await api('/performance');
  if (page === 'competitors') return rivalsView();
  const byAi = r => uniq(r.cited_by.map(assistant)), asked = r => uniq(Object.keys(r.answers).map(assistant));
  const finds = (r, yes) => FINDS.filter(e => r.index[e] && r.index[e].found === yes);
  for (const r of D.rows) { tavilyFinds(r.index, r.search); r.stage = stageOf({ cited: r.cited_by.length, asked: asked(r).length, question: r.search.question, summary: r.search.summary, tavily: r.index.tavily?.found }); }

  // A cell without data stays empty; "not cited" and "not in the top 20" are results and are written out.
  const COLS = {
    article: { show: r => `<a href="#performance/${esc(r.slug)}">${esc(title(r))}</a><br>${small(`${T[r.kind]} · ${md(r.published_at)}`)}`, num: r => Date.parse(r.published_at) || null },
    question: { show: r => `<span class="perf-q">${esc(r.question)}</span>` },
    cited: {
      show: r => {
        const count = e => Object.entries(r.answers).filter(([k]) => assistant(k) === e).reduce((s, [, a]) => [s[0] + a.cited_window, s[1] + a.asked_window], [0, 0]);
        if (r.cited_by.length) return ASSISTANTS.filter(e => byAi(r).includes(e)).map(e => { const [k, n] = count(e); return chip(name(e) + (n >= MIN_SAMPLE ? ` ${T.times(k, n)}` : '')); }).join(' ');
        return asked(r).length ? quiet(T.notCited) : '';
      },
      num: r => r.cited_by.length || asked(r).length ? byAi(r).length : null,
    },
    rank: { show: r => { const s = r.search.question; return !s ? '' : s.rank ? `<strong class="nowrap">${esc(place(s))}</strong>` : quiet(place(s)); }, num: r => { const s = r.search.question; return !s ? null : -(s.rank || 999); } },
    instead: { show: r => r.cited_instead.map(d => `<span class="perf-site">${esc(d)}</span>`).join('') },
    first: { show: r => { const t = r.search.question?.top; return t ? `<span class="clamp">${link(t.url, t.title || t.url)}</span>${small(host(t.url))}` : ''; } },
    on: { show: r => esc(finds(r, true).map(name).join(T.comma)) }, off: { show: r => esc(finds(r, false).map(name).join(T.comma)) },
    views: { show: r => !r.views ? '' : r.views.views ? `<strong>${r.views.views}</strong>` : quiet('0'), num: r => r.views ? r.views.views : null },
    index: { show: r => { const y = finds(r, true), n = finds(r, false); return y.length + n.length ? `${y.length} / ${y.length + n.length}` : ''; }, num: r => finds(r, true).length + finds(r, false).length ? finds(r, true).length : null },
  };
  const LISTS = {
    cited: ['article', 'question', 'cited', 'rank', 'views'], ranked: ['article', 'question', 'rank', 'instead', 'views'], behind: ['article', 'question', 'rank', 'first', 'views'],
    missing: ['article', 'question', 'on', 'off', 'views'], waiting: ['article', 'on', 'off', 'views'], all: ['article', 'cited', 'rank', 'views', 'index'],
  };
  const compare = (key, desc) => (a, b) => { const x = COLS[key].num(a), y = COLS[key].num(b); return x === null || y === null ? (x === null) - (y === null) : desc ? y - x : x - y; };
  const ordered = (rows, first) => [...rows].sort((a, b) => (first ? first(a, b) : 0) || compare('cited', true)(a, b) || compare('rank', true)(a, b) || compare('article', true)(a, b));

  const list = () => {
    const all = stage === 'all', rows = ordered(all ? D.rows : D.rows.filter(r => r.stage === stage), sort && compare(sort.key, sort.desc));
    const th = k => {
      if (!COLS[k].num) return `<th>${esc(T.cols[k])}</th>`;
      const on = sort?.key === k, down = on && (k === 'rank' ? !sort.desc : sort.desc);      // best rank first is the small number first
      return `<th aria-sort="${on ? (down ? 'descending' : 'ascending') : 'none'}"><button type="button" class="th-sort" data-sort="${k}">${esc(T.cols[k])}<span aria-hidden="true">${on ? (down ? ' ↓' : ' ↑') : ''}</span></button></th>`;
    };
    return `<p class="perf-next">${esc(T.stages[stage].slice(1).join(lang === 'en' ? ' ' : ''))}</p>` + (rows.length ? `<div class="panel table-wrap perf-table"><table><thead><tr>${LISTS[stage].map(th).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${LISTS[stage].map(k => `<td class="c-${k}">${COLS[k].show(r)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : `<div class="empty">${esc(T.empty)}</div>`);
  };

  const platforms = () => {
    const found = e => { const l = D.rows.filter(r => r.index[e]); return l.length ? `${l.filter(r => r.index[e].found).length} / ${l.length}` : ''; };
    const cited = e => ASSISTANTS.includes(e) ? String(D.rows.filter(r => byAi(r).includes(e)).length) : '';
    return `<section class="perf-part"><h2>${esc(T.platforms)}</h2><div class="panel table-wrap perf-platforms"><table><thead><tr><th></th>${ALL_PLATFORMS.map(e => `<th>${esc(name(e))}</th>`).join('')}</tr></thead><tbody>${[[T.found, found], [T.citedRow, cited]].map(([label, f]) => `<tr><th scope="row">${esc(label)}</th>${ALL_PLATFORMS.map(e => `<td>${f(e)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></section>`;
  };
  const upd = (...prefix) => newest(Object.entries(D.updated).filter(([k]) => prefix.some(p => k.startsWith(p))).map(([, v]) => v));
  const about = () => {
    const A = T.aboutItems, line = (text, at, show = md) => `<li>${esc(text)}${at ? esc(A.until(show(at))) : ''}</li>`, clock = v => `${md(v)} ${new Date(v).toLocaleTimeString('sv-SE', { timeZone: 'Asia/Shanghai', hour: '2-digit', minute: '2-digit' })}`;
    const gap = D.uncounted_days.length ? A.gap(D.uncounted_days.map(d => d.slice(5)).join(T.comma)) : '';
    return `<details class="usage-details perf-about" data-keep="about" ${opened.has('about') ? 'open' : ''}><summary>${esc(T.about)}</summary><ul>${line(A.cited, upd('answer:', 'citation:'))}${line(A.rank, upd('search:'))}${line(A.index, upd('index:'))}${line(A.views + gap, upd('views'), clock)}</ul></details>`;
  };

  const draw = () => {
    const n = k => D.rows.filter(r => r.stage === k).length, viewed = D.rows.filter(r => r.views);
    const labels = Object.fromEntries(Object.entries(T.stages).map(([k, v]) => [k, v[0]])), cards = cardRow(labels, k => (k === 'all' ? D.rows.length : n(k)), stage, 'stage');
    const fresh = viewed.length ? T.fresh(md(newest(Object.values(D.updated))), viewed.map(r => r.views.start).sort()[0].slice(5), viewed.reduce((s, r) => s + r.views.views, 0)) : '';
    root.innerHTML = heading(esc(T.head), esc(fresh)) + `<p class="perf-lead">${T.lead(D.rows.length, n('cited'))}${n('ranked') ? T.leadNext(n('ranked')) : ''}</p>${cards}${list()}${platforms()}${about()}`;
    wire(draw, '[data-stage]', b => { stage = b.dataset.stage; sort = null; });
    wire(draw, '[data-sort]', b => { const k = b.dataset.sort; sort = { key: k, desc: sort?.key === k ? !sort.desc : true }; });
    settle();
  };
  if (!D.rows.some(r => r.stage === stage) && stage !== 'all') stage = 'all';
  draw();
  goBack();

  // ---------- competitors: which sites keep turning up, then article by article ----------
  async function rivalsView() {
    const R = await api('/rivals');
    // A rival page returned for our one-sentence summary covers the same topic as that article.
    const sameTopic = {}; for (const r of D.rows) for (const x of r.similar?.results || []) sameTopic[x.url.replace(/\/$/, '')] ||= { slug: r.slug, title: title(r) };
    const rows = D.rows.filter(r => r.similar), C = D.competitors, bySlug = Object.fromEntries(rows.map(r => [r.slug, r]));
    const ours = r => (r.similar.rank && r.similar.rank <= TOP ? r.similar.rank : null), fresh = r => r.similar.results.some(x => x.new && !x.own);
    const inGroup = { out: r => !ours(r), behind: r => ours(r) > 1, first: r => ours(r) === 1, fresh, all: () => true };
    const tag = x => (x.own ? ' ' + chip(T.ours) : '') + (x.new ? ' ' + chip(T2.isNew) : '');
    const under = x => small([x.domain, x.score == null ? '' : T.similarity(similarity(x.score))].filter(Boolean).join(' · '));
    const toggle = (key, label) => `<button type="button" class="tab-btn nowrap" data-open="${esc(key)}" aria-expanded="${opened.has(key)}">${esc(opened.has(key) ? T2.close : label)}</button>`;

    const siteTable = list => {
      const head = ['seen', 'ahead', 'score', 'cited'].map(k => `<th aria-sort="${siteSort === k ? 'descending' : 'none'}"><button type="button" class="th-sort" data-site-sort="${k}">${esc(T2.cols[k])}<span aria-hidden="true">${siteSort === k ? ' ↓' : ''}</span></button></th>`).join('');
      const count = n => (n ? esc(T.count(n)) : quiet(T.count(0)));
      return `<div class="panel table-wrap perf-table perf-rivals"><table><thead><tr><th>${esc(T2.cols.site)}</th>${head}<th></th></tr></thead><tbody>${[...list].sort((a, b) => b[siteSort] - a[siteSort]).map(d => {
        const pages = !opened.has('site:' + d.domain) ? [] : rows.flatMap(r => r.similar.results.flatMap((x, i) => (x.domain === d.domain ? [{ ...x, rank: i + 1, slug: r.slug }] : []))).sort((a, b) => a.rank - b.rank);
        return `<tr><td>${link('https://' + d.domain, d.domain)}</td><td><strong>${count(d.seen)}</strong></td><td>${count(d.ahead)}</td><td>${esc(similarity(d.score))}</td><td>${count(d.cited)}</td><td>${d.seen ? toggle('site:' + d.domain, T2.pages) : ''}</td></tr>` +
          (pages.length ? `<tr><td colspan="6"><table class="perf-pages"><thead><tr>${[T2.theirPage, T2.theirRank, T2.cols.score, T2.ourArticle, T2.ourRank].map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${pages.map(x => `<tr><td>${link(x.url, x.title || x.url)}${tag(x)}</td><td class="nowrap">${esc(T.rank(x.rank))}</td><td>${esc(similarity(x.score))}</td><td><a href="#performance/${esc(x.slug)}">${esc(title(bySlug[x.slug]))}</a></td><td class="nowrap">${esc(place(bySlug[x.slug].similar))}</td></tr>`).join('')}</tbody></table></td></tr>` : '');
      }).join('')}</tbody></table></div>`;
    };
    const articleTable = () => {
      const list = rows.filter(inGroup[group]);
      return `<div class="panel table-wrap perf-table"><table><thead><tr><th>${esc(T2.ourArticle)}</th><th>${esc(T2.ourRank)}</th><th>${esc(T2.others3)}</th><th></th></tr></thead><tbody>${list.map(r => {
        const top = r.similar.results.filter(x => x.domain !== D.site).slice(0, 3);
        return `<tr><td class="c-article"><a href="#performance/${esc(r.slug)}">${esc(title(r))}</a><br>${small(r.similar.query)}</td><td class="c-rank">${r.similar.rank ? `<strong>${esc(place(r.similar))}</strong>` : quiet(place(r.similar))}</td><td class="perf-top">${top.map(x => `<div>${link(x.url, x.title || x.url)}${tag(x)}<br>${under(x)}</div>`).join('')}</td><td>${toggle('ten:' + r.slug, T2.open)}</td></tr>` +
          (opened.has('ten:' + r.slug) ? `<tr><td colspan="4"><ol class="perf-results">${r.similar.results.map(x => `<li class="${x.own ? 'ours' : ''}">${link(x.url, x.title || x.url)}${tag(x)}<br>${under(x)}</li>`).join('')}</ol></td></tr>` : '');
      }).join('')}</tbody></table></div>`;
    };
    const tabs = () => `<div class="tab-bar" role="tablist">${Object.entries(T2.tabs).map(([k, label]) => `<button type="button" role="tab" class="tab-btn ${tab === k ? 'active' : ''}" data-tab="${k}" aria-selected="${tab === k}">${esc(label)}</button>`).join('')}</div>`;
    const drawSites = () => {
      const view = rivalSites({ data: R, overlap: Object.fromEntries(C.sites.map(d => [d.domain, d])), sameTopic, lang, esc, link, draw: drawRivals });
      const checked = newest(R.sites.map(s => s.checked_at));
      root.innerHTML = heading(esc(T2.nav), checked ? esc(T2.updated(new Date(checked).toLocaleString('sv-SE', { timeZone: 'Asia/Shanghai' }).slice(5, 16))) : '') + tabs() + view.html;
      view.wire(root);
      wire(drawRivals, '[data-tab]', b => { tab = b.dataset.tab; });
    };
    const drawRivals = () => {
      if (tab === 'sites') return drawSites();
      if (!rows.length) { root.innerHTML = heading(esc(T2.nav), '') + tabs() + `<div class="empty">${esc(T.empty)}</div>`; wire(drawRivals, '[data-tab]', b => { tab = b.dataset.tab; }); return; }
      const peers = C.sites.filter(d => d.peer && d.seen).slice(0, RIVALS), others = C.sites.filter(d => !d.peer), n = k => rows.filter(inGroup[k]).length;
      const own = rows.filter(ours).map(r => r.search.summary.score).filter(x => x != null), mean = own.length ? similarity(own.reduce((a, b) => a + b, 0) / own.length) : '';
      root.innerHTML = heading(esc(T2.nav), esc(T2.fresh(md(newest(rows.map(r => r.similar.measured_at)))))) + tabs() +
        `<p class="perf-lead">${T2.lead(rows.length, rows.length - n('out'), n('first'))}${peers.length ? T2.leadTop(esc(peers[0].domain), peers[0].seen) : ''}</p>` +
        `<section><h2>${esc(T2.sites)}</h2><p class="muted">${esc(T2.sitesNote(C.total, mean))}</p>${siteTable(peers)}` +
        (others.length ? `<details class="usage-details" data-keep="others" ${opened.has('others') ? 'open' : ''}><summary>${esc(T2.others(others.length))}</summary>${siteTable(others)}</details>` : '') + '</section>' +
        `<section class="perf-part"><h2>${esc(T2.articles)}</h2>${cardRow(T2.groups, n, group, 'group')}<p class="perf-next muted">${esc(T2.freshNote)}</p>${articleTable()}</section>`;
      wire(drawRivals, '[data-tab]', b => { tab = b.dataset.tab; });
      wire(drawRivals, '[data-group]', b => { group = b.dataset.group; });
      wire(drawRivals, '[data-site-sort]', b => { siteSort = b.dataset.siteSort; });
      wire(drawRivals, '[data-open]', b => { const k = b.dataset.open; opened.has(k) ? opened.delete(k) : opened.add(k); });
      settle();
    };
    if (!rows.some(inGroup[group])) group = 'all';
    tab ||= R.sites.length ? 'sites' : 'articles';
    drawRivals();
    goBack();
  }

  // ---------- one article: the verdict, then the evidence, then the raw records ----------
  async function detailView() {
    const d = await api('/performance/' + encodeURIComponent(slug));
    const ours = u => { try { const x = new URL(u); return host(u) === d.site ? (x.pathname.replace(/\.md$/, '').endsWith('/post/' + slug) ? 2 : 1) : 0; } catch { return 0; } };
    const known = q => (q && q !== '[withheld]' ? q : '');
    const section = (h, body, note = '') => body ? `<section class="form-section">${h ? `<h2>${esc(h)}</h2>` : ''}${note ? `<p class="muted">${esc(note)}</p>` : ''}${body}</section>` : '';
    const own = {}, index = {};
    for (const a of d.answers.filter(a => !a.other_question)) (own[assistant(a.engine)] ||= []).push(a);      // newest first
    for (const x of d.index) index[x.engine] ||= x;
    const cites = a => a.cited.includes(slug), elsewhere = d.answers.filter(a => a.other_question);
    const records = [...d.citations, ...elsewhere];         // cited us outside the regular questions
    const citedBy = ASSISTANTS.filter(e => own[e]?.some(cites) || records.some(c => assistant(c.engine) === e));
    tavilyFinds(index, d.search);
    const on = FINDS.filter(e => index[e]?.found), checked = FINDS.filter(e => index[e]);
    const S = Object.fromEntries(Object.entries(d.search).map(([v, s]) => [v, { ...s, total: s.results.length }])), q = S.question;
    const now = stageOf({ cited: citedBy.length, asked: Object.keys(own).length, question: q, summary: S.summary, tavily: index.tavily?.found });
    const tally = {};
    for (const [a] of Object.values(own)) for (const h of uniq(a.sources.map(host))) if (h !== d.site) tally[h] = (tally[h] || 0) + 1;
    const instead = Object.entries(tally).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 2).map(([h]) => h).join(T.comma);
    const said = { cited: () => T.say.cited(citedBy.map(name).join(T.comma)), ranked: () => T.say.ranked(place(q), Object.keys(own).length) + (instead ? T.say.instead(instead) : ''), behind: () => T.say.behind(q ? place(q) : '', q?.results[0] ? host(q.results[0].url) : ''), missing: () => T.say.missing, waiting: () => T.say.waiting }[now]();
    const steps = [checked.length ? T.steps.on(on.length, checked.length) : '', q ? place(q) : '', citedBy.length || Object.keys(own).length ? T.steps.cited(citedBy.length) : '', d.views.length ? T.steps.views(d.views.reduce((n, v) => n + v.views, 0)) : ''];
    const verdict = `<div class="perf-verdict"><h2>${esc(said)}</h2><p>${esc(T.stages[now][2])}</p><ol>${steps.map((v, i) => v ? `<li><span class="muted">${esc(T.stepNames[i])}</span><strong>${esc(v)}</strong></li>` : '').join('')}</ol></div>`;

    const results = s => {
      const item = x => `<li class="${ours(x.url) === 2 ? 'ours' : ''}">${link(x.url, x.title || x.url)} ${ours(x.url) ? chip(T.ours) : ''}<br>${small(host(x.url) + (x.score == null ? '' : ` · ${T.similarity(x.score.toFixed(2))}`))}</li>`;
      const open = Math.max(SHOWN, s.rank || 0), rest = s.results.slice(open);
      return `<p><strong>${esc(place(s))}</strong> ${small(`Tavily ${md(s.measured_at)}`)}</p><ol class="perf-results">${s.results.slice(0, open).map(item).join('')}</ol>${rest.length ? `<details class="usage-details"><summary>${esc(T.more(rest.length))}</summary><ol class="perf-results" start="${open + 1}">${rest.map(item).join('')}</ol></details>` : ''}`;
    };
    const answers = ASSISTANTS.filter(e => own[e] || citedBy.includes(e)).sort((a, b) => citedBy.includes(b) - citedBy.includes(a)).map(e => {
      const last = own[e]?.[0], record = records.filter(c => assistant(c.engine) === e).map(c => c.measured_at).sort().pop();
      const state = last && cites(last) ? chip(T.citedUs) : citedBy.includes(e) ? chip(!last ? T.recorded(md(record)) : own[e].some(cites) ? T.citedBefore : T.citedOther) : chip(T.notCited, false);
      const seen = last ? uniq(last.sources.map(host)).filter(h => h !== d.site) : [];
      return `<div class="perf-answer"><h3>${esc(name(e))} ${state} ${small(last ? md(last.measured_at) : '')}</h3>${last ? `<p class="muted">${seen.length ? esc(T.citesInstead + T.colon) + seen.slice(0, 5).map(h => link(last.sources.find(u => host(u) === h), h)).join(T.comma) + (seen.length > 5 ? ' …' : '') : last.sources.length ? '' : esc(T.noSources)}</p>` : ''}</div>`;
    }).join('');

    const places = checked.map(e => {
      const x = index[e], pages = ['en', 'zh'].filter(l => l in x.pages), tip = [md(x.measured_at), x.note].filter(Boolean).join(' · ');
      return `<div><span>${esc(name(e))}</span><span>${pages.length ? pages.map(l => chip((x.pages[l] ? '' : '✕ ') + (l === 'en' ? T.en : T.zhv), x.pages[l], tip)).join(' ') : chip(x.found ? T.cols.on + (x.method === 'title_and_site' ? ` · ${T.withSite}` : '') : T.cols.off, x.found, tip)}</span></div>`;
    }).join('');
    const sources = a => a.sources.length ? `<ul class="perf-sources">${[...a.sources].sort((x, y) => ours(y) - ours(x)).map(u => `<li class="${ours(u) === 2 ? 'ours' : ''}">${link(u, host(u))}</li>`).join('')}</ul>` : `<p class="muted">${esc(T.noSources)}</p>`;
    const line = c => `<p>${chip(name(assistant(c.engine)))} ${small([md(c.measured_at), known(c.question), c.where].filter(Boolean).join(' · '))}</p>`;
    const past = d.history.filter(h => h.variant === 'question').slice(0, 12).reverse();
    const daily = d.exposure.filter(x => x.variant === 'daily').sort((a, b) => a.start.localeCompare(b.start)), sum = k => d.exposure.reduce((n, x) => n + x[k], 0);
    const raw = [
      Object.keys(own).length ? `<h3>${esc(T.rawAnswers)}</h3>${ASSISTANTS.filter(e => own[e]).flatMap(e => own[e]).map(a => `<p><strong>${esc(name(assistant(a.engine)))}</strong> ${small([md(a.measured_at), known(a.question)].filter(Boolean).join(' · '))}</p>${sources(a)}`).join('')}` : '',
      records.length ? `<h3>${esc(T.otherQ)}</h3>${records.map(line).join('')}` : '',
      past.length > 1 ? `<h3>${esc(T.history)}</h3><p>${esc(past.map(h => `${md(h.measured_at)} ${place(h)}`).join(' → '))}</p>` : '',
      d.exposure.length ? `<h3>${esc(T.exposure)}</h3><p>${esc(T.exposureSum(sum('impressions'), sum('clicks'), d.exposure.map(x => x.start).sort()[0].slice(5), d.exposure.map(x => x.end).sort().pop().slice(5)))}</p>${daily.length ? `<p>${daily.map(x => `${esc(x.start.slice(5))} <strong>${x.impressions}</strong>${d.self_test_days.includes(x.start) ? ` ${small(T.selfDay)}` : ''}`).join('　')}</p>` : ''}` : '',
    ].join('');
    root.innerHTML = `<p><a href="#${from}">${esc(T.back)}</a></p>` + heading(esc(title(d)), esc(day(d.published_at)), `<a class="quiet-link" href="/post/${esc(slug)}?lang=${lang}" target="_blank" rel="noopener">${esc(T.open)}</a>`) + verdict +
      section(T.cols.question, known(d.prompt?.question) && `<p class="perf-ask">${esc(d.prompt.question)}</p>`) +
      `<div class="perf-grid wide">${section(T.results, q && results(q))}${section(T.answers, answers)}</div>` +
      section(T.summary, S.summary && `${d.prompt?.summary ? `<p class="perf-ask">${esc(d.prompt.summary)}</p>` : ''}${results(S.summary)}`, T.summaryNote) +
      section(T.cols.index, places && `<div class="perf-places">${places}</div>`) + (raw ? `<details class="form-section perf-raw"><summary>${esc(T.raw)}</summary>${raw}</details>` : '');
  }
}
