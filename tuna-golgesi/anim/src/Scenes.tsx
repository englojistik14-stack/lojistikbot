import React from 'react';
import {interpolate, random, useCurrentFrame} from 'remotion';
import {Cam, Fatih, Finish, Fog, Grad, H, Rider, Subtitle, Vlad, W} from './parts';

const FPS = 24;
const c = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ease = (p: number) => p * p * (3 - 2 * p);
const prog = (f: number, a = 0, b = 120) => ease(interpolate(f, [a, b], [0, 1], c));

const Svg: React.FC<{children: React.ReactNode; fade?: boolean}> = ({children}) => {
  const f = useCurrentFrame();
  const o = Math.min(1, f / 8, (120 - f) / 8);
  return (
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0, opacity: o, background: '#000'}}>
      {children}
    </svg>
  );
};

/* S01 — Tuna Nehri, sisli sabah, kamera nehir üzerinde ilerler */
export const S01: React.FC = () => {
  const f = useCurrentFrame();
  const p = prog(f);
  const t = f / FPS;
  return (
    <Svg>
      <defs>
        <Grad id="s1sky" stops={[[0, '#26323E'], [0.55, '#7D8B96'], [1, '#C9C2B3']]} />
        <Grad id="s1water" stops={[[0, '#6E7A82'], [0.25, '#3A4750'], [1, '#141B21']]} />
      </defs>
      <Cam k={1 + p * 0.22} cx={1300} cy={560}>
        <rect width={W} height={H} fill="url(#s1sky)" />
        <circle cx={1480} cy={470} r={260} fill="rgba(255,214,160,0.18)" />
        <path d="M0 520 C 300 470 600 500 900 480 C 1200 460 1500 500 1920 470 L1920 600 L0 600 Z" fill="#59636B" />
        <path d="M0 560 C 400 530 800 550 1100 535 C 1400 525 1700 545 1920 530 L1920 600 L0 600 Z" fill="#434C53" />
        {/* Osmanlı ordugâhı */}
        {[...Array(26)].map((_, i) => {
          const x = 980 + i * 34 + random(`t${i}`) * 14;
          const s = 0.7 + random(`ts${i}`) * 0.6;
          const y = 568 + random(`ty${i}`) * 10;
          const wave = Math.sin(f / 5 + i) * 3;
          return (
            <g key={i} transform={`translate(${x} ${y}) scale(${s})`}>
              <path d="M-26 0 L0 -34 L26 0 Z" fill="#6A5848" />
              <path d="M0 -34 L 26 0 L 10 0 Z" fill="#8E7A62" />
              {i % 3 === 0 && (
                <>
                  <line x1={0} y1={-34} x2={0} y2={-62} stroke="#2A2420" strokeWidth={2} />
                  <path d={`M0 -62 L 18 ${-58 + wave} L 0 -52 Z`} fill="#8E1F2B" />
                </>
              )}
            </g>
          );
        })}
        {/* sahil boyunca atlılar */}
        {[...Array(7)].map((_, i) => {
          const x = 1750 - ((f * (1.2 + i * 0.1) + i * 90) % 900);
          return (
            <g key={i} transform={`translate(${x} 590) scale(0.09)`} opacity={0.8}>
              <Rider f={f + i * 7} walk={1} kind="yusuf" color="#2C2A27" />
            </g>
          );
        })}
        <rect x={0} y={598} width={W} height={H - 598} fill="url(#s1water)" />
        {/* ilerleme hissi: su üzerindeki ışık çizgileri */}
        {[...Array(60)].map((_, i) => {
          const z = ((random(`w${i}`) + f * 0.012) % 1);
          const y = 605 + Math.pow(z, 2.4) * 480;
          const x = 200 + random(`wx${i}`) * 1500;
          const len = 30 + z * 260;
          return <line key={i} x1={x - len / 2} y1={y} x2={x + len / 2} y2={y} stroke="#C9C2B3" strokeWidth={1 + z * 3} opacity={0.12 + z * 0.25} />;
        })}
        <Fog y={600} count={9} speed={0.8} opacity={0.4} seed="s1a" h={140} color="225,225,220" />
        <Fog y={480} count={6} speed={0.4} opacity={0.3} seed="s1b" h={200} color="210,214,215" />
      </Cam>
      <Subtitle text="Yıl 1462. Tuna’nın ötesinde savaşın gölgesi büyüyordu." from={0.4} to={4.6} t={t} />
      <Finish />
    </Svg>
  );
};

