// "效果" page: how each article does in search and in AI answers. Data comes from /api/v1/performance.
const TEXT = {
  zh: {
    nav: '效果', head: '文章效果', sub: '每篇文章有多少人看、同一个问题排第几、AI 有没有引用，以及对手是谁。',
    tabs: { effect: '效果', index: '收录', rivals: '对手' }, all: '全部文章', topic: '专题', daily: '日报',
    article: '文章', published: '发布日期', views: '浏览量', question: '真实问题名次', summary: '一句话总结名次', similarity: '相似度',
    exposure: 'Google AI 展示', claude: 'Claude 引用', cited: '被谁引用过',
    notConnected: '没接通', noViews: '还没数', notAsked: '没问过', out: n => `没进前 ${n}`, rank: n => `第 ${n}`, first: '我们第一',
    noExposure: '没有展示数据', shows: n => `${n} 次`, clicks: n => `点击 ${n}`, otherDays: n => `没自测的日子 ${n} 次`,
    enough: (n, k) => `${n} 次里 ${k} 次`, some: k => `${k} 次`, few: (n, full) => `才问 ${n} 次，满 ${full} 次再看`, stale: '近 4 周没问过',
    seenYes: '出现过', seenNo: '没出现', askedN: n => `问过 ${n} 次`, none: '还没有',
    simTitle: '拿一句话总结去搜的那一次：我们的分 / 第一名的分。Tavily 给的相关分，越接近第一名越好。', simOf: '按一句话总结', noScore: '没给分', withSite: '加站名',
    en: '英文', zhv: '中文', found: '能搜到', notFound: '搜不到', waiting: '待查', notIndexed: '没收录',
    indexNote: '每篇有英文、中文两个网址，有一个被收录就算这篇已收录。Google、Bing 看官方站长后台；ChatGPT、Claude 限定只搜我们的网站，拿英文标题去搜；Muse、Tavily、Brave 按标题搜，不限定网站。鼠标放到标记上能看到哪天查的。',
    effectNote: '浏览量只算像真人的打开，从 12-23 开始有。名次是拿同一句话去 Tavily 搜，看这篇文章排第几。换个问法，名次会差很多，所以两种问法都放。',
    gapNote: d => `访问日志断过，这几天的浏览量没算进去：${d}。`, withheld: '这道题自动复查也在用，题目不放在这里',
    selfNote: 'Google AI 展示里混着我们自己测试时问出来的次数。', manualNote: (a, b) => `这份数是从 Search Console 网页上抄的，${a} 到 ${b}。`,
    statViews: '浏览量合计', statTop: '真实问题进前 10', statClaude: '近 4 周被 Claude 引用', statRival: '最常排在我们前面', of: (a, b) => `${a} / ${b} 篇`,
    updated: '数据到', updSearch: '搜索', updViews: '浏览量', updClaude: 'Claude', updIndex: '收录',
    rivalSearch: '搜同一个问题，谁排在我们前面', rivalAnswers: 'AI 回答里最常引用谁', byQuestion: '用真实问题搜', bySummary: '用一句话总结搜',
    rivalNote: (n, top, first) => `${n} 篇文章，每篇用一个问法搜一次。我们的文章进前 10 的有 ${top} 篇，排第 1 的有 ${first} 篇。我们没进前 10 的题，前 10 里的网站都算排在我们前面。`,
    site: '网站', top10: '进前 10 的题数', ahead: '排在我们前面的题数', answers: '被引用的题数', answersNote: (n, own) => `问了 ${n} 题，${own} 题引用了我们的网站`,
    empty: '还没有数据', back: '← 返回列表', open: '打开文章 ↗', prompts: '用来搜的两句话', promptQ: '真实问题', promptS: '一句话总结', noPrompt: '还没写',
    results: '前 20 条结果', ours: '我们', history: '名次变化', aiAnswers: '各家 AI 引用了谁', citedUs: '引用了这篇', citedOther: '引用了我们别的文章', notCited: '没引用我们',
    earlier: n => `更早的 ${n} 次`, otherQ: '别的问题的回答里引用了这篇', citations: '以前问到的引用', noSources: '没有给出来源', score: '相关分', exposureDays: '按天的展示', selfDay: '当天我们自己也问过',
  },
  en: {
    nav: 'Performance', head: 'Article Performance', sub: 'Who reads each article, where it ranks for the same question, whether AI assistants cite it, and who the rivals are.',
    tabs: { effect: 'Results', index: 'Indexing', rivals: 'Rivals' }, all: 'All articles', topic: 'Research', daily: 'Daily',
    article: 'Article', published: 'Published', views: 'Views', question: 'Rank: real question', summary: 'Rank: one-line summary', similarity: 'Similarity',
    exposure: 'Google AI impressions', claude: 'Claude citations', cited: 'Cited by',
    notConnected: 'Not connected', noViews: 'No count yet', notAsked: 'Not asked', out: n => `Not in top ${n}`, rank: n => `#${n}`, first: 'We are first',
    noExposure: 'No impression data', shows: n => `${n}`, clicks: n => `${n} clicks`, otherDays: n => `${n} on days we did not test`,
    enough: (n, k) => `${k} of ${n}`, some: k => `${k}×`, few: (n, full) => `asked ${n}×, wait for ${full}`, stale: 'Not asked in 4 weeks',
    seenYes: 'Cited', seenNo: 'Not cited', askedN: n => `asked ${n}×`, none: 'None yet',
    simTitle: 'From the one-line summary search: our score / the first result\'s score. Relevance score from Tavily.', simOf: 'one-line summary', noScore: 'No score', withSite: 'With site name',
    en: 'EN', zhv: 'ZH', found: 'Found', notFound: 'Not found', waiting: 'Pending', notIndexed: 'Not indexed',
    indexNote: 'Each article has an English and a Chinese URL; one indexed URL counts. Google and Bing: webmaster consoles. ChatGPT and Claude: English title, search limited to our site. Muse, Tavily and Brave: title, no site limit. Hover a mark to see when it was checked.',
    effectNote: 'Views count only visits that look human, starting December 23. Rank is this article\'s position when Tavily searches the sentence. Wording changes the rank a lot, so both wordings are shown.',
    gapNote: d => `The access log has gaps; views on these days are not counted: ${d}.`, withheld: 'Also used in the automated review, so the wording is not shown',
    selfNote: 'Google AI impressions include some caused by our own tests.', manualNote: (a, b) => `Copied from the Search Console page, ${a} to ${b}.`,
    statViews: 'Total views', statTop: 'Top 10 for the real question', statClaude: 'Cited by Claude, 4 weeks', statRival: 'Most often ahead of us', of: (a, b) => `${a} / ${b}`,
    updated: 'Data as of', updSearch: 'search', updViews: 'views', updClaude: 'Claude', updIndex: 'indexing',
    rivalSearch: 'Who ranks ahead of us for the same question', rivalAnswers: 'Who AI answers cite most', byQuestion: 'Real question', bySummary: 'One-line summary',
    rivalNote: (n, top, first) => `${n} articles, one search each. Ours is in the top 10 for ${top} and first for ${first}. When we are not in the top 10, every result there counts as ahead of us.`,
    site: 'Site', top10: 'In top 10', ahead: 'Ahead of us', answers: 'Questions citing it', answersNote: (n, own) => `${n} questions asked, ${own} cited our site`,
    empty: 'No data yet', back: '← Back to list', open: 'Open article ↗', prompts: 'The two sentences searched', promptQ: 'Real question', promptS: 'One-line summary', noPrompt: 'Not written yet',
    results: 'Top 20 results', ours: 'Ours', history: 'Rank history', aiAnswers: 'Who each AI cites', citedUs: 'Cites this article', citedOther: 'Cites another article of ours', notCited: 'Does not cite us',
    earlier: n => `${n} earlier answers`, otherQ: 'Cited in answers to other questions', citations: 'Earlier citations', noSources: 'No sources given', score: 'score', exposureDays: 'Impressions by day', selfDay: 'we also asked that day',
  },
};
const ENGINE = { google: 'Google', bing: 'Bing', chatgpt: 'ChatGPT', claude: 'Claude', muse: 'Muse', tavily: 'Tavily', brave: 'Brave', gemini: 'Gemini', google_ai_mode: { zh: 'Google AI 模式', en: 'Google AI Mode' }, copilot: 'Copilot', codex: 'ChatGPT (Codex)' };
const INDEX_ORDER = ['google', 'bing', 'chatgpt', 'claude', 'muse', 'tavily', 'brave'];

