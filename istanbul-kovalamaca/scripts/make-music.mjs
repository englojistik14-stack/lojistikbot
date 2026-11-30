// Özgün, telifsiz kovalamaca müziği + efektler. Çıktı: assets/music.wav (30 sn, 44.1 kHz, stereo)
// Hicaz makamı (Re), 152 BPM, maksum darbuka ritmi, Karplus-Strong ile saz benzeri tel sesi.
import {writeFileSync} from 'node:fs';

const SR = 44100;
const DUR = 30;
const N = SR * DUR;
const L = new Float32Array(N);
const R = new Float32Array(N);
let seed = 12345;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;

const add = (t, buf, gain = 1, pan = 0) => {
  const start = Math.floor(t * SR);
  const gl = gain * Math.min(1, 1 - pan);
  const gr = gain * Math.min(1, 1 + pan);
  for (let i = 0; i < buf.length; i++) {
    const k = start + i;
    if (k < 0 || k >= N) continue;
    L[k] += buf[i] * gl;
    R[k] += buf[i] * gr;
  }
};

// Karplus-Strong tel
const pluck = (freq, dur = 0.35, bright = 0.5) => {
  const n = Math.floor(dur * SR);
  const p = Math.max(2, Math.round(SR / freq));
  const ring = new Float32Array(p).map(() => rnd());
  const out = new Float32Array(n);
  let idx = 0;
  for (let i = 0; i < n; i++) {
    const a = ring[idx];
    const b = ring[(idx + 1) % p];
    ring[idx] = (a * bright + b * (1 - bright)) * 0.996;
    out[i] = a * Math.min(1, (n - i) / (SR * 0.03));
    idx = (idx + 1) % p;
  }
  return out;
};
const tone = (freq, dur, type = 'sine', decay = 4) => {
  const n = Math.floor(dur * SR);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / SR;
    const ph = 2 * Math.PI * freq * t;
    const w = type === 'sine' ? Math.sin(ph) : type === 'tri' ? (2 / Math.PI) * Math.asin(Math.sin(ph)) : Math.sign(Math.sin(ph)) * 0.6;
    out[i] = w * Math.exp(-decay * t) * Math.min(1, t * 200) * Math.min(1, (n - i) / 400);
  }
  return out;
};
const sweep = (f0, f1, dur, type = 'sine', vol = 1) => {
  const n = Math.floor(dur * SR);
  const out = new Float32Array(n);
  let ph = 0;
  for (let i = 0; i < n; i++) {
    const t = i / n;
    const fr = f0 * Math.pow(f1 / f0, t);
    ph += (2 * Math.PI * fr) / SR;
    const w = type === 'sine' ? Math.sin(ph) : (2 / Math.PI) * Math.asin(Math.sin(ph));
    out[i] = w * vol * Math.min(1, i / 300) * Math.min(1, (n - i) / 600);
  }
  return out;
};
const noise = (dur, decay, lp = 0.5) => {
  const n = Math.floor(dur * SR);
  const out = new Float32Array(n);
  let y = 0;
  for (let i = 0; i < n; i++) {
    y = y + lp * (rnd() - y);
    out[i] = y * Math.exp((-decay * i) / SR);
  }
  return out;
};
const dum = () => {
  const n = Math.floor(0.3 * SR);
  const out = new Float32Array(n);
  let ph = 0;
  for (let i = 0; i < n; i++) {
    const t = i / SR;
    ph += (2 * Math.PI * (70 + 90 * Math.exp(-t * 30))) / SR;
    out[i] = Math.sin(ph) * Math.exp(-t * 11);
  }
  return out;
};
const tek = () => {
  const a = noise(0.07, 60, 0.9);
  const b = tone(900, 0.07, 'sine', 50);
  return a.map((v, i) => v * 0.6 + b[i] * 0.4);
};

// Hicaz (Re): Re Mi♭ Fa# Sol La Si♭ Do Re
const D4 = 293.66;
const hicaz = [0, 1, 4, 5, 7, 8, 10, 12].map((s) => D4 * Math.pow(2, s / 12));
const note = (deg) => {
  const oct = Math.floor(deg / 7);
  return hicaz[((deg % 7) + 7) % 7] * Math.pow(2, oct);
};

const BPM = 152;
const E = 60 / BPM / 2; // sekizlik
// 2 ölçülük motifler (16 sekizlik), -1 = es
const motifs = [
  [4, 3, 2, 1, 2, 1, 0, -1, 4, 5, 4, 3, 2, 3, 4, -1],
  [7, 6, 5, 4, 5, 4, 3, 2, 3, 2, 1, 2, 0, -1, 0, -1],
  [0, 1, 2, 4, 3, 2, 4, 5, 7, 5, 4, 3, 2, 1, 0, -1],
  [4, 4, 5, 4, 3, 3, 4, 3, 2, 2, 3, 2, 1, 2, 0, -1],
];

// --- 0–4 sn: giriş (tremolo yükseliş + darbuka girişi)
for (let i = 0; i < 16; i++) add(i * 0.12, pluck(note(i % 8), 0.25, 0.55), 0.35, -0.2);
add(2.0, sweep(1800, 2600, 0.12), 0.18, 0.3); // martı çığlığı
add(2.18, sweep(1900, 2700, 0.14), 0.18, 0.3);
for (let i = 0; i < 6; i++) add(2.6 + i * E, dum(), 0.5 - i * 0.04);

