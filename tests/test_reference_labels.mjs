import test from 'node:test';
import assert from 'node:assert/strict';
import { referenceLabels } from '../app/static/reference-labels.js';

const adcp = { title: 'Release Notes', source_name: 'AdCP 官方版本记录',
  url: 'https://raw.githubusercontent.com/adcontextprotocol/adcp/main/docs/reference/release-notes.mdx' };

test('the cited AdCP document and its source each use the selected language', () => {
  assert.deepEqual(referenceLabels(adcp, 'en'), { title: 'Release Notes', source: 'AdCP Official Release Notes' });
  assert.deepEqual(referenceLabels(adcp, 'zh'), { title: 'Release Notes', source: 'AdCP 官方版本记录' });
});

test('unknown Chinese source labels use the cited host, and English publisher names stay intact', () => {
  const signal = { title: '新版说明', source_name: '研究资料目录', url: 'https://www.example.org/news' };
  assert.deepEqual(referenceLabels(signal, 'en'), { title: 'example.org', source: 'example.org' });
  assert.deepEqual(referenceLabels({ ...signal, source_name: 'IAB Tech Lab', title_en: 'New guide' }, 'en'),
    { title: 'New guide', source: 'IAB Tech Lab' });
  assert.deepEqual(referenceLabels(signal, 'zh'), { title: '新版说明', source: '研究资料目录' });
});

test('keeps an existing English original title ahead of an alternate English title', () => {
  assert.deepEqual(referenceLabels({ ...adcp, title_en: 'Alternate label' }, 'en'),
    { title: 'Release Notes', source: 'AdCP Official Release Notes' });
});