/* S02 — Fatih'in otağı, mum ışığı, harita, yüze yaklaşma */
const Candle: React.FC<{x: number; y: number; h: number; f: number; i: number}> = ({x, y, h, f, i}) => {
  const fl = 1 + Math.sin(f * 0.9 + i * 2) * 0.08 + Math.sin(f * 2.3 + i) * 0.05;
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle cx={0} cy={-h - 20} r={170 * fl} fill="url(#glow)" />
      <rect x={-12} y={-h} width={24} height={h} fill="#E8DCC4" />
      <path d={`M0 ${-h - 44 * fl} C 12 ${-h - 22}, 9 ${-h - 4}, 0 ${-h - 2} C -9 ${-h - 4}, -12 ${-h - 22}, 0 ${-h - 44 * fl} Z`} fill="#FFD27A" />
      <path d={`M0 ${-h - 28 * fl} C 5 ${-h - 16}, 4 ${-h - 6}, 0 ${-h - 4} C -4 ${-h - 6}, -5 ${-h - 16}, 0 ${-h - 28 * fl} Z`} fill="#FFF6D8" />
    </g>
  );
};
export const S02: React.FC = () => {
  const f = useCurrentFrame();
  const p = prog(f);
  const t = 5 + f / FPS;
  const lift = interpolate(f, [30, 70], [10, 0], c);
  return (
    <Svg>
      <defs>
        <radialGradient id="glow">
          <stop offset="0" stopColor="rgba(255,190,110,0.55)" />
          <stop offset="1" stopColor="rgba(255,190,110,0)" />
        </radialGradient>
        <Grad id="tent" x2={1} y2={0} stops={[[0, '#1A0708'], [0.2, '#3E1114'], [0.4, '#22090A'], [0.6, '#46161A'], [0.8, '#260A0C'], [1, '#14060A']]} />
        <Grad id="map" stops={[[0, '#C9AE7C'], [1, '#8C6F45']]} />
      </defs>
      <Cam k={1 + p * 0.55} cx={1210} cy={430}>
        <rect width={W} height={H} fill="url(#tent)" />
        {[...Array(8)].map((_, i) => (
          <path key={i} d={`M${i * 260} 0 C ${i * 260 + 60} 300, ${i * 260 - 40} 700, ${i * 260 + 30} 1080`} stroke="rgba(201,162,39,0.12)" strokeWidth={6} fill="none" />
        ))}
        {/* masa ve harita */}
        <path d="M120 820 L 1800 820 L 1920 1080 L 0 1080 Z" fill="#2A1A10" />
        <path d="M380 780 L 1120 760 L 1260 900 L 300 930 Z" fill="url(#map)" />
        <path d="M420 860 C 560 820 700 880 820 830 C 940 790 1060 840 1180 800" stroke="#3A5A7A" strokeWidth={8} fill="none" opacity={0.8} />
        <path d="M600 900 C 640 860 700 850 760 860" stroke="#7A1622" strokeWidth={4} strokeDasharray="10 8" fill="none" />
        <path d="M980 880 L 1000 845 M 990 880 L 1010 852" stroke="#2A1A10" strokeWidth={4} />
        <text x={760} y={810} fontFamily="'EB Garamond', serif" fontStyle="italic" fontSize={26} fill="#4A3420">Tuna</text>
        <Candle x={260} y={820} h={140} f={f} i={0} />
        <Candle x={460} y={790} h={90} f={f} i={1} />
        <Candle x={1560} y={830} h={160} f={f} i={2} />
        <Candle x={1720} y={830} h={100} f={f} i={3} />
        {/* FATIH_01 — sol tarafına mum ışığı vuran profil */}
        <g transform="translate(1210 430) scale(1.25)">
          <Fatih lift={lift} />
        </g>
        <Fog y={300} count={4} speed={0.3} opacity={0.08} seed="s2" color="255,200,150" />
      </Cam>
      <Subtitle text="FATİH: Korku, bir hükümdarın en büyük düşmanıdır." from={5.8} to={9.4} t={t} />
      <Finish vignette={0.85} />
    </Svg>
  );
};

