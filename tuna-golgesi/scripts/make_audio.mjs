// TUNA'NIN GÖLGESİ — orijinal orkestral müzik + çevre/efekt sesleri (prosedürel sentez, telifsiz)
// Çıktılar: audio/music.wav, audio/sfx.wav (30.0 sn, 48 kHz, stereo, 16-bit)
import {writeFileSync} from 'node:fs';

const SR = 48000;
const DUR = 30;
const N = SR * DUR;
let seed = 1462;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;
const track = () => ({L: new Float32Array(N), R: new Float32Array(N)});
const M = track();
const S = track();

const add = (T, t, buf, gain = 1, pan = 0) => {
  const st = Math.floor(t * SR);
  const gl = gain * Math.min(1, 1 - pan), gr = gain * Math.min(1, 1 + pan);
  for (let i = 0; i < buf.length; i++) {
    const k = st + i;
    if (k >= 0 && k < N) { T.L[k] += buf[i] * gl; T.R[k] += buf[i] * gr; }
  }
};
const env = (n, a, r) => (i) => Math.min(1, i / (a * SR)) * Math.min(1, (n - i) / (r * SR));
const lp = (buf, k) => { let y = 0; for (let i = 0; i < buf.length; i++) { y += k * (buf[i] - y); buf[i] = y; } return buf; };
const hp = (buf, k) => { let y = 0; for (let i = 0; i < buf.length; i++) { y += k * (buf[i] - y); buf[i] = buf[i] - y; } return buf; };
const hz = (midi) => 440 * Math.pow(2, (midi - 69) / 12);

// Yaylı pad: dedektörlü testere dalgaları + vibrato, yavaş atak
const strings = (midis, dur, {atk = 0.9, rel = 0.8, bright = 0.06, vib = 0.004} = {}) => {
  const n = Math.floor(dur * SR); const out = new Float32Array(n); const e = env(n, atk, rel);
  for (const m of midis) for (const det of [-0.08, 0, 0.07]) {
    const f = hz(m + det); let ph = rnd() * 0.5 + 0.5;
    for (let i = 0; i < n; i++) {
      ph += (f * (1 + vib * Math.sin((2 * Math.PI * 5.2 * i) / SR + m))) / SR; ph -= Math.floor(ph);
      out[i] += (2 * ph - 1) * e(i) * 0.12;
    }
  }
  return lp(lp(out, bright), bright * 1.5);
};
// Koro benzeri "aah": sinüs yığını + formant benzeri yumuşaklık
const choir = (midis, dur) => {
  const n = Math.floor(dur * SR); const out = new Float32Array(n); const e = env(n, 1.2, 1.2);
  for (const m of midis) for (const h of [1, 2, 3, 4]) {
    const f = hz(m) * h; const amp = [0.5, 0.25, 0.18, 0.08][h - 1];
    for (let i = 0; i < n; i++) out[i] += Math.sin(2 * Math.PI * f * (i / SR) + 0.3 * Math.sin((2 * Math.PI * 4.8 * i) / SR)) * amp * e(i) * 0.12;
  }
  return out;
};
// Bakır swell
const brass = (midis, dur) => {
  const n = Math.floor(dur * SR); const out = new Float32Array(n);
  for (const m of midis) { const f = hz(m); let ph = 0;
    for (let i = 0; i < n; i++) { const t = i / n; const a = Math.pow(t, 1.6) * Math.min(1, (n - i) / (0.15 * SR));
      ph += f / SR; ph -= Math.floor(ph); out[i] += (2 * ph - 1) * a * 0.14; } }
  return lp(out, 0.09);
};
// Tok savaş davulu
const drum = (dur = 1.2, f0 = 52, bend = 70) => {
  const n = Math.floor(dur * SR); const out = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += (2 * Math.PI * (f0 + bend * Math.exp(-t * 18))) / SR;
    out[i] = (Math.sin(ph) + 0.25 * rnd() * Math.exp(-t * 40)) * Math.exp(-t * 4.5); }
  return lp(out, 0.25);
};
const pluckLow = (m, dur) => { // çello ostinato (marcato)
  const n = Math.floor(dur * SR); const out = new Float32Array(n); const f = hz(m); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += f / SR; ph -= Math.floor(ph);
    out[i] = (2 * ph - 1) * Math.exp(-t * 5) * Math.min(1, t * 80) * 0.5; }
  return lp(out, 0.08);
};
const noise = (dur, k = 0.2) => lp(new Float32Array(Math.floor(dur * SR)).map(() => rnd()), k);
const shape = (buf, fn) => { for (let i = 0; i < buf.length; i++) buf[i] *= fn(i / SR, i); return buf; };

