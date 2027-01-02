const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {tmpdir} = require('node:os');
const {spawnSync} = require('node:child_process');
const vm = require('node:vm');

test('controlled form records a delivery failure without the targets-only log', () => {
  const html = fs.readFileSync('tools/benchmark-demo/workflow.html', 'utf8');
  const nodes = new Map();
  const document = {
    querySelector(selector) {
      if (selector === '#log') return null;
      if (!nodes.has(selector)) nodes.set(selector, {style: {}});
      return nodes.get(selector);
    },
    hasFocus: () => true,
    addEventListener() {},
  };
  const window = {};
  vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],
    {window, document, performance, requestAnimationFrame() {}}, {timeout: 1000});
  window.start();
  window.fail('wrong email', 'INPUT CHECK FAILED');
  assert.equal(window.state().failure, 'wrong email');
  assert.equal(window.state().finished, true);
  window.reset('form', 'next trial');
  assert.equal(window.state().failure, null);
});

test('recorders refuse an existing evidence directory before starting a workload', t => {
  const dir = fs.mkdtempSync(path.join(tmpdir(), 'rr-evidence-'));
  t.after(() => fs.rmSync(dir, {recursive:true, force:true}));
  const file = path.join(dir, 'raw.json');
  fs.writeFileSync(file, 'archived');
  for (const [program, ...args] of [
    [process.execPath, 'scripts/benchmark-processing.cjs'],
    [process.execPath, 'tools/benchmark-demo/record.cjs', 'unused', 'unused'],
    ['python3', 'tools/rust-ecosystem-benchmark/run.py'],
  ]) {
    const result = spawnSync(program, [...args, dir], {
      env: {...process.env, BENCHMARK_JIMP: dir}, encoding: 'utf8', timeout: 5000,
    });
    assert.ifError(result.error);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /EEXIST|FileExistsError/);
    assert.deepEqual(fs.readdirSync(dir), ['raw.json']);
    assert.equal(fs.readFileSync(file, 'utf8'), 'archived');
  }
});