/* S03 — Vlad'ın kalesi, fırtına, şimşek, alçak açı */
export const S03: React.FC = () => {
  const f = useCurrentFrame();
  const p = prog(f);
  const t = 10 + f / FPS;
  const flash = Math.max(f >= 24 && f < 32 ? 1 - (f - 24) / 8 : 0, f >= 77 && f < 84 ? 1 - (f - 77) / 7 : 0);
  const light = `rgba(${170 + flash * 85},${190 + flash * 65},255,1)`;
  const cloak = (k: number) => Math.sin(f * 0.35 + k) * 30;
  return (
    <Svg>
      <defs>
        <Grad id="s3sky" stops={[[0, '#05070C'], [0.7, '#1A2232'], [1, '#2B3445']]} />
        <Grad id="stone" x2={1} y2={0} stops={[[0, '#2A2C30'], [0.5, '#3D4045'], [1, '#141518']]} />
      </defs>
      <Cam k={1 + p * 0.45} cx={900} cy={360} ty={p * 60}>
        <rect width={W} height={H} fill="url(#s3sky)" />
        {[...Array(7)].map((_, i) => (
          <ellipse key={i} cx={((i * 400 + f * 2.5) % 2600) - 300} cy={120 + (i % 3) * 70} rx={420} ry={90} fill="#0F131C" opacity={0.85} />
        ))}
        {flash > 0 && (
          <path d="M1500 0 L1460 140 L1520 150 L1430 330 L1490 340 L1380 560" stroke="#EAF2FF" strokeWidth={6} fill="none" opacity={flash} />
        )}
        {/* alçak açılı kale kulesi (perspektif) */}
        <path d="M420 1080 L 560 260 L 1260 260 L 1420 1080 Z" fill="url(#stone)" />
        {[...Array(12)].map((_, i) => (
          <line key={i} x1={480} y1={300 + i * 65} x2={1340} y2={300 + i * 65} stroke="#1A1B1E" strokeWidth={3} opacity={0.7} />
        ))}
        {[...Array(8)].map((_, i) => (
          <rect key={i} x={560 + i * 90} y={200} width={55} height={70} fill="#2E3034" />
        ))}
        <rect x={500} y={470} width={820} height={34} fill="#1F2024" />
        <path d="M520 504 L 1300 504 L 1270 540 L 550 540 Z" fill="#141518" />
        {/* VLAD_01 balkonda — dalgalanan pelerin */}
        <g transform="translate(900 470)">
          <path d={`M-40 -260 C ${60 + cloak(0)} -230, ${150 + cloak(1)} -120, ${210 + cloak(2)} 10 C ${120 + cloak(3)} 0, 40 0, 40 0 Z`} fill="#0B0A0D" />
          <path d="M-46 0 L -40 -250 L 40 -250 L 46 0 Z" fill="#0E0D10" />
          <circle cx={0} cy={-285} r={34} fill="#0E0D10" />
          <path d="M-30 -300 C -32 -350 40 -352 38 -300 Z" fill="#6E1010" />
          <path d="M30 -290 C 60 -270 58 -230 40 -210 L 26 -280 Z" fill="#0A0909" />
        </g>
        <rect width={W} height={H} fill={light} opacity={flash * 0.35} />
      </Cam>
      {/* yüz yakın çekimi: son 40 karede belirir */}
      <g opacity={interpolate(f, [70, 92], [0, 1], c)}>
        <rect width={W} height={H} fill="#06080D" />
        <rect width={W} height={H} fill={light} opacity={flash * 0.25} />
        <g transform={`translate(980 ${600 - p * 20}) scale(${2.1 + p * 0.15})`}>
          <Vlad light={light} />
        </g>
      </g>
      <Subtitle text="VLAD: Bu topraklarda korkunun bir adı var." from={10.8} to={14.2} t={t} />
      <Finish vignette={0.9} />
    </Svg>
  );
};

