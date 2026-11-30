import React from 'react';
import {random, useCurrentFrame} from 'remotion';

export const W = 1920;
export const H = 1080;

export const Cam: React.FC<{k: number; cx: number; cy: number; tx?: number; ty?: number; children: React.ReactNode}> = ({k, cx, cy, tx = 0, ty = 0, children}) => (
  <g transform={`translate(${cx + tx} ${cy + ty}) scale(${k}) translate(${-cx} ${-cy})`}>{children}</g>
);

export const Grad: React.FC<{id: string; stops: [number, string][]; x2?: number; y2?: number}> = ({id, stops, x2 = 0, y2 = 1}) => (
  <linearGradient id={id} x1="0" y1="0" x2={x2} y2={y2}>
    {stops.map(([o, c]) => (
      <stop key={o} offset={o} stopColor={c} />
    ))}
  </linearGradient>
);

/* Hacimsel sis bantları */
export const Fog: React.FC<{y: number; color?: string; count?: number; speed?: number; opacity?: number; seed?: string; h?: number}> = ({
  y,
  color = '255,255,255',
  count = 7,
  speed = 0.6,
  opacity = 0.35,
  seed = 'fog',
  h = 160,
}) => {
  const f = useCurrentFrame();
  return (
    <g>
      <defs>
        <radialGradient id={`fg-${seed}`}>
          <stop offset="0" stopColor={`rgba(${color},1)`} />
          <stop offset="1" stopColor={`rgba(${color},0)`} />
        </radialGradient>
      </defs>
      {[...Array(count)].map((_, i) => {
        const w = 600 + random(`${seed}w${i}`) * 700;
        const x = ((random(`${seed}x${i}`) * 2600 + f * speed * (0.6 + random(`${seed}s${i}`))) % 2900) - 500;
        const yy = y + (random(`${seed}y${i}`) - 0.5) * h;
        return <ellipse key={i} cx={x} cy={yy} rx={w} ry={h * (0.5 + random(`${seed}h${i}`) * 0.6)} fill={`url(#fg-${seed})`} opacity={opacity} />;
      })}
    </g>
  );
};

/* Film greni + vinyet + animatik etiketi */
export const Finish: React.FC<{vignette?: number}> = ({vignette = 0.75}) => {
  const f = useCurrentFrame();
  return (
    <g pointerEvents="none">
      <defs>
        <radialGradient id="vig" cx="0.5" cy="0.5" r="0.75">
          <stop offset="0.55" stopColor="rgba(0,0,0,0)" />
          <stop offset="1" stopColor={`rgba(0,0,0,${vignette})`} />
        </radialGradient>
        <filter id="grain" x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed={f % 97} />
          <feColorMatrix type="saturate" values="0" />
        </filter>
      </defs>
      <rect width={W} height={H} fill="url(#vig)" />
      <rect width={W} height={H} filter="url(#grain)" opacity={0.07} style={{mixBlendMode: 'overlay'}} />
      <text x={36} y={52} fontFamily="'EB Garamond', serif" fontSize={22} letterSpacing={3} fill="rgba(255,255,255,0.45)">
        ANİMATİK · STORYBOARD ÖN İZLEME
      </text>
    </g>
  );
};

export const Subtitle: React.FC<{text: string; from: number; to: number; t: number}> = ({text, from, to, t}) => {
  if (t < from || t > to) return null;
  const o = Math.min(1, (t - from) / 0.25, (to - t) / 0.25);
  return (
    <text
      x={W / 2}
      y={H - 80}
      textAnchor="middle"
      fontFamily="'EB Garamond', serif"
      fontWeight={500}
      fontSize={46}
      fill="#F3EDE2"
      opacity={o}
      stroke="rgba(0,0,0,0.75)"
      strokeWidth={6}
      paintOrder="stroke"
    >
      {text}
    </text>
  );
};

/* ---------- Profil portreleri (sinematik silüet + kenar ışığı) ---------- */
// Sola bakan profil; (0,0) baş merkezi
const FACE =
  'M38 -92 C 0 -98 -42 -78 -52 -46 L -56 -30 C -60 -22 -66 -12 -84 6 C -88 12 -80 16 -64 17 L -62 24 C -66 28 -64 34 -60 36 L -62 44 C -62 54 -54 62 -44 66 L 46 96 L 70 40 C 82 0 80 -60 38 -92 Z';

