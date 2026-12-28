// The sites we watch: one large block per site with how much it published, on what, and everything else it changed. Data comes from /api/v1/rivals.
const T = {
  zh: {
    lead: (d, w, o) => `盯住的几家网站今天一共发了 <strong>${d} 篇</strong>文章，近 7 天 ${w} 篇；我们近 7 天发了 ${o} 篇。`, hot: l => `他们近 7 天写得最多的题材是${l}。`,
    today: '今天', yesterday: '昨天', week: '近 7 天', site: '网站', topicsCol: '近 7 天写得最多', otherCol: '近 7 天其他动作', us: '我们', count: n => `${n} 篇`, day: '日',
    failed: (d, why) => `最近一次没有读到这个网站（${why}），下面是 ${d} 的数据。`, undated: n => `另有 ${n} 篇还没读到发布日期，数字可能会增加。`, since: d => `从 ${d} 开始记录。`,
    overlap: (n, c) => `和我们 ${n} 篇文章内容重合${c ? `，被 AI 引用 ${c} 篇` : ''}`, chart: '近 14 天每天发文', topics: '近 7 天的题材', them: '他们', usShort: '我们', same: n => `和我们的《${n}》同题`, writing: '近 7 天的写法', watched: '页面改动', pageNames: { home: '首页', homeMenu: '首页菜单', pricing: '价格页', robots: '爬虫规则', llms: 'llms.txt' }, unchanged: '没有改动', changedOn: d => `${d} 有改动`, comparing: d => `从 ${d} 开始比较，每次读取都和上一次对比。`, noArticles: '近 7 天没有发新文章。',
    words: n => `每篇约 ${n} 词`, faq: n => `${n}% 带常见问答`, claimed: d => `页面标注 ${d}`, early: (n, k) => `稿子提前写好、定时放出：近 14 天有 ${n} 篇，页面标注的日期比实际上线平均早 ${k} 天。`, tables: n => `${n}% 带表格`, was: s => `此前：${s}`, sep: '，', list: '、',
    log: '动作记录', older: (n, d) => `查看更早 ${n} 天的动作，到 ${d}`, newer: '收起更早的动作', more: n => `再看 ${n} 篇`, morePages: n => `再看 ${n} 个`, less: '收起', none: '近 14 天没有动作。', dayNew: n => `新发 ${n} 篇`, dayUpdated: n => `更新 ${n} 篇`,
    kinds: { published: '新文章', updated: '更新旧文章', removed: '下线文章', pages: '新增页面', home: '首页改动', pricing: '价格页改动', robots: '爬虫规则改动', llms: 'llms.txt 改动' },
    tagged: (t, n) => `“${t}”栏目发了 ${n} 篇`, updatedN: n => `更新了 ${n} 篇旧文章`, markedN: n => `网站标注更新了 ${n} 篇旧文章`, removedN: n => `下线了 ${n} 篇文章`, unseen: '没有改动前的版本可以比较，看不到具体改了什么。', moved: '已转到新网址', pagesN: (n, s) => `在 ${s} 新增 ${n} 个页面`, newSection: '新栏目', root: '根目录', after: d => `${d} 之后出现`,
    fields: { title: '标题', h1: '主标题', headings: '小标题', menu: '菜单', prices: '价格', words: '字数', faq: '常见问答', tables: '表格数', lines: '内容' }, added: '增加', removed: '去掉', yes: '有', no: '没有',
    empty: '还没有读取过。后台每 6 小时读取一次。', off: '还没有开启自动读取，暂时没有数据。', other: '其他',
    topicNames: { chatgpt: 'ChatGPT 等 AI 助手', protocol: '协议与标准', mcp: 'MCP 与接口', visibility: '搜索与 AI 可见度', ctv: 'CTV 与视频', retail: '电商与零售媒体', programmatic: '程序化交易', meta: 'Meta 广告', google: 'Google 广告', social: '社媒与达人', agent: 'AI 与智能体', privacy: '监管与隐私', measure: '衡量与指标', creative: '素材与创意', audio: '播客与音频', gaming: '游戏', outdoor: '户外广告', mobile: 'App 与移动端', business: '公司动态与市场', glossary: '术语词条', other: '其他' },
    note: '日期按北京时间；有的网站列表只写日期不写时间，开始记录之前的文章可能差一天。新文章和旧文章的更新来自各网站公开的网址清单和文章页；首页、价格页和爬虫规则每次读取后和上一次比较。题材按标题里的关键词自动划分。',
  },
  en: {
    lead: (d, w, o) => `The sites we watch published <strong>${d}</strong> articles today and ${w} in the last 7 days. We published ${o} in the last 7 days.`, hot: l => ` Their most covered topics in the last 7 days: ${l}.`,
    today: 'Today', yesterday: 'Yesterday', week: 'Last 7 days', site: 'Site', topicsCol: 'Main topics, last 7 days', otherCol: 'Other moves, last 7 days', us: 'Us', count: n => `${n}`, day: '',
    failed: (d, why) => `The last check could not read this site (${why}). The data below is from ${d}.`, undated: n => `${n} more articles have no publication date yet, so the numbers may still grow.`, since: d => `Recorded since ${d}.`,
    overlap: (n, c) => `Covers the same ground as ${n} of our articles${c ? `, cited by AI for ${c}` : ''}`, chart: 'Articles per day, last 14 days', topics: 'Topics, last 7 days', them: 'Them', usShort: 'Us', same: n => `Same topic as our “${n}”`, writing: 'Writing, last 7 days', watched: 'Page changes', pageNames: { home: 'Home page', homeMenu: 'Home page menu', pricing: 'Pricing page', robots: 'Crawler rules', llms: 'llms.txt' }, unchanged: 'No change', changedOn: d => `Changed ${d}`, comparing: d => `Compared since ${d}, each check against the one before.`, noArticles: 'No new articles in the last 7 days.',
    words: n => `about ${n} words each`, faq: n => `${n}% with an FAQ`, claimed: d => `dated ${d} on the page`, early: (n, k) => `Written ahead and released on a schedule: ${n} articles in the last 14 days, dated ${k} days before they went online on average.`, tables: n => `${n}% with a table`, was: s => `Before: ${s}`, sep: ', ', list: ', ',
    log: 'Activity', older: (n, d) => `Show ${n} earlier days, back to ${d}`, newer: 'Hide earlier activity', more: n => `Show ${n} more`, morePages: n => `Show ${n} more`, less: 'Show fewer', none: 'No activity in the last 14 days.', dayNew: n => `${n} new`, dayUpdated: n => `${n} updated`,
    kinds: { published: 'New article', updated: 'Updated', removed: 'Removed', pages: 'New pages', home: 'Home page', pricing: 'Pricing page', robots: 'Crawler rules', llms: 'llms.txt' },
    tagged: (t, n) => `${n} articles in “${t}”`, updatedN: n => `Updated ${n} older articles`, markedN: n => `${n} older articles marked as updated`, removedN: n => `Removed ${n} articles`, unseen: 'We have no earlier version to compare with, so what changed is not known.', moved: 'Moved to a new address', pagesN: (n, s) => `${n} new pages in ${s}`, newSection: 'New section', root: 'the top level', after: d => `appeared after ${d}`,
    fields: { title: 'Title', h1: 'Main heading', headings: 'Section headings', menu: 'Menu', prices: 'Prices', words: 'Words', faq: 'FAQ', tables: 'Tables', lines: 'Content' }, added: 'Added', removed: 'Removed', yes: 'yes', no: 'no',
    empty: 'Nothing has been read yet. The sites are read every six hours.', off: 'Automatic reading is turned off, so there is no data yet.', other: 'Other',
    topicNames: { chatgpt: 'ChatGPT and AI assistants', protocol: 'Protocols and standards', mcp: 'MCP and APIs', visibility: 'Search and AI visibility', ctv: 'CTV and video', retail: 'Retail media', programmatic: 'Programmatic', meta: 'Meta ads', google: 'Google ads', social: 'Social and creators', agent: 'AI and agents', privacy: 'Regulation and privacy', measure: 'Measurement', creative: 'Creative', audio: 'Podcasts and audio', gaming: 'Gaming', outdoor: 'Out of home', mobile: 'Apps and mobile', business: 'Companies and market', glossary: 'Glossary', other: 'Other' },
    note: 'Dates are in Beijing time; some sites list a date without a time, so articles from before we started recording can be a day off. New and updated articles come from each site’s public page list and article pages; home pages, pricing pages and crawler rules are compared with the previous check. Topics are assigned from keywords in the title.',
  },
};
const PER_DAY = 8, OPEN_DAYS = 3, WEEK = 7;
const opened = new Set();

