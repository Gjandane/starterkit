import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, rm, mkdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { book, seed } from './book.js';

test('independent copies, exact writes, failed write and reset', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'book-'));
  t.after(() => rm(dir, {recursive:true, force:true}));
  const copies = ['slow','fixed'].map(mode => book(join(dir, mode), mode, 0));
  const expected = structuredClone(seed);
  expected[7].phone = '202-555-0199';
  for (const [i, copy] of copies.entries()) {
    await copy.reset();
    assert.deepEqual(await copy.read(), seed);
    const result = await copy.save(8, expected[7].phone);
    assert.equal(result.failures, 0);
    assert.deepEqual(result.written, i ? [8] : seed.map(c => c.id));
    assert.deepEqual(await copy.read(), expected);
  }
  await copies[0].reset();
  assert.deepEqual(await copies[0].read(), seed);
  await mkdir(join(dir, 'fixed', '8.json.tmp'));
  const failed = await copies[1].save(8, '123');
  assert.equal(failed.failures, 1);
  assert.deepEqual(failed.written, []);
  assert.deepEqual(await copies[1].read(), expected);
});
