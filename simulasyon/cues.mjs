// Sahnelerdeki olay zamanlarını ses mikseri için dışa aktarır (ses/olaylar.json)
import { start, ROOT } from './server.mjs'; import fs from 'node:fs'; import { CUE, SPAN, TOTAL } from './src/cue.js';
const S = await start(async () => {}); await S.pg.evaluate(() => film.init(480, 270)); const ev = {}; for (const id of ['kup', 'oda']) ev[id] = await S.pg.evaluate(async id => (await film.load(id)).cues, id); await S.stop();
fs.writeFileSync(ROOT + '/ses/olaylar.json', JSON.stringify({ TOTAL, SPAN, CUE: Object.fromEntries(Object.entries(CUE).map(([k, c]) => [k, { start: c.start, end: c.end }])), ...ev }, (k, v) => typeof v === 'number' ? +v.toFixed(3) : v)); console.log('ses/olaylar.json');
