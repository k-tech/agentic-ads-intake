// "效果" page: how each article does in search and in AI answers. Data comes from /api/v1/performance.
const TEXT = {
  zh: {
    nav: '效果', head: '文章效果', sub: '每篇文章的浏览量、搜索排名、AI 引用情况，以及竞争对手。',
    tabs: { effect: '效果', index: '收录', rivals: '对手' }, all: '全部文章', topic: '专题', daily: '日报',
    article: '文章', published: '发布日期', views: '浏览量', question: '问题搜索排名', summary: '摘要搜索排名', similarity: '摘要相似度',
    exposure: 'Google AI 展示', claude: 'Claude 引用', cited: '引用本文的 AI',
    hints: { views: '真人打开的次数', question: '用读者会问的问题去搜，本文排第几', summary: '把全文概括成一句话去搜，本文排第几', similarity: '这句概括与本文的接近程度，满分 1', exposure: '展示次数 / 点击次数', claude: '引用次数 / 提问次数' },
    out: '10 名以外', rank: n => `第 ${n}`, otherDays: n => `未自测日 ${n}`, withSite: '加站名',
    en: '英文', zhv: '中文', found: '能搜到', notFound: '搜不到',
    indexNote: '每篇有英文、中文两个网址，有一个被收录就算这篇已收录。Google、Bing 看官方站长后台；ChatGPT、Claude 限定只搜我们的网站，拿英文标题去搜；Muse、Tavily、Brave 按标题搜，不限定网站。鼠标放到标记上能看到哪天查的。',
    effectNote: '浏览量从 12-23 开始统计。排名和相似度来自搜索引擎 Tavily。Claude 引用：专题统计近 4 周，日报统计发布以来。空白表示暂无数据。',
    gapNote: d => `访问日志断过，这几天的浏览量没算进去：${d}。`, withheld: '这道题自动复查也在用，题目不放在这里',
    selfNote: 'Google AI 展示包含我们自己测试产生的次数', manualNote: (a, b) => `，统计时段为 ${a} 至 ${b}`, stop: '。',
    statViews: '浏览量合计', statTop: '问题搜索进前 10', statClaude: '近 4 周被 Claude 引用', statRival: '最常排在我们前面', of: (a, b) => `${a} / ${b} 篇`,
    updated: '数据到', updSearch: '搜索', updViews: '浏览量', updClaude: 'Claude', updIndex: '收录',
    rivalSearch: '同样的搜索，谁排在我们前面', rivalAnswers: 'AI 回答里最常引用谁', byQuestion: '按问题搜索', bySummary: '按摘要搜索',
    rivalNote: (n, top, first) => `共 ${n} 篇文章，每篇搜索一次。我们有 ${top} 篇进前 10，其中 ${first} 篇排第 1。我们没进前 10 时，前 10 里的网站都算排在我们前面。`,
    site: '网站', top10: '进前 10 的次数', ahead: '排在我们前面的次数', answers: '被引用的题数', answersNote: (n, own) => `问了 ${n} 题，${own} 题引用了我们的网站`,
    empty: '还没有数据', back: '← 返回列表', open: '打开文章 ↗', prompts: '搜索用语', promptQ: '读者会问的问题', promptS: '一句话摘要',
    results: '前 20 条结果', ours: '我们', history: '排名变化', aiAnswers: '各家 AI 引用了谁', citedUs: '引用了这篇', citedOther: '引用了我们别的文章', notCited: '没引用我们',
    earlier: n => `更早的 ${n} 次`, otherQ: '别的问题的回答里引用了这篇', citations: '以前问到的引用', noSources: '没有给出来源', score: '相似度', exposureDays: '按天的展示', selfDay: '当天我们自己也问过',
  },
  en: {
    nav: 'Performance', head: 'Article Performance', sub: 'Who reads each article, where it ranks for the same question, whether AI assistants cite it, and who the rivals are.',
    tabs: { effect: 'Results', index: 'Indexing', rivals: 'Rivals' }, all: 'All articles', topic: 'Research', daily: 'Daily',
    article: 'Article', published: 'Published', views: 'Views', question: 'Question rank', summary: 'Summary rank', similarity: 'Summary similarity',
    exposure: 'Google AI', claude: 'Claude citations', cited: 'Cited by',
    hints: { views: 'Opened by people', question: 'Our position when searching a question readers ask', summary: 'Our position when searching a one-sentence summary of the article', similarity: 'How close that summary is to the article, 1 is the maximum', exposure: 'Impressions / clicks', claude: 'Times cited / times asked' },
    out: 'Outside top 10', rank: n => `#${n}`, otherDays: n => `${n} on days without our tests`, withSite: 'With site name',
    en: 'EN', zhv: 'ZH', found: 'Found', notFound: 'Not found',
    indexNote: 'Each article has an English and a Chinese URL; one indexed URL counts. Google and Bing: webmaster consoles. ChatGPT and Claude: English title, search limited to our site. Muse, Tavily and Brave: title, no site limit. Hover a mark to see when it was checked.',
    effectNote: 'Views are counted from December 23. Ranks and similarity come from the Tavily search engine. Claude citations cover the last 4 weeks for research articles and all time for dailies. Blank means no data yet.',
    gapNote: d => `The access log has gaps; views on these days are not counted: ${d}.`, withheld: 'Also used in the automated review, so the wording is not shown',
    selfNote: 'Google AI impressions include some from our own tests', manualNote: (a, b) => ` and cover ${a} to ${b}`, stop: '.',
    statViews: 'Total views', statTop: 'Top 10 by question', statClaude: 'Cited by Claude, 4 weeks', statRival: 'Most often ahead of us', of: (a, b) => `${a} / ${b}`,
    updated: 'Data as of', updSearch: 'search', updViews: 'views', updClaude: 'Claude', updIndex: 'indexing',
    rivalSearch: 'Who ranks ahead of us in the same searches', rivalAnswers: 'Who AI answers cite most', byQuestion: 'By question', bySummary: 'By summary',
    rivalNote: (n, top, first) => `${n} articles, one search each. Ours is in the top 10 for ${top} and first for ${first}. When we are not in the top 10, every result there counts as ahead of us.`,
    site: 'Site', top10: 'In top 10', ahead: 'Ahead of us', answers: 'Questions citing it', answersNote: (n, own) => `${n} questions asked, ${own} cited our site`,
    empty: 'No data yet', back: '← Back to list', open: 'Open article ↗', prompts: 'Search wording', promptQ: 'Question readers ask', promptS: 'One-sentence summary',
    results: 'Top 20 results', ours: 'Ours', history: 'Rank history', aiAnswers: 'Who each AI cites', citedUs: 'Cites this article', citedOther: 'Cites another article of ours', notCited: 'Does not cite us',
    earlier: n => `${n} earlier answers`, otherQ: 'Cited in answers to other questions', citations: 'Earlier citations', noSources: 'No sources given', score: 'similarity', exposureDays: 'Impressions by day', selfDay: 'we also asked that day',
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
  const upd = prefix => Object.entries(D.updated).filter(([k]) => k.startsWith(prefix)).map(([, v]) => v).sort().pop();

  // Each column: how to show one article, and the number used for sorting (null always sorts last). No data = empty cell.
  const rankCell = v => ({
    show: r => { const s = r.search[v]; return !s ? '' : s.rank ? `<strong>${esc(T.rank(s.rank))}</strong>` : quiet(T.out); },
    num: r => { const s = r.search[v]; return !s ? null : -(s.rank || 999); },
  });
  const claude = r => r.answers.claude;
  const COLS = {
    published: { show: r => `<span class="nowrap">${esc(day(r.published_at))}</span>`, num: r => Date.parse(r.published_at) || null },
    views: { show: r => r.views ? `<strong>${r.views.views}</strong>` : '', num: r => r.views ? r.views.views : null },
    question: rankCell('question'), summary: rankCell('summary'),
    similarity: {
      show: r => { const s = r.search.summary; return s?.rank && s.score != null ? esc(s.score.toFixed(2)) : ''; },
      num: r => { const s = r.search.summary; return s?.rank && s.score != null ? s.score : null; },
    },
    exposure: {
      show: r => !r.exposure ? '' : `${r.exposure.impressions} / ${r.exposure.clicks}${D.exposure_source === 'daily' ? `<br>${small(T.otherDays(r.exposure.other_days))}` : ''}`,
      num: r => r.exposure ? r.exposure.impressions : null,
    },
    claude: {
      show: r => {
        const a = claude(r); if (!a) return '';
        const [cited, asked] = r.kind === 'daily' ? [a.cited, a.asked] : [a.cited_window, a.asked_window];
        return asked ? `${cited} / ${asked}` : '';
      },
      num: r => { const a = claude(r); return !a ? null : r.kind === 'daily' ? a.cited / a.asked : a.asked_window ? a.cited_window / a.asked_window : null; },
    },
    cited: { show: r => r.cited_by.length ? r.cited_by.map(e => chip(engine(e), true)).join(' ') : '', num: r => r.cited_by.length },
  };
  for (const e of INDEX_ORDER) COLS['ix_' + e] = {
    label: engine(e), sum: `${rows.filter(r => r.index[e]?.found).length} / ${rows.filter(r => r.index[e]).length}`,
    show: r => {
      const x = r.index[e]; if (!x) return '';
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
    const th = (k, label, tip = '', sum = '') => `<th aria-sort="${sort.key === k ? (sort.desc ? 'descending' : 'ascending') : 'none'}"><button type="button" class="th-sort" data-sort="${k}"${tip ? ` aria-label="${esc(`${label}：${tip}`)}"` : ''}>${esc(label)}<span aria-hidden="true">${sort.key === k ? (sort.desc ? ' ↓' : ' ↑') : ''}</span>${tip || sum ? `<small>${esc(tip || sum)}</small>` : ''}</button></th>`;
    return `<div class="panel table-wrap perf-table"><table><thead><tr>${th('article', T.article)}${keys.map(k => th(k, COLS[k].label || T[k], T.hints[k], COLS[k].sum)).join('')}</tr></thead><tbody>${sorted.map(r =>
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
    : [T.effectNote, D.uncounted_days.length ? T.gapNote(D.uncounted_days.map(d => d.slice(5)).join(lang === 'en' ? ', ' : '、')) : '', span.length ? T.selfNote + (D.exposure_source === 'manual' ? T.manualNote(span[0].start.slice(5), span[0].end.slice(5)) : '') + T.stop : ''].filter(Boolean).join(lang === 'en' ? ' ' : '');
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
      const s = d.search[v]; if (!s) return '';
      const past = d.history.filter(h => h.variant === v).slice(0, 8).reverse();
      return `<p class="muted">${esc(md(s.measured_at))} · Tavily · ${esc(s.rank ? T.rank(s.rank) : T.out)}</p>` + (past.length > 1 ? `<p class="muted">${esc(T.history)}：${esc(past.map(h => `${md(h.measured_at)} ${h.rank ? T.rank(h.rank) : T.out}`).join(' → '))}</p>` : '') +
        `<ol class="perf-results">${s.results.map(x => `<li class="${mine(x.url) === 2 ? 'ours' : ''}">${link(x.url, x.title || x.url)} ${mine(x.url) ? chip(T.ours, true) : ''}<br>${small(`${site(x.url)}${x.score == null ? '' : ` · ${T.score} ${x.score.toFixed(2)}`}`)}</li>`).join('')}</ol>`;
    };
    const verdict = a => a.cited.includes(slug) ? chip(T.citedUs, true) : a.cited.length ? chip(T.citedOther, false) : chip(T.notCited, false);
    const answer = a => `<div class="perf-answer"><p>${verdict(a)} ${small(`${md(a.measured_at)} · ${ask(a.question)}${a.note ? ` · ${a.note}` : ''}`)}</p>` +
      (a.sources.length ? `<ul class="perf-sources">${a.sources.map(u => `<li class="${mine(u) === 2 ? 'ours' : ''}">${link(u, site(u))}</li>`).join('')}</ul>` : `<p class="muted">${esc(T.noSources)}</p>`) + '</div>';
    const own = Map.groupBy ? Map.groupBy(d.answers.filter(a => !a.other_question), a => a.engine) : d.answers.filter(a => !a.other_question).reduce((m, a) => m.set(a.engine, [...(m.get(a.engine) || []), a]), new Map());
    const elsewhere = d.answers.filter(a => a.other_question);
    const section = (h, body) => body ? `<section class="form-section"><h2>${esc(h)}</h2>${body}</section>` : '';
    root.innerHTML = `<p><a href="#performance">${esc(T.back)}</a></p>` + heading(esc(title(d)), `${esc(day(d.published_at))}`, `<a class="quiet-link" href="/post/${esc(slug)}" target="_blank" rel="noopener">${esc(T.open)}</a>`) +
      section(T.prompts, [[T.promptQ, ask(d.prompt?.question)], [T.promptS, d.prompt?.summary]].filter(([, v]) => v).map(([k, v]) => `<p><strong>${esc(k)}</strong><br>${esc(v)}</p>`).join('')) +
      `<div class="perf-grid wide">${section(T.question, search('question'))}${section(T.summary, search('summary'))}</div>` +
      section(T.aiAnswers, [...own].map(([e, list]) => `<h3>${esc(engine(e))}</h3>${answer(list[0])}${list.length > 1 ? `<details class="usage-details"><summary>${esc(T.earlier(list.length - 1))}</summary>${list.slice(1).map(answer).join('')}</details>` : ''}`).join('') +
      (elsewhere.length ? `<h3>${esc(T.otherQ)}</h3>${elsewhere.map(a => `<p>${chip(engine(a.engine), true)} ${small(`${md(a.measured_at)} · ${ask(a.question)}`)}</p>`).join('')}` : '') +
      (d.citations.length ? `<h3>${esc(T.citations)}</h3>${d.citations.map(c => `<p>${chip(engine(c.engine), true)} ${small([md(c.measured_at), ask(c.question), c.where].filter(Boolean).join(' · '))}</p>`).join('')}` : '')) +
      (d.exposure.some(x => x.variant === 'daily') ? `<section class="form-section"><h2>${esc(T.exposureDays)}</h2><p>${d.exposure.map(x => `${esc(x.start.slice(5))} <strong>${x.impressions}</strong>${d.self_test_days.includes(x.start) ? ` ${small(T.selfDay)}` : ''}`).join('　')}</p></section>` : '');
  }
}