/* S04 — Sisli orman, akıncı Yusuf, gölgeler, at durur */
export const S04: React.FC = () => {
  const f = useCurrentFrame();
  const t = 15 + f / FPS;
  const stopAt = 62;
  const walk = interpolate(f, [stopAt - 10, stopAt], [1, 0], c);
  const travel = f < stopAt ? f * 4 : stopAt * 4 - 20 + 20 * Math.min(1, (f - stopAt) / 10);
  const shadows = interpolate(f, [36, 70], [0, 0.55], c);
  const Trees: React.FC<{seed: string; n: number; color: string; par: number; wmin: number; y: number}> = ({seed, n, color, par, wmin, y}) => (
    <g>
      {[...Array(n)].map((_, i) => {
        const x = (((random(`${seed}${i}`) * 2600 - travel * par) % 2600) + 2600) % 2600 - 300;
        const w = wmin + random(`${seed}w${i}`) * wmin;
        return <path key={i} d={`M${x - w / 2} ${y} L ${x - w / 3} -20 L ${x + w / 3} -20 L ${x + w / 2} ${y} Z`} fill={color} />;
      })}
    </g>
  );
  return (
    <Svg>
      <defs>
        <Grad id="s4sky" stops={[[0, '#8E9A93'], [0.6, '#B8C0B8'], [1, '#6C7770']]} />
      </defs>
      <Cam k={1 + prog(f) * 0.12} cx={960} cy={620}>
        <rect width={W} height={H} fill="url(#s4sky)" />
        {/* ışık hüzmeleri */}
        {[0, 1, 2, 3].map((i) => (
          <path key={i} d={`M${300 + i * 380} -50 L ${420 + i * 380} -50 L ${700 + i * 380} 1080 L ${560 + i * 380} 1080 Z`} fill="rgba(255,250,230,0.08)" />
        ))}
        <Trees seed="far" n={22} color="#7E8A83" par={0.2} wmin={20} y={840} />
        <Fog y={700} count={7} speed={0.5} opacity={0.5} seed="s4a" color="200,208,202" h={220} />
        {/* ağaçlar arasında belirsiz insan gölgeleri */}
        {[1240, 1420, 1560, 1700].map((x, i) => (
          <g key={x} transform={`translate(${x - travel * 0.35} 830) scale(${0.8 - i * 0.08})`} opacity={shadows * (0.7 + 0.3 * Math.sin(f / 9 + i))}>
            <path d="M-22 0 L -18 -120 C -30 -150 -20 -190 0 -192 C 20 -190 30 -150 18 -120 L 22 0 Z" fill="#3F4843" />
            <line x1={28} y1={10} x2={36} y2={-230} stroke="#3F4843" strokeWidth={5} />
          </g>
        ))}
        <Trees seed="mid" n={14} color="#4A544E" par={0.5} wmin={40} y={900} />
        <rect x={0} y={880} width={W} height={200} fill="#3A3F35" />
        <Fog y={880} count={6} speed={0.7} opacity={0.45} seed="s4b" color="190,198,192" h={120} />
        {/* YUSUF_01 atıyla */}
        <g transform="translate(720 935) scale(0.95)">
          <Rider f={f} walk={walk} kind="yusuf" color="#1C1A16" rim="rgba(255,240,210,0.5)" headTurn={f > stopAt ? 1 : 0} />
          {f > 64 &&
            [0, 1, 2].map((i) => {
              const q = Math.min(1, (f - 64 - i * 3) / 30);
              return q > 0 ? <circle key={i} cx={250 + q * 120} cy={-305 - q * 40} r={10 + q * 40} fill="rgba(235,240,238,0.5)" opacity={1 - q} /> : null;
            })}
        </g>
        <Trees seed="near" n={5} color="#141714" par={1.4} wmin={110} y={1100} />
      </Cam>
      <Subtitle text="YUSUF: Sultanım, düşman yakında." from={16.8} to={19.2} t={t} />
      <Finish />
    </Svg>
  );
};