export function rivalSites({ data: D, overlap, sameTopic, lang, esc, link, draw }) {
  const t = T[lang], days = D.days, today = D.today, week = new Set(days.slice(-WEEK)), yesterday = days[days.length - 2];
  const md = d => d.slice(5), stamp = v => new Date(v).toLocaleString('sv-SE', { timeZone: 'Asia/Shanghai' }).slice(5, 16);
  const dayOf = v => new Date(v).toLocaleDateString('sv-SE', { timeZone: 'Asia/Shanghai' });
  const path = u => { const p = new URL(u).pathname; try { return decodeURIComponent(p); } catch { return p; } };        // a bare % in an address is not an escape
  const weekday = d => new Date(d + 'T12:00:00Z').toLocaleDateString(lang === 'en' ? 'en-US' : 'zh-CN', { weekday: 'short', timeZone: 'UTC' });
  const on = (list, d) => list.filter(a => a.day === d).length, inWeek = list => list.filter(a => week.has(a.day));
  const topicsOf = list => Object.entries(list.reduce((c, a) => ({ ...c, [a.topic]: (c[a.topic] || 0) + 1 }), {})).sort((a, b) => (a[0] === 'other') - (b[0] === 'other') || b[1] - a[1]);
  const mainTopics = (list, n) => topicsOf(list).filter(([k]) => k !== 'other').slice(0, n).map(([k]) => t.topicNames[k]).join(t.list);
  const toggle = (key, label, close = t.less) => `<button type="button" class="link-btn" data-open="${esc(key)}" aria-expanded="${opened.has(key)}">${esc(opened.has(key) ? close : label)}</button>`;
  const badge = (kind, label = t.kinds[kind]) => `<span class="move move-${kind}">${esc(label)}</span>`;

  // ---------- summary table ----------
  const otherMoves = s => {
    const n = {}; for (const c of s.changes) if (week.has(c.day)) { const k = c.data.unseen ? 'marked' : c.kind; n[k] = (n[k] || 0) + 1; }
    const pages = s.pages.filter(g => week.has(g.day)).reduce((a, g) => a + g.count, 0);
    return [n.updated && t.updatedN(n.updated), n.marked && t.markedN(n.marked), n.removed && t.removedN(n.removed), pages && `${t.kinds.pages} ${pages}`, ...['home', 'pricing', 'robots', 'llms'].filter(k => n[k]).map(k => t.kinds[k])].filter(Boolean).join(t.sep);
  };
  const summaryRow = (name, list, moves) => `<tr><td>${name}</td><td class="num"><strong>${on(list, today)}</strong></td><td class="num">${on(list, yesterday)}</td><td class="num">${inWeek(list).length}</td><td>${esc(mainTopics(inWeek(list), 3))}</td><td>${esc(moves)}</td></tr>`;
  const summary = () => `<div class="panel table-wrap perf-table rival-summary"><table><thead><tr>${[t.site, t.today, t.yesterday, t.week, t.topicsCol, t.otherCol].map((h, i) => `<th${i > 0 && i < 4 ? ' class="num"' : ''}>${esc(h)}</th>`).join('')}</tr></thead><tbody>${D.sites.map(s => summaryRow(`<button type="button" class="link-btn" data-jump="${esc(s.domain)}">${esc(s.domain)}</button>`, s.articles, otherMoves(s))).join('')}${summaryRow(`<strong>${esc(t.us)}</strong>`, D.ours, '')}</tbody></table></div>`;

  // ---------- one site ----------
  const chart = list => {
    const shown = days, values = shown.map(d => on(list, d)), top = Math.max(...values, 1), peak = values.indexOf(Math.max(...values));
    return `<div class="rival-chart" role="img" aria-label="${esc(shown.map((d, i) => `${md(d)} ${t.count(values[i])}`).join(t.list))}">${shown.map((d, i) => `<div class="rival-bar" title="${esc(`${md(d)} ${weekday(d)}　${t.count(values[i])}`)}"><span class="value">${i === peak || d === today ? values[i] : ''}</span><i style="height:${values[i] ? Math.max(3, values[i] / top * 72) : 0}px"></i></div>`).join('')}</div><div class="rival-axis"><span>${esc(md(shown[0]))}</span><span>${esc(md(shown[shown.length - 1]))}</span></div>`;
  };
  const ourTopics = Object.fromEntries(topicsOf(inWeek(D.ours))), near = topicsOf(D.ours).map(([k]) => k).filter(k => k !== 'other');
  const topicBars = list => {
    const rows = topicsOf(list), top = Math.max(...rows.map(r => r[1]));
    return `<table class="rival-topics"><thead><tr><th></th><th></th><th>${esc(t.them)}</th><th>${esc(t.usShort)}</th></tr></thead><tbody>${rows.slice(0, 8).map(([k, n]) => `<tr><td>${esc(t.topicNames[k])}</td><td><i style="width:${n / top * 100}%"></i></td><td><b>${n}</b></td><td>${ourTopics[k] || 0}</td></tr>`).join('')}</tbody></table>`;
  };
  const traits = w => [t.words(w.words.toLocaleString('en-US')), t.faq(w.faq), t.tables(w.tables)].join(t.sep);
  const capital = x => x[0].toUpperCase() + x.slice(1);
  const value = (field, v) => (typeof v === 'boolean' ? (v ? t.yes : t.no) : String(v || '—'));
  const difference = data => Object.entries(t.fields).filter(([k]) => data[k]).map(([k, label]) => {
    const d = data[k], part = (name, list) => (list?.length ? `<div><span class="muted">${esc(name)}</span> ${list.map(x => `<q>${esc(x)}</q>`).join(' ')}</div>` : '');
    return `<div class="rival-diff"><strong>${esc(label)}</strong>${'before' in d ? `<div>${esc(value(k, d.before))} → ${esc(value(k, d.after))}</div>` : part(t.added, d.added) + part(t.removed, d.removed)}</div>`;
  }).join('');
  const listed = (key, list, item, limit, more = t.more) => `<ul class="rival-list">${(opened.has(key) ? list : list.slice(0, limit)).map(item).join('')}</ul>${list.length > limit ? toggle(key, more(list.length - limit)) : ''}`;
  const row = (label, body) => `<div class="rival-move">${label}<div>${body}</div></div>`;

  const article = a => {
    const same = sameTopic[a.url.replace(/\/$/, '')], extra = [a.claimed && esc(t.claimed(md(a.claimed))), same && `<a href="#performance/${esc(same.slug)}">${esc(t.same(same.title))}</a>`].filter(Boolean);
    return row(`<span class="rival-topic">${esc(t.topicNames[a.topic])}</span>`, link(a.url, a.title) + (extra.length ? `<br><small class="muted">${extra.join(' · ')}</small>` : ''));
  };
  const published = (s, d, list) => {
    // Topics we also write about come first. A glossary can add dozens of one-word entries a day, so it takes one line.
    const place = a => { const i = near.indexOf(a.topic); return i < 0 ? near.length : i; }, terms = list.filter(a => a.topic === 'glossary');
    const rest = list.filter(a => a.topic !== 'glossary').sort((a, b) => !!sameTopic[b.url.replace(/\/$/, '')] - !!sameTopic[a.url.replace(/\/$/, '')] || place(a) - place(b) || b.at.localeCompare(a.at)), key = `${s.domain}:${d}:new`;
    return (opened.has(key) ? rest : rest.slice(0, PER_DAY)).map(article).join('') + (rest.length > PER_DAY ? row('<span></span>', toggle(key, t.more(rest.length - PER_DAY))) : '') +
      (terms.length ? row(`<span class="rival-topic">${esc(t.topicNames.glossary)}</span>`, `<strong>${esc(t.tagged(terms[0].tag, terms.length))}</strong><br>${(opened.has(key + ':terms') ? terms : terms.slice(0, 6)).map(a => link(a.url, a.title)).join(t.list)}${terms.length > 6 ? ' ' + toggle(key + ':terms', t.more(terms.length - 6)) : ''}`) : '');
  };
  const changed = (s, d, list) => ['updated', 'removed', 'home', 'pricing', 'robots', 'llms'].map(kind => {
    const own = list.filter(c => c.kind === kind); if (!own.length) return '';
    const after = c => (c.data.after ? `<small class="muted">${esc(t.after(md(dayOf(c.data.after))))}</small>` : '');
    if (kind === 'removed') return `<div class="rival-move">${badge(kind)}<div>${listed(`${s.domain}:${d}:${kind}`, own, c => `<li>${esc(c.title || c.url)} ${c.data.moved_to ? link(c.data.moved_to, t.moved) : ''} ${after(c)}</li>`, 4)}</div></div>`;
    if (kind !== 'updated') return own.map((c, i) => `<div class="rival-move">${badge(kind)}<div>${link(c.url, c.url.replace(/^https?:\/\/(www\.)?/, ''))} ${after(c)}${difference(c.data)}</div></div>`).join('');
    const seen = own.filter(c => !c.data.unseen), unseen = own.filter(c => c.data.unseen), key = `${s.domain}:${d}:updated`;
    return (seen.length ? `<div class="rival-move">${badge(kind)}<div>${listed(key, seen, c => `<li>${link(c.url, c.title)}${difference(c.data)}</li>`, 4)}</div></div>` : '') +
      (unseen.length ? `<div class="rival-move">${badge(kind)}<div><strong>${esc(t.markedN(unseen.length))}</strong> <small class="muted">${esc(t.unseen)}</small><br>${listed(key + ':unseen', unseen, c => `<li>${link(c.url, c.title)}</li>`, 2)}</div></div>` : '');
  }).join('');
  const pages = (s, d) => s.pages.filter(g => g.day === d).map(g => `<div class="rival-move">${badge('pages', g.new_section ? t.newSection : t.kinds.pages)}<div><strong>${esc(t.pagesN(g.count, g.section ? `/${g.section}` : t.root))}</strong> ${g.after ? `<small class="muted">${esc(t.after(md(dayOf(g.after))))}</small>` : ''}<br>${listed(`${s.domain}:${g.at}:${g.section}`, g.urls, u => `<li>${link(u, path(u))}</li>`, 3, t.morePages)}</div></div>`).join('');

  const feed = s => {
    const byDay = [...days].reverse().map(d => [d, s.articles.filter(a => a.day === d), s.changes.filter(c => c.day === d)]).filter(([d, a, c]) => a.length || c.length || s.pages.some(g => g.day === d));
    const recent = byDay.slice(0, OPEN_DAYS), older = byDay.slice(OPEN_DAYS), key = `${s.domain}:older`;
    const block = ([d, a, c]) => { const n = c.filter(x => x.kind === 'updated').length; return `<section class="rival-day"><h4>${esc(d === today ? t.today : d === yesterday ? t.yesterday : md(d))} <small>${esc((d === today || d === yesterday ? md(d) + ' ' : '') + weekday(d))}</small><span>${esc([a.length && t.dayNew(a.length), n && t.dayUpdated(n)].filter(Boolean).join(t.sep))}</span></h4>${published(s, d, a)}${changed(s, d, c)}${pages(s, d)}</section>`; };
    return `${recent.length ? recent.map(block).join('') : `<p class="muted">${esc(t.none)}</p>`}${opened.has(key) ? older.map(block).join('') : ''}${older.length ? toggle(key, t.older(older.length, md(older[older.length - 1][0])), t.newer) : ''}`;
  };
  const watched = s => {
    const since = s.watched.map(w => w.since).filter(Boolean).sort()[0];
    return s.watched.length ? `<h3>${esc(t.watched)}</h3><dl class="rival-watched">${s.watched.map(w => `<div><dt>${link(w.url, t.pageNames[w.key === 'home' && s.media ? 'homeMenu' : w.key])}</dt><dd${w.changed ? '' : ' class="muted"'}>${esc(w.changed ? t.changedOn(md(dayOf(w.changed))) : t.unchanged)}</dd></div>`).join('')}</dl>${since ? `<p class="muted rival-small">${esc(t.comparing(md(dayOf(since))))}</p>` : ''}` : '';
  };
  const site = s => {
    const recent = inWeek(s.articles), o = overlap[s.domain], w = s.writing;
    const held = s.articles.filter(a => a.claimed), lead = held.length && Math.round(held.reduce((n, a) => n + (Date.parse(a.day) - Date.parse(a.claimed)) / 864e5, 0) / held.length);
    const notes = [s.error && t.failed(s.checked_at ? stamp(s.checked_at) : '—', s.error), s.undated && t.undated(s.undated)].filter(Boolean);
    return `<section class="panel rival" id="rival-${esc(s.domain)}"><header><div><h2>${link('https://' + s.domain, s.domain)}</h2><p class="muted">${esc(s.about[lang === 'en' ? 1 : 0])}</p></div>${o ? `<button type="button" class="tab-btn" data-tab="articles">${esc(t.overlap(o.seen, o.cited))}</button>` : ''}</header>${notes.length ? `<p class="rival-note">${esc(notes.join(' '))}</p>` : ''}
      <div class="rival-body"><aside><dl class="rival-figures">${[[t.today, on(s.articles, today)], [t.yesterday, on(s.articles, yesterday)], [t.week, recent.length]].map(([k, n]) => `<div><dt>${esc(k)}</dt><dd>${n}</dd></div>`).join('')}</dl>
        <h3>${esc(t.chart)}</h3>${chart(s.articles)}
        <h3>${esc(t.topics)}</h3>${recent.length ? topicBars(recent) : `<p class="muted">${esc(t.noArticles)}</p>`}
        ${w.now || held.length >= 5 ? `<h3>${esc(t.writing)}</h3>` : ''}${held.length >= 5 ? `<p>${esc(t.early(held.length, lead))}</p>` : ''}${w.now ? `<p>${esc(capital(traits(w.now)))}${w.before ? `<br><span class="muted">${esc(t.was(traits(w.before)))}</span>` : ''}</p>` : ''}
        ${watched(s)}</aside>
      <div class="rival-log"><h3>${esc(t.log)}</h3>${feed(s)}</div></div></section>`;
  };

  if (!D.sites.length) return { html: `<div class="empty">${esc(D.enabled ? t.empty : t.off)}</div>`, wire() {} };
  const all = D.sites.flatMap(s => s.articles), hot = mainTopics(inWeek(all).filter(a => a.topic !== 'glossary'), 3);
  return {
    html: `<p class="perf-lead">${t.lead(on(all, today), inWeek(all).length, inWeek(D.ours).length)}${hot ? esc(t.hot(hot)) : ''}</p>${summary()}${D.sites.map(site).join('')}<p class="muted rival-foot">${esc(t.note + (lang === 'en' ? ' ' : '') + t.since(md(dayOf(D.sites.map(s => s.since).sort()[0]))))}</p>`,
    wire(root) {
      root.querySelectorAll('[data-open]').forEach(b => b.onclick = () => { const k = b.dataset.open; opened.has(k) ? opened.delete(k) : opened.add(k); draw(); });
      root.querySelectorAll('[data-jump]').forEach(b => b.onclick = () => document.getElementById('rival-' + b.dataset.jump)?.scrollIntoView({ behavior: 'smooth' }));
    },
  };
}
