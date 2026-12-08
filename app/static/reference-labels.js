// Display names for the Chinese labels in the bootstrap source catalog.
const englishSourceNames = new Map([
  ['AdCP 官方版本记录', 'AdCP Official Release Notes'],
  ['Meta 广告动态', 'Meta Ads News'],
  ['OpenAI 产品动态', 'OpenAI Product News'],
]);

export function referenceLabels(signal, language) {
  let host = '';
  try { host = new URL(signal.url).hostname.replace(/^www\./, ''); } catch { /* no usable source host */ }

  const name = (signal.source_name || '').trim();
  const title = (signal.title || '').trim();
  if (language !== 'en') return { source: name || host, title: title || host };

  const hasHan = /\p{Script=Han}/u;
  const source = englishSourceNames.get(name) || (hasHan.test(name) ? host : name) || host;
  const englishTitle = [title, signal.title_en].find(value => value?.trim() && !hasHan.test(value));
  return { source, title: englishTitle?.trim() || host || 'Original source' };
}