/* S05 — Ovada iki ordu, sonra Fatih ↔ Vlad yüz geçişi */
const Army: React.FC<{side: 'L' | 'R'; f: number}> = ({side, f}) => {
  const dir = side === 'L' ? 1 : -1;
  const banner = side === 'L' ? '#9A1B26' : '#1E1A22';
  const banner2 = side === 'L' ? '#2E5A3A' : '#5A1414';
  return (
    <g>
      {[0, 1, 2, 3].map((row) =>
        [...Array(18)].map((_, i) => {
          const x = side === 'L' ? 80 + i * 42 + row * 18 : 1840 - i * 42 - row * 18;
          const y = 640 + row * 46;
          const s = 0.12 + row * 0.03;
          return (
            <g key={`${row}-${i}`} transform={`translate(${x} ${y}) scale(${s * dir} ${s})`}>
              <Rider f={f + i * 5 + row * 11} walk={0.15} kind={side === 'L' ? 'fatih' : 'yusuf'} color={`rgba(20,18,16,${0.55 + row * 0.12})`} />
              <line x1={60} y1={-260} x2={80} y2={-700} stroke="rgba(20,18,16,0.8)" strokeWidth={10} />
            </g>
          );
        })
      )}
      {[...Array(6)].map((_, i) => {
        const x = side === 'L' ? 160 + i * 120 : 1760 - i * 120;
        const wv = (k: number) => Math.sin(f * 0.25 + i + k) * 14;
        return (
          <g key={i}>
            <line x1={x} y1={690} x2={x} y2={470} stroke="#18150F" strokeWidth={5} />
            <path
              d={`M${x} 470 C ${x + dir * 40} ${470 + wv(0)}, ${x + dir * 80} ${480 - wv(1)}, ${x + dir * 120} ${478 + wv(2)} L ${x + dir * 118} ${540 + wv(3)} C ${x + dir * 80} ${545 - wv(1)}, ${x + dir * 40} ${530 + wv(0)}, ${x} 532 Z`}
              fill={i % 2 ? banner2 : banner}
            />
          </g>
        );
      })}
    </g>
  );
};
export const S05: React.FC = () => {
  const f = useCurrentFrame();
  const p = prog(f, 0, 70);
  const split = interpolate(f, [58, 78], [0, 1], c);
  return (
    <Svg>
      <defs>
        <Grad id="s5sky" stops={[[0, '#3C3B3C'], [0.6, '#8E877C'], [1, '#B4A992']]} />
        <linearGradient id="splitL" x1="0" x2="1">
          <stop offset="0" stopColor="#2A1208" />
          <stop offset="1" stopColor="#0A0705" />
        </linearGradient>
        <linearGradient id="splitR" x1="0" x2="1">
          <stop offset="0" stopColor="#05070B" />
          <stop offset="1" stopColor="#141D2B" />
        </linearGradient>
      </defs>
      <Cam k={1.05 + p * 0.12} cx={960} cy={640} ty={-p * 40}>
        <rect width={W} height={H} fill="url(#s5sky)" />
        <path d="M0 600 C 400 580 900 610 1300 590 C 1600 580 1800 600 1920 590 L1920 1080 L0 1080 Z" fill="#5C574C" />
        <Fog y={600} count={8} speed={0.6} opacity={0.45} seed="s5a" color="200,195,185" h={160} />
        <Army side="L" f={f} />
        <Army side="R" f={f} />
        <Fog y={820} count={8} speed={0.9} opacity={0.4} seed="s5b" color="190,185,175" h={140} />
      </Cam>
      <g opacity={split}>
        <rect x={0} y={0} width={W / 2} height={H} fill="url(#splitL)" />
        <rect x={W / 2} y={0} width={W / 2} height={H} fill="url(#splitR)" />
        <g transform={`translate(${560 - split * 40} 560) scale(-1.7 1.7)`}>
          <Fatih light="#FFB46A" />
        </g>
        <g transform={`translate(${1380 + split * 40} 560) scale(1.7 1.7)`}>
          <Vlad light="#9FC4FF" />
        </g>
        <rect x={W / 2 - 2} y={0} width={4} height={H} fill="rgba(201,162,39,0.6)" />
      </g>
      <Finish />
    </Svg>
  );
};

