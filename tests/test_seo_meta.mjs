import test from 'node:test';
import assert from 'node:assert/strict';
import { applyMeta, listingMeta, syncArticleTimes, syncAboutLink } from '../app/static/seo-meta.js';
import { createTracker, createPublicAnalytics } from '../app/static/analytics.js';

// A very small stand-in for the parts of the DOM these helpers touch: elements matched by exact selector text.
const tag = (selector, props = {}) => ({ selector, remove() { this.removed = true; }, cloneNode() { return { ...this }; }, ...props });
function head(...tags) {
  const live = () => tags.filter(t => !t.removed);
  return {
    querySelectorAll: selector => live().filter(t => selector.split(',').map(s => s.trim()).includes(t.selector)),
    append: t => { tags.push(t); },
    all: live,
  };
}

const editionMeta = {
  zh: { home_title: '首页标题', home_description: '首页描述', about_nav: '关于', section_descriptions: { research: '研究描述', daily: '简报描述', all: '全部描述' } },
  en: { home_title: 'Home title', home_description: 'Home description', about_nav: 'About', section_descriptions: { research: 'Research text', daily: 'Daily text', all: 'All text' } },
};

test('listing views reuse the server title and description instead of the generic lede', () => {
  assert.deepEqual(listingMeta(editionMeta, 'en', null), { title: 'Home title', description: 'Home description' });
  assert.deepEqual(listingMeta(editionMeta, 'zh', 'daily', '智能体广告洞察', '每日简报'),
    { title: '每日简报 · 智能体广告洞察', description: '简报描述' });
  const doc = {
    title: '',
    head: head(),
    querySelectorAll(selector) {
      const wanted = selector.split(',').map(s => s.trim());
      return metas.filter(m => wanted.includes(m.selector));
    },
  };
  const metas = [tag('meta[name="description"]'), tag('meta[property="og:description"]'), tag('meta[name="twitter:description"]'),
    tag('meta[property="og:title"]'), tag('meta[name="twitter:title"]')];
  const { title, description } = listingMeta(editionMeta, 'en', 'research', 'Agentic Ads Insights', 'Deep dives');
  applyMeta(doc, title, description);
  assert.equal(doc.title, 'Deep dives · Agentic Ads Insights');
  assert.deepEqual(metas.map(m => m.content), ['Research text', 'Research text', 'Research text',
    'Deep dives · Agentic Ads Insights', 'Deep dives · Agentic Ads Insights']);
});

test('article times follow the article: A -> B -> home never shows another page\'s dates', () => {
  const published = '[property="article:published_time"]';
  const modified = '[property="article:modified_time"]';
  const t = (kind, content) => tag(`meta${kind === 'p' ? published : modified}`, { content });
  const doc = { head: head(t('p', 'A-pub'), t('m', 'A-mod')) };
  const pageB = { head: head(t('p', 'B-pub'), t('m', 'B-mod')) };
  const values = () => doc.head.all().map(x => x.content);
  syncArticleTimes(doc, pageB);
  assert.deepEqual(values(), ['B-pub', 'B-mod']);
  syncArticleTimes(doc, undefined); // back to the home page
  assert.deepEqual(values(), []);
  const bare = { head: head() };
  syncArticleTimes(doc, bare); // a page without article times adds none
  assert.deepEqual(values(), []);
  syncArticleTimes(doc, pageB); // home -> article: tags that did not exist are added
  assert.deepEqual(values(), ['B-pub', 'B-mod']);
});

test('footer About link text and href follow the language', () => {
  const link = { textContent: 'About', href: '/about?lang=en' };
  syncAboutLink(link, editionMeta, 'zh');
  assert.deepEqual([link.textContent, link.href], ['关于', '/about?lang=zh']);
  syncAboutLink(link, editionMeta, 'en');
  assert.deepEqual([link.textContent, link.href], ['About', '/about?lang=en']);
  assert.doesNotThrow(() => syncAboutLink(null, editionMeta, 'en'));
});

const origin = 'https://agentic-ads.techmob.net';

test('/about reports a page view through the shared tracker, and only on the production origin with GTM configured', () => {
  const events = [];
  const tracker = createTracker(event => events.push(event));
  tracker.pageView({ href: `${origin}/about?lang=zh&email=private`, title: '关于', language: 'zh', pageType: 'about' });
  assert.equal(events.length, 1);
  assert.equal(events[0].page_type, 'about');
  assert.equal(events[0].page_location, `${origin}/about?lang=zh`);

  const scripts = [];
  const meta = { dataset: { gtmContainerId: 'GTM-TVFLK72R', publicOrigin: origin } };
  const doc = { querySelector: () => meta, createElement: () => ({}), head: { appendChild: s => scripts.push(s) }, referrer: '' };
  createPublicAnalytics({ location: { origin, pathname: '/about' } }, doc);
  assert.equal(scripts.length, 1);
  createPublicAnalytics({ location: { origin: 'http://localhost:8000', pathname: '/about' } }, doc);
  assert.equal(scripts.length, 1); // wrong origin
  meta.dataset.gtmContainerId = '';
  createPublicAnalytics({ location: { origin, pathname: '/about' } }, doc);
  assert.equal(scripts.length, 1); // GTM switch off
  meta.dataset.gtmContainerId = 'GTM-TVFLK72R';
  createPublicAnalytics({ location: { origin, pathname: '/admin' } }, doc);
  assert.equal(scripts.length, 1); // admin stays excluded
});
