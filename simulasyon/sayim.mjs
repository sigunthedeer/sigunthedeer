// Bitiş kartındaki satır sayısı: bu klasördeki kaynak dosyaların gerçek satır sayısı
import fs from 'node:fs'; import path from 'node:path'; import { ROOT } from './server.mjs';
const w = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => /node_modules|cikti/.test(e.name) ? [] : e.isDirectory() ? w(path.join(d, e.name)) : /\.(js|mjs|py)$/.test(e.name) ? [path.join(d, e.name)] : []);
const satir = w(ROOT).reduce((a, f) => a + fs.readFileSync(f, 'utf8').split('\n').filter(l => l.trim()).length, 0); fs.writeFileSync(path.join(ROOT, 'src/sayilar.json'), JSON.stringify({ satir }) + '\n'); console.log(satir);
