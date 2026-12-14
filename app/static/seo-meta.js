// Head/footer metadata helpers for the public blog. They take the document as an argument so they can be tested without a browser.
const DESCRIPTION_TAGS = 'meta[name="description"], meta[property="og:description"], meta[name="twitter:description"]';
const TITLE_TAGS = 'meta[property="og:title"], meta[name="twitter:title"]';
const ARTICLE_TIME_TAGS = 'meta[property="article:published_time"], meta[property="article:modified_time"]';

export function applyMeta(doc, title, description) {
  doc.title = title;
  for (const tag of doc.querySelectorAll(DESCRIPTION_TAGS)) tag.content = description;
  for (const tag of doc.querySelectorAll(TITLE_TAGS)) tag.content = title;
}

// Page-specific titles and descriptions come from the server (the #edition-meta JSON), so script-rendered
// views show exactly what the first HTML response carried.
export function listingMeta(editionMeta, lang, section, brand, sectionLabel) {
  const edition = editionMeta[lang];
  if (!section) return { title: edition.home_title, description: edition.home_description };
  return { title: `${sectionLabel} · ${brand}`, description: edition.section_descriptions[section] };
}

// article:published_time / article:modified_time belong to one article: drop the previous page's, copy the new page's (if any).
export function syncArticleTimes(doc, page) {
  doc.head.querySelectorAll(ARTICLE_TIME_TAGS).forEach(tag => tag.remove());
  if (!page) return;
  for (const tag of page.head.querySelectorAll(ARTICLE_TIME_TAGS)) doc.head.append(tag.cloneNode(true));
}

export function syncAboutLink(link, editionMeta, lang) {
  if (!link) return;
  link.textContent = editionMeta[lang].about_nav;
  link.href = `/about?lang=${lang}`;
}