export const Fatih: React.FC<{light?: string; lift?: number}> = ({light = '#FFB46A', lift = 0}) => (
  <g transform={`rotate(${-lift})`}>
    <defs>
      <linearGradient id="fSkin" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor={light} />
        <stop offset="0.35" stopColor="#B9734A" />
        <stop offset="1" stopColor="#3A2216" />
      </linearGradient>
      <linearGradient id="fKaftan" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor="#8E1F2B" />
        <stop offset="1" stopColor="#2A0A0E" />
      </linearGradient>
      <linearGradient id="fTurban" x1="0" y1="0" x2="1" y2="0.4">
        <stop offset="0" stopColor="#FFF6E6" />
        <stop offset="0.5" stopColor="#D9CCB8" />
        <stop offset="1" stopColor="#5E5448" />
      </linearGradient>
    </defs>
    {/* omuz + kaftan + zırh yakası */}
    <path d="M-150 420 C -150 260 -60 150 30 150 C 140 150 260 250 280 420 Z" fill="url(#fKaftan)" />
    <path d="M-40 170 C 0 210 60 210 100 170 L 110 230 C 60 260 -10 255 -50 225 Z" fill="#6E6A62" />
    <path d="M-30 200 L 90 200" stroke="#B89A55" strokeWidth={3} strokeDasharray="4 10" />
    <path d="M10 70 L 60 70 L 70 170 L 0 175 Z" fill="#3A2216" />
    <path d={FACE} fill="url(#fSkin)" />
    {/* sakal */}
    <path d="M-62 40 C -66 70 -50 104 -14 112 C 20 116 50 100 62 70 L 66 30 C 40 46 0 48 -40 38 Z" fill="#1B120D" />
    <path d="M-64 24 C -54 20 -40 22 -30 28 C -42 32 -56 32 -64 30 Z" fill="#1B120D" />
    {/* göz + kaş */}
    <path d="M-44 -40 C -34 -46 -20 -46 -10 -40" stroke="#1B120D" strokeWidth={6} fill="none" strokeLinecap="round" />
    <path d="M-40 -26 C -34 -30 -26 -30 -20 -26" stroke="#120B08" strokeWidth={4} fill="none" />
    <ellipse cx={-30} cy={-26} rx={4} ry={3} fill={light} opacity={0.8} />
    <path d="M44 -40 C 60 -20 64 10 56 30" stroke="#2A1810" strokeWidth={5} fill="none" opacity={0.6} />
    {/* sarık: büyük beyaz kavuk + bordo tepe */}
    <path d="M10 -175 C 30 -205 70 -205 86 -178 L 80 -140 L 16 -140 Z" fill="#7A1622" />
    <ellipse cx={30} cy={-118} rx={118} ry={74} fill="url(#fTurban)" />
    {[0, 1, 2, 3, 4].map((i) => (
      <path key={i} d={`M${-80 + i * 10} ${-150 + i * 14} C ${-20} ${-120 + i * 8}, ${80} ${-170 + i * 14}, ${140 - i * 6} ${-110 + i * 6}`} stroke="rgba(90,80,68,0.45)" strokeWidth={4} fill="none" />
    ))}
    <ellipse cx={-60} cy={-112} rx={24} ry={52} fill={light} opacity={0.18} />
  </g>
);

