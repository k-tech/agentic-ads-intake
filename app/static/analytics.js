// Public-blog measurement only. Nothing is loaded until a deployment opts in.
const CAMPAIGN_KEYS = new Set([
  'utm_source', 'utm_medium', 'utm_campaign', 'utm_id', 'utm_term', 'utm_content',
  'utm_source_platform', 'utm_creative_format', 'utm_marketing_tactic',
  'gclid', 'dclid', 'gbraid', 'wbraid',
]);

function isPublicPage(path) {
  return path === '/' || path === '/about' || path === '/go/agentic-advertising/' || /^\/post\/[^/]+$/.test(path);
}

export function pageLocation(href, language) {
  const url = new URL(href);
  url.hash = '';
  for (const key of [...url.searchParams.keys()]) {
    if (!CAMPAIGN_KEYS.has(key) && key !== 'lang' && key !== 'section') url.searchParams.delete(key);
  }
  url.searchParams.set('lang', language);
  return url.href;
}

export function sourceLocation(href) {
  const url = new URL(href);
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) return null;
  // A public article + source_id identifies query-based or very long source URLs.
  // Do not send signed URL parameters, fragments or unknown query data to GA4.
  return { link_url: (url.origin + url.pathname).slice(0, 100), source_host: url.hostname.slice(0, 100) };
}

export function createTracker(emit, referrer = '') {
  let lastIdentity;
  let previousLocation = '';
  let context = null;
  const send = payload => { try { emit(payload); } catch { /* Measurement must not break reading. */ } };
  return {
    beginNavigation() { context = null; },
    pageView({ href, title, language, articleId = '', pageType = 'home' }) {
      const url = new URL(href);
      if (!isPublicPage(url.pathname)) return;
      const location = pageLocation(href, language);
      const identity = JSON.stringify([url.origin, url.pathname, url.searchParams.get('section') || '', language]);
      context = { page_location: location, page_title: title, article_id: articleId, content_language: language, page_type: pageType };
      if (identity === lastIdentity) return;
      let firstReferrer = '';
      try { const r = new URL(referrer); firstReferrer = r.origin + r.pathname; } catch { /* Direct entry. */ }
      send({ event: 'aa_page_view', ...context, page_referrer: previousLocation || firstReferrer,
        link_url: '', source_host: '', source_id: '', link_position: '' });
      previousLocation = location;
      lastIdentity = identity;
    },
    sourceClick({ href, sourceId, position }) {
      if (!context?.article_id || !['body', 'references'].includes(position)) return;
      let source;
      try { source = sourceLocation(href); } catch { return; }
      if (!source) return;
      send({ event: 'aa_source_click', ...context, ...source,
        source_id: String(sourceId || '').slice(0, 100), link_position: position });
    },
  };
}

export function createPublicAnalytics(win = window, doc = document) {
  const noTracking = { beginNavigation() {}, pageView() {}, sourceClick() {} };
  const meta = doc.querySelector('meta[name="aa-analytics"]');
  const id = meta?.dataset.gtmContainerId || '';
  if (!/^GTM-[A-Z0-9]+$/.test(id)) return noTracking;
  try {
    if (new URL(meta.dataset.publicOrigin).origin !== win.location.origin) return noTracking;
  } catch { return noTracking; }
  if (!isPublicPage(win.location.pathname)) return noTracking;

  win.dataLayer = win.dataLayer || [];
  const gtag = function () { win.dataLayer.push(arguments); };
  // Queue this before the unified container can initialize its GA4 destination.
  gtag('set', 'send_page_view', false);
  gtag('js', new Date());
  const script = doc.createElement('script');
  script.async = true;
  script.src = 'https://www.googletagmanager.com/gtm.js?id=' + id;
  doc.head.appendChild(script);
  return createTracker(event => win.dataLayer.push(event), doc.referrer);
}
