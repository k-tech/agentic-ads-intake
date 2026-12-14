// /about has no other script: it only reports its own page view through the shared, opt-in analytics loader.
import { createPublicAnalytics } from './analytics.js?v=ai3103-1';

const analytics = createPublicAnalytics();
analytics.pageView({
  href: location.href,
  title: document.title,
  language: document.documentElement.lang === 'zh-CN' ? 'zh' : 'en',
  pageType: 'about',
});
