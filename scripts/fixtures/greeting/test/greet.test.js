const { test } = require('node:test');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const path = require('node:path');

function run(...args) {
  return spawnSync(process.execPath, [path.join(__dirname, '..', 'greet.js'), ...args], { encoding: 'utf8' });
}

test('default', () => {
  const result = run();
  assert.equal(result.status, 0);
  assert.equal(result.stdout.trim(), 'Hello, world!');
});
test('name', () => {
  const result = run('Ada', '7');
  assert.equal(result.status, 0);
  assert.equal(result.stdout.trim(), 'Hello, Ada 7!');
});
test('upper', () => {
  const result = run('Ada', '--upper');
  assert.equal(result.status, 0);
  assert.equal(result.stdout.trim(), 'HELLO, ADA!');
});
test('upper alone', () => {
  const result = run('--upper');
  assert.equal(result.status, 0);
  assert.equal(result.stdout.trim(), 'HELLO, WORLD!');
});
test('unknown option exits 1', () => {
  const result = run('--unknown');
  assert.equal(result.status, 1);
  assert.equal(result.stdout, '');
  assert.match(result.stderr, /Usage:/);
});
test('non-ASCII name exits 1', () => {
  const result = run('Jos\u00e9');
  assert.equal(result.status, 1);
  assert.equal(result.stdout, '');
  assert.match(result.stderr, /Usage:/);
});
test('long name', () => {
  const result = run('a'.repeat(5000));
  assert.equal(result.status, 0);
  assert.equal(result.stdout.length, 5009);
});