/* ================= MÜZİK ================= */
// Re minör: D3=50 F3=53 A3=57
add(M, 0.0, strings([38, 50, 57], 5.4, {atk: 2.0}), 0.55);
add(M, 5.0, strings([38, 50, 53, 57], 2.8), 0.6);
add(M, 7.6, strings([34, 46, 50, 53], 2.8), 0.6);
add(M, 10.0, strings([31, 43, 50, 55], 2.6, {bright: 0.05}), 0.65);
add(M, 12.5, strings([33, 45, 49, 52, 57], 2.8, {bright: 0.05}), 0.65);
add(M, 15.0, strings([38, 50, 57, 62], 5.3, {atk: 1.2, bright: 0.07}), 0.5);
for (let t = 15.0, k = 0; t < 20.0; t += 0.25, k++) add(M, t, pluckLow(k % 4 === 3 ? 39 : 38, 0.3), 0.7 + k * 0.012);
add(M, 20.0, strings([34, 46, 50, 53, 58], 1.8, {bright: 0.08}), 0.7);
add(M, 21.6, strings([36, 48, 52, 55, 60], 1.8, {bright: 0.09}), 0.8);
add(M, 23.2, strings([38, 50, 53, 57, 62], 2.0, {bright: 0.1}), 0.95);
add(M, 20.0, brass([46, 50], 1.8), 0.5);
add(M, 21.6, brass([48, 52], 1.8), 0.6);
add(M, 23.2, brass([50, 53, 57], 2.0), 0.75);
for (let t = 20.0, k = 0; t < 25.0; t += 0.25, k++) add(M, t, drum(0.6, 70, 60), 0.25 + (k / 20) * 0.5, k % 2 ? 0.3 : -0.3);
// Final: Fa majör → Re majör (pikardi) — başlıkta aydınlık kapanış
add(M, 25.0, strings([41, 53, 57, 60], 3.1, {atk: 0.5, bright: 0.09}), 0.8);
add(M, 25.0, choir([57, 60, 65], 3.1), 0.7);
add(M, 28.0, strings([38, 50, 54, 57, 62], 2.0, {atk: 0.15, rel: 1.2, bright: 0.1}), 0.95);
add(M, 28.0, choir([54, 57, 62], 2.0), 0.8);
add(M, 28.0, brass([50, 54, 57], 1.0), 0.6);
// Davullar: S1 uzakta, sahne açılışlarında vurgu, finalde büyük vuruş
for (const t of [0.8, 1.6, 2.4, 2.8, 3.6, 4.4]) add(M, t, lp(drum(1.4, 48, 50), 0.12), 0.45);
for (const t of [5.0, 10.0, 15.0]) add(M, t, drum(1.8, 45, 60), 0.6);
add(M, 25.0, drum(2.5, 40, 70), 1.0);
add(M, 28.0, drum(2.0, 42, 80), 1.1);

/* ================= EFEKTLER / ATMOSFER ================= */
// Rüzgâr: tüm film, S3 ve S6'da güçlü
add(S, 0, shape(noise(30, 0.03), (t) => (0.35 + 0.25 * Math.sin(t * 0.9) + (t > 10 && t < 15 ? 0.7 : 0) + (t > 25 ? 0.4 : 0)) * 1.4), 1, 0);
// Nehir: S1
add(S, 0, shape(hp(noise(5.3, 0.35), 0.02), (t) => Math.min(1, t * 2) * Math.min(1, (5.3 - t) * 3) * (0.6 + 0.2 * Math.sin(t * 7))), 0.35, -0.2);
// Mum çıtırtısı + hafif metal sesleri: S2
for (let i = 0; i < 40; i++) add(S, 5 + Math.abs(rnd()) * 5, shape(hp(noise(0.02, 0.9), 0.3), (t) => Math.exp(-t * 300)), 0.25, rnd() * 0.6);
const clink = (f) => { const n = Math.floor(0.6 * SR); const o = new Float32Array(n);
  for (const h of [1, 2.76, 5.4]) for (let i = 0; i < n; i++) o[i] += Math.sin(2 * Math.PI * f * h * (i / SR)) * Math.exp(-(i / SR) * 9 * h) * 0.3; return o; };