// --- 4–27 sn: kovalamaca bölümü
const chaseStart = 4.0;
const chaseEnd = 27.0;
const maksum = [1, 2, 0, 2, 1, 0, 2, 0]; // 1=dum 2=tek
let step = 0;
for (let t = chaseStart; t < chaseEnd; t += E, step++) {
  const k = maksum[step % 8];
  if (k === 1) add(t, dum(), 0.75);
  if (k === 2) add(t, tek(), 0.35, 0.25);
  if (step % 2 === 1) add(t, tek(), 0.12, -0.3);
  // bas: Re / La dönüşümlü
  if (step % 4 === 0) add(t, tone(note(step % 16 < 8 ? -7 : -3), E * 3, 'tri', 3), 0.35);
  // melodi
  const m = motifs[Math.floor(step / 16) % motifs.length];
  const deg = m[step % 16];
  if (deg >= 0) add(t, pluck(note(deg), E * 2.2, 0.5), 0.42, -0.15);
  // oktav ikinci ses (ince)
  if (deg >= 0 && Math.floor(step / 32) % 2 === 1) add(t + 0.01, pluck(note(deg + 7), E * 1.5, 0.6), 0.16, 0.35);
}

// --- 27–30 sn: kapanış (yavaş ve sıcak)
[0, 2, 4, 7].forEach((d, i) => add(27.1 + i * 0.25, pluck(note(d), 1.6, 0.4), 0.4));
add(28.3, tone(note(-7), 1.5, 'tri', 1.5), 0.3);
[4, 3, 2, 1, 0].forEach((d, i) => add(28.4 + i * 0.22, pluck(note(d + 7), 0.8, 0.45), 0.3, 0.2));
add(29.5, dum(), 0.6);

// --- Efektler (kare/30 = saniye)
const sfx = {
  pop: (t) => add(t, sweep(400, 1200, 0.08), 0.45),
  alarm: (t) => add(t, sweep(600, 1400, 0.18, 'tri'), 0.35),
  whoosh: (t) => add(t, noise(0.45, 6, 0.25), 0.9),
  bell: (t) => {
    add(t, tone(1568, 0.8, 'sine', 5), 0.25, 0.4);
    add(t + 0.25, tone(1568, 0.8, 'sine', 5), 0.25, 0.4);
  },
  boing: (t) => add(t, sweep(180, 620, 0.35, 'tri'), 0.45),
  crash: (t) => {
    add(t, noise(0.7, 6, 0.6), 1.0);
    add(t, dum(), 1.2);
  },
  tweet: (t) => add(t, sweep(2200, 3200, 0.07), 0.15, -0.3),
  thump: (t) => add(t, dum(), 0.7),
  slideDown: (t) => add(t, sweep(1400, 300, 0.6), 0.3),
  splash: (t) => add(t, noise(0.9, 4, 0.5), 1.0),
  horn: (t) => {
    add(t, tone(110, 1.3, 'tri', 0.4), 0.5);
    add(t, tone(138.6, 1.3, 'tri', 0.4), 0.35);
  },
  gull: (t) => {
    add(t, sweep(1800, 2600, 0.12), 0.18, 0.3);
    add(t + 0.17, sweep(1900, 2700, 0.14), 0.18, 0.3);
  },
};
const fr = (n) => n / 30;
sfx.pop(fr(120 + 42));
sfx.alarm(fr(120 + 58));
sfx.whoosh(fr(120 + 72));
sfx.gull(fr(120 + 135));
sfx.bell(fr(300 + 30));
sfx.boing(fr(300 + 54));
sfx.crash(fr(300 + 75));
for (let i = 0; i < 10; i++) sfx.tweet(fr(300 + 102 + i * 7));
sfx.gull(fr(300 + 122));
sfx.whoosh(fr(480 + 100));
sfx.thump(fr(480 + 105));
sfx.boing(fr(480 + 146));
for (let i = 0; i < 8; i++) sfx.thump(fr(480 + 148 + i * 4));
sfx.boing(fr(660 + 55));
sfx.slideDown(fr(660 + 66));
sfx.splash(fr(660 + 85));
sfx.horn(fr(660 + 95));
sfx.gull(fr(660 + 102));
sfx.gull(fr(810 + 5));

// Normalize + fade-out, WAV yaz
let peak = 0;
for (let i = 0; i < N; i++) peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
const g = 0.89 / peak;
const buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0);
buf.writeUInt32LE(36 + N * 4, 4);
buf.write('WAVEfmt ', 8);
buf.writeUInt32LE(16, 16);
buf.writeUInt16LE(1, 20);
buf.writeUInt16LE(2, 22);
buf.writeUInt32LE(SR, 24);
buf.writeUInt32LE(SR * 4, 28);
buf.writeUInt16LE(4, 32);
buf.writeUInt16LE(16, 34);
buf.write('data', 36);
buf.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) {
  const fade = Math.min(1, (N - i) / (SR * 0.8));
  buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i] * g * fade)) * 32767), 44 + i * 4);
  buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i] * g * fade)) * 32767), 46 + i * 4);
}
writeFileSync(new URL('../assets/music.wav', import.meta.url), buf);
console.log('assets/music.wav yazıldı');
