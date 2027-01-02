// Electron 45 reports the native X11 aliases alongside text/plain.
// Refuse unknown formats and additional items before replacing any data.
const textAliases = new Set(
  ['STRING', 'TEXT', 'UTF8_STRING', 'text/plain;charset=utf-8']
    .map(name => `electron application/osclipboard;format="${name}"`)
);

async function textSnapshot(clipboard) {
  const items = await clipboard.read();
  const formats = items[0]?.types ?? [];
  const plain = format => format === 'text/plain' || (process.platform === 'linux' && textAliases.has(format));
  if (items.length > 1 || (formats.length && !formats.includes('text/plain')) || !formats.every(plain)) {
    throw new Error('Fixture only preserves plain-text clipboards');
  }
  return { text: formats.length ? await clipboard.readText() : '', empty: !formats.length };
}

module.exports = { textSnapshot };
