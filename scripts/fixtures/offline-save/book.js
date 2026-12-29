import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { setTimeout as pause } from 'node:timers/promises';

const names = ['Ari', 'Bo', 'Cam', 'Dani', 'Eli', 'Fran', 'Gia', 'Hugo', 'Izzy', 'Jo'];
const families = ['Vale', 'Finch', 'Lake', 'Hill', 'Reed'];
export const seed = Array.from({ length: 50 }, (_, i) => ({
  id: i + 1,
  name: names[i % 10] + ' ' + families[Math.floor(i / 10)],
  phone: '202-555-01' + String(i).padStart(2, '0'),
  email: 'person' + (i + 1) + '@example.invalid'
}));

export function book(dir, mode, delay = 50) {
  const file = id => join(dir, id + '.json');
  const read = () => Promise.all(seed.map(async ({ id }) =>
    JSON.parse(await readFile(file(id), 'utf8'))));
  async function write(contact) {
    const path = file(contact.id);
    await writeFile(path + '.tmp', JSON.stringify(contact) + '\n', { flush: true });
    await rename(path + '.tmp', path);
  }
  async function reset() {
    await mkdir(dir, { recursive: true });
    for (const contact of seed) await write(contact);
  }
  async function save(id, phone) {
    const written = [];
    const started = performance.now();
    let failure = null;
    try {
      const contacts = await read();
      const changed = contacts.find(c => c.id === id);
      if (!changed || !/^[0-9 +()-]{1,30}$/.test(phone)) throw Error('Invalid contact or phone');
      changed.phone = phone;
      for (const contact of mode === 'slow' ? contacts : [changed]) {
        await pause(delay);
        await write(contact);
        written.push(contact.id);
      }
    } catch (error) {
      failure = error.message;
    }
    return { written, failure, failures: Number(Boolean(failure)), elapsedMs: Math.round(performance.now() - started) };
  }
  return { read, reset, save };
}