add(S, 6.2, clink(1900), 0.12, 0.4); add(S, 8.4, clink(2300), 0.1, -0.3);
// Gök gürültüsü + şimşek çatırtısı: S3
const thunder = (d) => shape(lp(noise(d, 0.5), 0.02), (t) => (t < 0.05 ? t / 0.05 : Math.exp(-(t - 0.05) * 1.2)) * (0.8 + 0.4 * Math.sin(t * 13)) * 4);
add(S, 11.0, thunder(3.2), 0.9); add(S, 11.0, shape(hp(noise(0.25, 0.9), 0.2), (t) => Math.exp(-t * 18)), 0.5);
add(S, 13.2, thunder(2.0), 0.8); add(S, 13.2, shape(hp(noise(0.2, 0.9), 0.2), (t) => Math.exp(-t * 20)), 0.4);
// Pelerin dalgalanması
add(S, 10.2, shape(hp(noise(4.6, 0.4), 0.05), (t) => 0.4 * Math.max(0, Math.sin(t * 9)) ** 3), 0.4, 0.3);
// Orman: yapraklar, at yürüyüşü, at nefesi/burun sesi: S4
add(S, 15, shape(hp(noise(5, 0.6), 0.1), (t) => 0.25 * (0.5 + 0.5 * Math.sin(t * 2.3)) * Math.min(1, t)), 0.3, -0.4);
const hoof = () => shape(lp(noise(0.08, 0.5), 0.15), (t) => Math.exp(-t * 60) * 3);
for (let t = 15.1; t < 17.6; t += 0.55) { add(S, t, hoof(), 0.35, 0.1); add(S, t + 0.16, hoof(), 0.28, 0.1); }
add(S, 17.75, shape(hp(noise(0.7, 0.5), 0.08), (t) => Math.exp(-t * 4) * (1 + Math.sin(t * 90) * 0.5)), 0.6, 0.1);
add(S, 19.2, shape(lp(noise(1.0, 0.3), 0.1), (t) => Math.sin(Math.PI * t) * 0.8), 0.35, 0.1);
// Ova: at kişnemesi, sancak dalgalanması: S5
const neigh = (f0) => { const n = Math.floor(1.1 * SR); const o = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; const f = f0 * (1 + 0.35 * Math.sin(Math.PI * t / 1.1)) * (1 + 0.04 * Math.sin(t * 2 * Math.PI * 18));
    ph += f / SR; ph -= Math.floor(ph); o[i] = (Math.abs(2 * ph - 1) * 2 - 1) * Math.sin(Math.PI * t / 1.1) * 0.3; } return lp(o, 0.2); };
add(S, 20.6, neigh(620), 0.25, -0.5); add(S, 22.4, neigh(700), 0.2, 0.5);
add(S, 20, shape(hp(noise(5, 0.4), 0.04), (t) => 0.3 * (0.5 + 0.5 * Math.max(0, Math.sin(t * 6)))), 0.35, 0);

/* ================= YAZ ================= */
const write = (T, file, target = 0.89) => {
  let peak = 0; for (let i = 0; i < N; i++) peak = Math.max(peak, Math.abs(T.L[i]), Math.abs(T.R[i]));
  const g = target / peak; const buf = Buffer.alloc(44 + N * 4);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28);
  buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
  for (let i = 0; i < N; i++) {
    const fade = Math.min(1, i / (0.3 * SR), (N - i) / (0.6 * SR));
    buf.writeInt16LE(Math.round(Math.tanh(T.L[i] * g * fade) * 32767), 44 + i * 4);
    buf.writeInt16LE(Math.round(Math.tanh(T.R[i] * g * fade) * 32767), 46 + i * 4);
  }
  writeFileSync(new URL(`../audio/${file}`, import.meta.url), buf);
};
write(M, 'music.wav');
write(S, 'sfx.wav', 0.8);
console.log('audio/music.wav + audio/sfx.wav yazıldı');