export const Vlad: React.FC<{light?: string}> = ({light = '#9FC4FF'}) => (
  <g>
    <defs>
      <linearGradient id="vSkin" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor={light} />
        <stop offset="0.3" stopColor="#B7A89E" />
        <stop offset="1" stopColor="#1E1A1C" />
      </linearGradient>
      <linearGradient id="vCap" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor="#D23A3A" />
        <stop offset="1" stopColor="#3D0808" />
      </linearGradient>
    </defs>
    {/* pelerin + kürk yaka */}
    <path d="M-170 430 C -160 250 -70 150 30 150 C 150 150 270 260 290 430 Z" fill="#141317" />
    <path d="M-70 170 C -20 140 90 140 130 175 C 110 205 -40 210 -70 170 Z" fill="#3B302A" />
    <path d="M10 70 L 60 70 L 70 170 L 0 175 Z" fill="#2A2224" />
    {/* uzun saç */}
    <path d="M10 -95 C 90 -110 120 -40 110 40 C 104 110 96 170 60 200 L 40 90 L 60 -10 Z" fill="#0E0B0B" />
    <path d={FACE} fill="url(#vSkin)" />
    {/* keskin elmacık */}
    <path d="M-30 4 C -10 0 10 6 30 20" stroke="rgba(30,20,25,0.6)" strokeWidth={6} fill="none" />
    {/* sarkık bıyık */}
    <path d="M-66 22 C -50 14 -20 20 -10 34 C -14 56 -22 74 -26 90 C -34 70 -40 46 -52 34 C -58 32 -64 30 -66 28 Z" fill="#0E0B0B" />
    <path d="M-48 -40 C -36 -48 -18 -46 -8 -36" stroke="#0E0B0B" strokeWidth={7} fill="none" strokeLinecap="round" />
    <path d="M-42 -24 C -36 -28 -26 -28 -20 -24" stroke="#0A0808" strokeWidth={4} fill="none" />
    <ellipse cx={-31} cy={-24} rx={4} ry={3} fill="#D8F0FF" />
    {/* kırmızı hükümdar başlığı, inci bant, broş */}
    <path d="M-62 -92 C -60 -170 120 -175 112 -92 Z" fill="url(#vCap)" />
    <path d="M-70 -96 C -30 -112 80 -114 120 -96 L 118 -78 C 80 -94 -30 -92 -68 -78 Z" fill="#2A1616" />
    {[...Array(9)].map((_, i) => (
      <circle key={i} cx={-60 + i * 22} cy={-94 + Math.abs(i - 4) * 1.5} r={5} fill="#EDE6D6" />
    ))}
    <circle cx={-20} cy={-128} r={12} fill="#D4B04A" stroke="#6B5212" strokeWidth={3} />
    <circle cx={-20} cy={-128} r={5} fill="#7A0E0E" />
    <ellipse cx={-56} cy={-110} rx={14} ry={30} fill={light} opacity={0.2} />
  </g>
);

/* At + binici silüeti (sağa bakar). (0,0) zemin */
export const Rider: React.FC<{f: number; walk: number; kind: 'yusuf' | 'fatih'; color?: string; rim?: string; headTurn?: number}> = ({
  f,
  walk,
  kind,
  color = '#15130F',
  rim = 'rgba(255,255,255,0)',
  headTurn = 0,
}) => {
  const leg = (ph: number) => Math.sin(f * 0.28 + ph) * 22 * walk;
  const bob = Math.abs(Math.sin(f * 0.28)) * 6 * walk;
  const L: React.FC<{x: number; ph: number}> = ({x, ph}) => (
    <g transform={`translate(${x} -150) rotate(${leg(ph)})`}>
      <path d="M-10 0 L-6 70 L-10 140 L6 150 L8 70 L12 0 Z" fill={color} />
    </g>
  );
  return (
    <g>
      <L x={-95} ph={0} />
      <L x={90} ph={Math.PI} />
      <g transform={`translate(0 ${-bob})`}>
        <path d="M-150 -230 C -190 -220 -205 -170 -200 -120 C -195 -100 -185 -110 -182 -130 C -178 -170 -165 -200 -150 -205 Z" fill={color} />
        <ellipse cx={0} cy={-200} rx={150} ry={62} fill={color} />
        <g transform={`rotate(${headTurn * -10} 120 -230)`}>
          <path d="M110 -235 C 140 -300 170 -340 200 -350 C 230 -345 250 -320 252 -300 C 240 -296 222 -300 212 -290 C 190 -260 170 -220 150 -180 Z" fill={color} />
          <path d="M196 -352 L 190 -378 L 206 -356 Z" fill={color} />
        </g>
        {/* binici */}
        <path d="M-30 -250 C -40 -310 -20 -380 20 -390 C 50 -385 60 -330 50 -250 Z" fill={color} />
        <path d="M20 -250 L 40 -170 L 60 -170 L 50 -250 Z" fill={color} />
        <path d="M30 -330 L 100 -300 L 100 -290 L 30 -310 Z" fill={color} />
        {kind === 'yusuf' ? (
          <>
            <circle cx={20} cy={-420} r={28} fill={color} />
            <path d="M-6 -428 L 20 -482 L 46 -428 Z" fill={color} />
            <path d="M-50 -370 C -80 -330 -70 -260 -40 -230" stroke={color} strokeWidth={7} fill="none" />
          </>
        ) : (
          <>
            <circle cx={22} cy={-418} r={26} fill={color} />
            <ellipse cx={18} cy={-452} rx={48} ry={32} fill={color} />
            <path d="M-20 -380 C -80 -340 -110 -280 -120 -220 L -40 -260 Z" fill={color} />
          </>
        )}
        <path d="M-30 -385 C 0 -395 40 -392 52 -380" stroke={rim} strokeWidth={4} fill="none" />
      </g>
    </g>
  );
};
