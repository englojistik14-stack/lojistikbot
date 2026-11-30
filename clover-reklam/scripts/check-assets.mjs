// assets/ klasöründeki dosyaları kontrol eder; eksik olanlar için kod içi yer tutucu kullanılır.
import {existsSync, writeFileSync} from 'node:fs';
const has = (f) => existsSync(new URL(`../assets/${f}`, import.meta.url));
const manifest = {product: has('product.png'), logo: has('logo.png'), music: has('music.mp3')};
writeFileSync(new URL('../src/assets-manifest.json', import.meta.url), JSON.stringify(manifest, null, 2) + '\n');
console.log('[assets]', Object.entries(manifest).map(([k, v]) => `${k}: ${v ? 'var' : 'YOK (yer tutucu)'}`).join(', '));
