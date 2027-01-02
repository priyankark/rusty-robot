const assert = require('node:assert/strict');
const test = require('node:test');
const { textSnapshot } = require('./clipboard.cjs');

const fixture = (...formats) => ({
  read: async () => formats.map(types => ({ types })),
  readText: async () => 'café 中文 🚀',
});

test('distinguishes empty clipboards and plain text', async () => {
  for (const c of [fixture(), fixture([])]) {
    assert.deepEqual(await textSnapshot(c), { text: '', empty: true });
  }
  const types = ['text/plain'];
  if (process.platform === 'linux') types.push('electron application/osclipboard;format="UTF8_STRING"');
  assert.deepEqual(await textSnapshot(fixture(types)), { text: 'café 中文 🚀', empty: false });
});

test('rejects mixed, unknown and multi-item clipboard contents', async () => {
  for (const c of [
    fixture(['text/plain', 'text/html']),
    fixture(['text/plain', 'electron application/osclipboard;format="private"']),
    fixture(['image/png']),
    fixture(['text/plain'], ['text/plain']),
  ]) await assert.rejects(textSnapshot(c), /only preserves plain-text/);
});