let tab = 'effect', kind = '', variant = 'question', sort = { key: 'published', desc: true };
export const performanceTitle = lang => TEXT[lang].nav;

export async function performanceView({ lang, api, esc, root, heading, slug, rerender }) {
  const T = TEXT[lang];
  const engine = e => (typeof ENGINE[e] === 'object' ? ENGINE[e][lang] : ENGINE[e]) || e;
  const day = v => v ? new Date(v).toLocaleDateString('sv-SE', { timeZone: 'Asia/Shanghai' }) : '';
  const md = v => day(v).slice(5);
  const title = r => (lang === 'en' ? r.title_en || r.title : r.title || r.title_en);
  const small = s => s ? `<small class="muted">${esc(s)}</small>` : '';
  const chip = (s, on, tip = '') => `<span class="mark ${on ? 'yes' : ''}"${tip ? ` title="${esc(tip)}"` : ''}>${esc(s)}</span>`;
  const ask = q => (q === '[withheld]' ? T.withheld : q);
  const quiet = s => `<span class="muted">${esc(s)}</span>`;

  if (slug) return detailView();
  const D = await api('/performance');
  const rows = D.rows.filter(r => !kind || r.kind === kind);
  const has = prefix => Object.keys(D.updated).some(k => k.startsWith(prefix));
  const upd = prefix => Object.entries(D.updated).filter(([k]) => k.startsWith(prefix)).map(([, v]) => v).sort().pop();

  // Each column: how to show one article, and the number used for sorting (null always sorts last).
  const rankCell = v => ({
    show: r => { const s = r.search[v]; return !s ? quiet(T.notAsked) : s.rank ? `<strong>${esc(T.rank(s.rank))}</strong>` : quiet(T.out(s.total)); },
    num: r => { const s = r.search[v]; return !s ? null : -(s.rank || 999); },
  });
  const claude = r => r.answers.claude;
  const COLS = {
    published: { show: r => `<span class="nowrap">${esc(day(r.published_at))}</span>`, num: r => Date.parse(r.published_at) || null },
    views: { show: r => r.views ? `<strong>${r.views.views}</strong>` : quiet(has('views') ? T.noViews : T.notConnected), num: r => r.views ? r.views.views : null },
    question: rankCell('question'), summary: rankCell('summary'),
    similarity: {
      show: r => { const s = r.search.summary; return !s ? quiet(T.notAsked) : !s.rank ? quiet(T.out(s.total)) : s.score == null || s.top_score == null ? quiet(T.noScore) : s.rank === 1 ? `${s.score.toFixed(2)}<br>${small(T.first)}` : `${s.score.toFixed(2)} / ${s.top_score.toFixed(2)}`; },
      num: r => { const s = r.search.summary; return s && s.rank && s.score != null && s.top_score != null ? s.score - s.top_score : null; }, tip: T.simTitle, sum: T.simOf,
    },
    exposure: {
      show: r => !D.exposure_source ? quiet(T.notConnected) : !r.exposure ? quiet(T.noExposure)
        : `<strong>${esc(T.shows(r.exposure.impressions))}</strong><br>${small([T.clicks(r.exposure.clicks), D.exposure_source === 'daily' ? T.otherDays(r.exposure.other_days) : ''].filter(Boolean).join(' · '))}`,
      num: r => r.exposure ? r.exposure.impressions : null,
    },
    claude: {
      show: r => {
        const a = claude(r); if (!a) return quiet(T.notAsked);
        if (r.kind === 'daily') return `${a.cited ? `<strong>${esc(T.seenYes)}</strong>` : esc(T.seenNo)}<br>${small(T.askedN(a.asked))}`;
        if (!a.asked_window) return quiet(T.stale);
        return a.asked_window >= D.window.full ? `<strong>${esc(T.enough(a.asked_window, a.cited_window))}</strong>` : `<strong>${esc(T.some(a.cited_window))}</strong><br><small class="muted wrap">${esc(T.few(a.asked_window, D.window.full))}</small>`;
      },
      num: r => { const a = claude(r); return !a ? null : r.kind === 'daily' ? a.cited / a.asked : a.asked_window ? a.cited_window / a.asked_window : null; },
    },
    cited: { show: r => r.cited_by.length ? r.cited_by.map(e => chip(engine(e), true)).join(' ') : quiet(T.none), num: r => r.cited_by.length },
  };
  for (const e of INDEX_ORDER) COLS['ix_' + e] = {
    label: engine(e), sum: `${rows.filter(r => r.index[e]?.found).length} / ${rows.filter(r => r.index[e]).length}`,
    show: r => {
      const x = r.index[e]; if (!x) return quiet(T.waiting);
      const tip = [md(x.measured_at), x.note].filter(Boolean).join(' · ');
      if (Object.keys(x.pages).length) return `<span class="nowrap">${['en', 'zh'].filter(l => l in x.pages).map(l => chip((x.pages[l] ? '' : '✕ ') + (l === 'en' ? T.en : T.zhv), x.pages[l], tip)).join(' ')}</span>`;
      return x.found ? chip((x.method === 'title_and_site' ? T.withSite : T.found) + (x.rank ? ` · ${T.rank(x.rank)}` : ''), true, tip) : chip('✕', false, `${T.notFound} · ${tip}`);
    },
    num: r => { const x = r.index[e]; return !x ? null : x.found ? 2 + Object.values(x.pages).filter(Boolean).length : 0; },
  };

  const table = keys => {
    const sorted = [...rows].sort((a, b) => {
      if (sort.key === 'article') return title(a).localeCompare(title(b), lang) * (sort.desc ? -1 : 1);
      const f = (COLS[sort.key] || COLS.published).num, x = f(a), y = f(b);
      return x === null || y === null ? (x === null) - (y === null) : (sort.desc ? y - x : x - y);
    });
    const th = (k, label, tip = '', sum = '') => `<th aria-sort="${sort.key === k ? (sort.desc ? 'descending' : 'ascending') : 'none'}"><button type="button" class="th-sort" data-sort="${k}"${tip ? ` title="${esc(tip)}"` : ''}>${esc(label)}<span aria-hidden="true">${sort.key === k ? (sort.desc ? ' ↓' : ' ↑') : ''}</span>${sum ? `<br>${small(sum)}` : ''}</button></th>`;
    return `<div class="panel table-wrap perf-table"><table><thead><tr>${th('article', T.article)}${keys.map(k => th(k, COLS[k].label || T[k], COLS[k].tip, COLS[k].sum)).join('')}</tr></thead><tbody>${sorted.map(r =>
      `<tr><td><a href="#performance/${esc(r.slug)}">${esc(title(r))}</a><br>${small(T[r.kind])}</td>${keys.map(k => `<td>${COLS[k].show(r)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  };

  const rivals = () => {
    const S = D.competitors.search[variant], A = Object.entries(D.competitors.answers);
    const list = (cols, items) => `<div class="panel table-wrap"><table><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${items.join('')}</tbody></table></div>`;
    return `<div class="section-bar"><h2>${esc(T.rivalSearch)}</h2><div class="tab-bar plain">${['question', 'summary'].map(v => `<button type="button" class="tab-btn ${variant === v ? 'active' : ''}" data-variant="${v}">${esc(v === 'question' ? T.byQuestion : T.bySummary)}</button>`).join('')}</div></div>` +
      (S.asked ? `<p class="muted">${esc(T.rivalNote(S.asked, S.own_top10, S.own_first))}</p>` + list([T.site, T.ahead, T.top10], S.domains.slice(0, 15).map(d => `<tr><td>${esc(d.domain)}</td><td><strong>${d.ahead}</strong></td><td>${d.top10}</td></tr>`)) : `<div class="empty">${esc(T.empty)}</div>`) +
      `<h2 class="perf-h2">${esc(T.rivalAnswers)}</h2>` + (A.length ? `<div class="perf-grid">${A.map(([e, x]) => `<section><h3>${esc(engine(e))}</h3><p class="muted">${esc(T.answersNote(x.asked, x.own))}</p>${list([T.site, T.answers], x.domains.slice(0, 8).map(d => `<tr><td>${esc(d.domain)}</td><td>${d.answers}</td></tr>`))}</section>`).join('')}</div>` : `<div class="empty">${esc(T.empty)}</div>`);
  };

  const viewed = D.rows.filter(r => r.views), Q = D.competitors.search.question, topics = D.rows.filter(r => r.kind === 'topic' && claude(r)?.asked_window);
  const stat = (label, value) => `<span>${esc(label)} <strong>${esc(value)}</strong></span>`;
  const bar = [viewed.length ? stat(T.statViews, viewed.reduce((n, r) => n + r.views.views, 0)) : '', Q.asked ? stat(T.statTop, T.of(Q.own_top10, Q.asked)) : '',
    topics.length ? stat(T.statClaude, T.of(topics.filter(r => claude(r).cited_window).length, topics.length)) : '', Q.domains[0]?.ahead ? stat(T.statRival, Q.domains[0].domain) : ''].join('');
  const clock = v => new Date(v).toLocaleTimeString('sv-SE', { timeZone: 'Asia/Shanghai', hour: '2-digit', minute: '2-digit' });
  const dates = [['search', T.updSearch], ['views', T.updViews], ['answer:claude', T.updClaude], ['index', T.updIndex]].filter(([p]) => upd(p)).map(([p, n]) => `${n} ${md(upd(p))}${p === 'views' ? ` ${clock(upd(p))}` : ''}`).join(' · ');
  const span = D.rows.map(r => r.exposure).filter(Boolean), note = tab === 'index' ? T.indexNote
    : [T.effectNote, D.uncounted_days.length ? T.gapNote(D.uncounted_days.map(d => d.slice(5)).join(lang === 'en' ? ', ' : '、')) : '', span.length ? T.selfNote : '', D.exposure_source === 'manual' && span.length ? T.manualNote(span[0].start.slice(5), span[0].end.slice(5)) : ''].filter(Boolean).join(lang === 'en' ? ' ' : '');
  root.innerHTML = heading(esc(T.head), esc(T.sub)) + (bar ? `<div class="coverage-bar">${bar}</div>` : '') +
    `<div class="section-bar perf-bar"><div class="tab-bar plain">${Object.entries(T.tabs).map(([k, v]) => `<button type="button" class="tab-btn ${tab === k ? 'active' : ''}" data-tab="${k}">${esc(v)}</button>`).join('')}</div>` +
    (tab === 'rivals' ? '' : `<select id="perf-kind" aria-label="${esc(T.article)}">${['', 'topic', 'daily'].map(k => `<option value="${k}" ${kind === k ? 'selected' : ''}>${esc(T[k || 'all'])}</option>`).join('')}</select>`) +
    `${dates ? `<span class="muted">${esc(T.updated)} ${esc(dates)}</span>` : ''}</div>` +
    (tab === 'rivals' ? rivals() : `<p class="muted perf-note">${esc(note)}</p>` + (rows.length ? table(tab === 'index' ? ['published', ...INDEX_ORDER.map(e => 'ix_' + e)] : ['published', 'views', 'question', 'summary', 'similarity', 'exposure', 'claude', 'cited']) : `<div class="empty">${esc(T.empty)}</div>`));
  root.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { tab = b.dataset.tab; rerender(); });
  root.querySelectorAll('[data-variant]').forEach(b => b.onclick = () => { variant = b.dataset.variant; rerender(); });
  root.querySelectorAll('[data-sort]').forEach(b => b.onclick = () => { const k = b.dataset.sort; sort = { key: k, desc: sort.key === k ? !sort.desc : k !== 'article' }; rerender(); });
  const pick = root.querySelector('#perf-kind'); if (pick) pick.onchange = () => { kind = pick.value; rerender(); };

  async function detailView() {
    const d = await api('/performance/' + encodeURIComponent(slug));
    const link = (u, label) => /^https?:\/\//i.test(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : esc(label);
    const mine = u => { try { const x = new URL(u); return x.hostname.replace(/^www\./, '') === d.site ? (x.pathname.replace(/\.md$/, '').endsWith('/post/' + slug) ? 2 : 1) : 0; } catch { return 0; } };
    const site = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return u; } };
    const search = v => {
      const s = d.search[v]; if (!s) return `<p class="muted">${esc(T.notAsked)}</p>`;
      const past = d.history.filter(h => h.variant === v).slice(0, 8).reverse();
      return `<p class="muted">${esc(md(s.measured_at))} · Tavily · ${esc(s.rank ? T.rank(s.rank) : T.out(s.results.length))}</p>` + (past.length > 1 ? `<p class="muted">${esc(T.history)}：${esc(past.map(h => `${md(h.measured_at)} ${h.rank ? T.rank(h.rank) : T.out(h.total)}`).join(' → '))}</p>` : '') +
        `<ol class="perf-results">${s.results.map(x => `<li class="${mine(x.url) === 2 ? 'ours' : ''}">${link(x.url, x.title || x.url)} ${mine(x.url) ? chip(T.ours, true) : ''}<br>${small(`${site(x.url)}${x.score == null ? '' : ` · ${T.score} ${x.score.toFixed(2)}`}`)}</li>`).join('')}</ol>`;
    };
    const verdict = a => a.cited.includes(slug) ? chip(T.citedUs, true) : a.cited.length ? chip(T.citedOther, false) : chip(T.notCited, false);
    const answer = a => `<div class="perf-answer"><p>${verdict(a)} ${small(`${md(a.measured_at)} · ${ask(a.question)}${a.note ? ` · ${a.note}` : ''}`)}</p>` +
      (a.sources.length ? `<ul class="perf-sources">${a.sources.map(u => `<li class="${mine(u) === 2 ? 'ours' : ''}">${link(u, site(u))}</li>`).join('')}</ul>` : `<p class="muted">${esc(T.noSources)}</p>`) + '</div>';
    const own = Map.groupBy ? Map.groupBy(d.answers.filter(a => !a.other_question), a => a.engine) : d.answers.filter(a => !a.other_question).reduce((m, a) => m.set(a.engine, [...(m.get(a.engine) || []), a]), new Map());
    const elsewhere = d.answers.filter(a => a.other_question);
    root.innerHTML = `<p><a href="#performance">${esc(T.back)}</a></p>` + heading(esc(title(d)), `${esc(day(d.published_at))}`, `<a class="quiet-link" href="/post/${esc(slug)}" target="_blank" rel="noopener">${esc(T.open)}</a>`) +
      `<section class="form-section"><h2>${esc(T.prompts)}</h2><p><strong>${esc(T.promptQ)}</strong><br>${esc(ask(d.prompt?.question) || T.noPrompt)}</p><p><strong>${esc(T.promptS)}</strong><br>${esc(d.prompt?.summary || T.noPrompt)}</p></section>` +
      `<div class="perf-grid wide"><section class="form-section"><h2>${esc(T.byQuestion)}</h2>${search('question')}</section><section class="form-section"><h2>${esc(T.bySummary)}</h2>${search('summary')}</section></div>` +
      `<section class="form-section"><h2>${esc(T.aiAnswers)}</h2>${own.size ? [...own].map(([e, list]) => `<h3>${esc(engine(e))}</h3>${answer(list[0])}${list.length > 1 ? `<details class="usage-details"><summary>${esc(T.earlier(list.length - 1))}</summary>${list.slice(1).map(answer).join('')}</details>` : ''}`).join('') : `<p class="muted">${esc(T.notAsked)}</p>`}` +
      (elsewhere.length ? `<h3>${esc(T.otherQ)}</h3>${elsewhere.map(a => `<p>${chip(engine(a.engine), true)} ${small(`${md(a.measured_at)} · ${ask(a.question)}`)}</p>`).join('')}` : '') +
      (d.citations.length ? `<h3>${esc(T.citations)}</h3>${d.citations.map(c => `<p>${chip(engine(c.engine), true)} ${small([md(c.measured_at), ask(c.question), c.where].filter(Boolean).join(' · '))}</p>`).join('')}` : '') + '</section>' +
      (d.exposure.some(x => x.variant === 'daily') ? `<section class="form-section"><h2>${esc(T.exposureDays)}</h2><p>${d.exposure.map(x => `${esc(x.start.slice(5))} <strong>${x.impressions}</strong>${d.self_test_days.includes(x.start) ? ` ${small(T.selfDay)}` : ''}`).join('　')}</p></section>` : '');
  }
}
