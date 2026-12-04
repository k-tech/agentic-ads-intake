import test from 'node:test';
import assert from 'node:assert/strict';
import { createTracker, createPublicAnalytics, pageLocation, sourceLocation } from '../app/static/analytics.js';

const origin = 'https://agentic-ads.techmob.net';
function fixture() {
  const events = [];
  const tracker = createTracker(event => events.push(event), 'https://search.example/results?q=private');
  const view = (slug, language = 'zh', query = '') => tracker.pageView({
    href: `${origin}${slug ? '/post/' + slug : '/'}?${query}`,
    title: slug || 'Home', language, articleId: slug ? `id-${slug}` : '', pageType: slug ? 'article' : 'home',
  });
  return { tracker, events, view };
}

test('A → B → source is two pageviews and one click with correct attribution', () => {
  const { tracker, events, view } = fixture();
  view('a', 'zh', 'utm_source=internal&utm_medium=qa&utm_campaign=ai3102_setup');
  tracker.beginNavigation();
  view('b');
  tracker.sourceClick({ href: 'https://iab.com/report.pdf?token=secret#part', sourceId: 'ref-1', position: 'references' });
  assert.deepEqual(events.map(e => e.event), ['aa_page_view', 'aa_page_view', 'aa_source_click']);
  assert.match(events[0].page_location, /utm_source=internal/);
  assert.equal(events[0].page_referrer, 'https://search.example/results');
  assert.equal(events[1].page_referrer, events[0].page_location);
  assert.equal(events[2].article_id, 'id-b');
  assert.equal(events[2].link_url, 'https://iab.com/report.pdf');
});

test('rerender/anchor/query noise deduplicate, but language and back navigation count', () => {
  const { tracker, events, view } = fixture();
  view('a');
  view('a', 'zh', 'lang=zh#refs');
  view('a', 'zh', 'gtm_debug=1');
  assert.equal(events.length, 1);
  view('a', 'en');
  view('b', 'en');
  view('a', 'en');
  assert.equal(events.length, 4);
  assert.equal(events[1].content_language, 'en');
});

test('pending/failed navigation cannot report a source click for the previous article', () => {
  const { tracker, events, view } = fixture();
  view('a');
  tracker.beginNavigation();
  tracker.sourceClick({ href: 'https://iab.com/', position: 'body', sourceId: 'body-1' });
  assert.equal(events.length, 1);
  view('b');
  tracker.sourceClick({ href: 'javascript:alert(1)', position: 'body' });
  assert.equal(events.length, 2);
});

test('home/archive views clear article and source context', () => {
  const { tracker, events, view } = fixture();
  view('a');
  tracker.sourceClick({ href: 'https://iab.com/', sourceId: 'x', position: 'body' });
  view('');
  assert.equal(events[2].article_id, '');
  assert.equal(events[2].source_id, '');
  assert.equal(events[2].link_url, '');
  tracker.sourceClick({ href: 'https://iab.com/', position: 'body' });
  assert.equal(events.length, 3);
});

test('each full page load is a new visit and preserves campaign parameters', () => {
  const first = fixture();
  const refreshed = fixture();
  first.view('a'); refreshed.view('a');
  assert.equal(first.events.length + refreshed.events.length, 2);
  const url = pageLocation(`${origin}/post/a?utm_campaign=test&email=private&lang=zh#refs`, 'en');
  assert.match(url, /utm_campaign=test/);
  assert.match(url, /lang=en/);
  assert.doesNotMatch(url, /email|private|refs/);
  assert.equal(sourceLocation('https://x.example/' + 'x'.repeat(200)).link_url.length, 100);
  assert.equal(sourceLocation('https://name:password@x.example/'), null);
});

test('loader is opt-in, origin-bound, and absent on admin pages', () => {
  const scripts = [];
  const win = { location: { origin, pathname: '/' } };
  const meta = { dataset: { gtmContainerId: '', publicOrigin: origin } };
  const doc = { querySelector: () => meta, createElement: () => ({}), head: { appendChild: s => scripts.push(s) }, referrer: '' };
  createPublicAnalytics(win, doc);
  assert.equal(scripts.length, 0);
  meta.dataset.gtmContainerId = 'GTM-TVFLK72R';
  win.location.origin = 'http://localhost:8000';
  createPublicAnalytics(win, doc);
  assert.equal(scripts.length, 0);
  win.location.origin = origin; win.location.pathname = '/admin';
  createPublicAnalytics(win, doc);
  assert.equal(scripts.length, 0);
  win.location.pathname = '/';
  createPublicAnalytics(win, doc);
  assert.equal(scripts.length, 1);
  assert.equal(scripts[0].src, 'https://www.googletagmanager.com/gtm.js?id=GTM-TVFLK72R');
  assert.equal(win.dataLayer[0][0], 'set');
  assert.equal(win.dataLayer[0][2], false);
});

test('a broken analytics sink never prevents rendering', () => {
  const tracker = createTracker(() => { throw new Error('blocked'); });
  assert.doesNotThrow(() => tracker.pageView({ href: origin, language: 'zh', title: 'Home' }));
});