/* S06 — Final: gün doğumu, Fatih atının üzerinde, geri çekilen kamera + başlık */
export const S06: React.FC = () => {
  const f = useCurrentFrame();
  const p = prog(f);
  const t = 25 + f / FPS;
  const title = interpolate(f, [72, 90], [0, 1], c);
  return (
    <Svg>
      <defs>
        <Grad id="s6sky" stops={[[0, '#1D1B2A'], [0.45, '#7A4A3A'], [0.75, '#E59A4E'], [1, '#F6D08A']]} />
        <radialGradient id="sun">
          <stop offset="0" stopColor="rgba(255,240,200,1)" />
          <stop offset="0.25" stopColor="rgba(255,200,120,0.6)" />
          <stop offset="1" stopColor="rgba(255,170,90,0)" />
        </radialGradient>
      </defs>
      <Cam k={1.4 - p * 0.4} cx={760} cy={640}>
        <rect width={W} height={H} fill="url(#s6sky)" />
        <circle cx={1180} cy={720 - p * 90} r={520} fill="url(#sun)" />
        <circle cx={1180} cy={720 - p * 90} r={70} fill="#FFF1D0" />
        {[...Array(14)].map((_, i) => {
          const a = -Math.PI + (i / 13) * Math.PI;
          return (
            <path
              key={i}
              d={`M1180 ${720 - p * 90} L ${1180 + Math.cos(a - 0.03) * 1800} ${720 - p * 90 + Math.sin(a - 0.03) * 1800} L ${1180 + Math.cos(a + 0.03) * 1800} ${720 - p * 90 + Math.sin(a + 0.03) * 1800} Z`}
              fill="rgba(255,225,170,0.06)"
              opacity={0.6 + 0.4 * Math.sin(f / 10 + i)}
            />
          );
        })}
        {[...Array(6)].map((_, i) => (
          <ellipse key={i} cx={((i * 380 + f * 1.2) % 2400) - 200} cy={420 + (i % 3) * 60} rx={360} ry={50} fill="#3A2A30" opacity={0.75} />
        ))}
        <path d="M0 820 C 300 760 600 690 900 700 C 1200 710 1500 780 1920 760 L1920 1080 L0 1080 Z" fill="#120E10" />
        <g transform="translate(760 712) scale(0.78)">
          <Rider f={f} walk={0} kind="fatih" color="#0C0A0B" rim="rgba(255,210,150,0.9)" />
        </g>
        <Fog y={800} count={6} speed={0.5} opacity={0.25} seed="s6" color="255,210,160" h={120} />
      </Cam>
      <rect width={W} height={H} fill="#000" opacity={title * 0.45} />
      <g opacity={title}>
        <text
          x={W / 2}
          y={500}
          textAnchor="middle"
          fontFamily="'Cinzel', serif"
          fontWeight={700}
          fontSize={128}
          letterSpacing={18 - title * 6}
          fill="#E9D7A8"
          stroke="rgba(0,0,0,0.6)"
          strokeWidth={4}
          paintOrder="stroke"
        >
          TUNA’NIN GÖLGESİ
        </text>
        <line x1={760} y1={560} x2={1160} y2={560} stroke="#C9A227" strokeWidth={2} />
        <text x={W / 2} y={650} textAnchor="middle" fontFamily="'Cinzel', serif" fontWeight={600} fontSize={72} letterSpacing={24} fill="#C9A227">
          1462
        </text>
      </g>
      <Subtitle text="İki hükümdar. Tek kader. Tarih onları unutmayacaktı." from={25.2} to={28.6} t={t} />
      <Finish />
    </Svg>
  );
};
