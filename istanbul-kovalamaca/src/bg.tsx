import React from 'react';
import {random} from 'remotion';
import {Simit} from './chars';

const INK = '#2B1D14';
export const W = 1920;
export const H = 1080;

export const Sky: React.FC<{top: string; mid: string; bottom: string}> = ({top, mid, bottom}) => (
  <>
    <defs>
      <linearGradient id={`sky-${top}`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={top} />
        <stop offset="0.6" stopColor={mid} />
        <stop offset="1" stopColor={bottom} />
      </linearGradient>
    </defs>
    <rect width={W} height={H} fill={`url(#sky-${top})`} />
  </>
);

export const Clouds: React.FC<{f: number; y?: number; color?: string}> = ({f, y = 160, color = 'rgba(255,255,255,0.85)'}) => (
  <>
    {[0, 1, 2, 3].map((i) => {
      const x = ((i * 620 - f * (0.6 + i * 0.2)) % 2400 + 2400) % 2400 - 300;
      const yy = y + (i % 2) * 90;
      return (
        <g key={i} transform={`translate(${x} ${yy})`} fill={color}>
          <ellipse cx={0} cy={0} rx={90} ry={34} />
          <ellipse cx={60} cy={-20} rx={70} ry={40} />
          <ellipse cx={130} cy={0} rx={80} ry={30} />
        </g>
      );
    })}
  </>
);

/* Osmanlı camisi silüeti (genel) */
export const Mosque: React.FC<{x: number; y: number; s?: number; color: string}> = ({x, y, s = 1, color}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill={color}>
    <rect x={-200} y={-120} width={400} height={120} />
    <path d="M-120 -120 A 120 120 0 0 1 120 -120 Z" />
    <rect x={-6} y={-262} width={12} height={30} />
    <path d="M-190 -120 A 60 60 0 0 1 -70 -120 Z" />
    <path d="M70 -120 A 60 60 0 0 1 190 -120 Z" />
    <path d="M-60 -200 A 60 40 0 0 1 60 -200 Z" />
    {[-280, -230, 230, 280].map((mx) => (
      <g key={mx}>
        <rect x={mx - 9} y={-330} width={18} height={330} />
        <rect x={mx - 15} y={-250} width={30} height={10} />
        <rect x={mx - 15} y={-180} width={30} height={10} />
        <path d={`M${mx - 10} -330 L${mx} -400 L${mx + 10} -330 Z`} />
      </g>
    ))}
  </g>
);

export const GalataTower: React.FC<{x: number; y: number; s?: number; color: string}> = ({x, y, s = 1, color}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill={color}>
    <rect x={-45} y={-300} width={90} height={300} />
    <rect x={-55} y={-320} width={110} height={25} />
    <path d="M-50 -320 L0 -420 L50 -320 Z" />
  </g>
);

export const Skyline: React.FC<{y: number; color: string; s?: number}> = ({y, color, s = 1}) => (
  <g transform={`translate(0 ${y})`}>
    <Mosque x={420} y={0} s={0.8 * s} color={color} />
    <GalataTower x={1180} y={0} s={0.9 * s} color={color} />
    <Mosque x={1600} y={0} s={0.55 * s} color={color} />
    {[...Array(24)].map((_, i) => (
      <rect key={i} x={i * 85} y={-40 - random(`sk${i}`) * 70} width={80} height={120} fill={color} />
    ))}
  </g>
);

export const Sea: React.FC<{f: number; y: number; color?: string; light?: string}> = ({f, y, color = '#1F6FA8', light = '#5AB0E8'}) => (
  <g>
    <rect x={0} y={y} width={W} height={H - y} fill={color} />
    {[0, 1, 2, 3, 4].map((row) => (
      <path
        key={row}
        d={[...Array(26)]
          .map((_, i) => {
            const xx = i * 80 - ((f * (1 + row * 0.4)) % 80);
            const yy = y + 30 + row * 55 + Math.sin(f / 10 + i + row) * 4;
            return `${i === 0 ? 'M' : 'L'}${xx} ${yy} q 20 -10 40 0`;
          })
          .join(' ')}
        stroke={light}
        strokeWidth={4}
        fill="none"
        opacity={0.6}
      />
    ))}
  </g>
);

/* Renkli cumbalı İstanbul evleri, kayan */
const PALETTE = ['#E9C46A', '#F4A261', '#E76F51', '#8AB17D', '#F1E3D3', '#6D9DC5', '#D4A5A5', '#B5838D'];
export const Houses: React.FC<{offset: number; ground: number; scale?: number}> = ({offset, ground, scale = 1}) => {
  const hw = 280 * scale;
  const first = Math.floor(offset / hw);
  return (
    <g>
      {[...Array(9)].map((_, i) => {
        const idx = first + i;
        const x = i * hw - (offset % hw) - hw;
        const h = (360 + random(`h${idx}`) * 220) * scale;
        const c = PALETTE[((idx % PALETTE.length) + PALETTE.length) % PALETTE.length];
        const top = ground - h;
        return (
          <g key={idx}>
            <rect x={x} y={top} width={hw} height={h} fill={c} stroke={INK} strokeWidth={4} />
            <path d={`M${x - 10} ${top} L${x + hw / 2} ${top - 50 * scale} L${x + hw + 10} ${top} Z`} fill="#A63A2B" stroke={INK} strokeWidth={4} />
            {/* cumba */}
            <rect x={x + hw * 0.2} y={top + 70 * scale} width={hw * 0.6} height={120 * scale} fill="#FFF7E6" stroke={INK} strokeWidth={4} />
            {[0, 1, 2].map((k) => (
              <rect
                key={k}
                x={x + hw * 0.25 + k * hw * 0.18}
                y={top + 90 * scale}
                width={hw * 0.13}
                height={80 * scale}
                fill="#8EC5E8"
                stroke={INK}
                strokeWidth={3}
              />
            ))}
            {[0, 1].map((k) => (
              <rect key={k} x={x + hw * (0.15 + k * 0.5)} y={top + 230 * scale} width={hw * 0.2} height={70 * scale} fill="#8EC5E8" stroke={INK} strokeWidth={3} />
            ))}
            <rect x={x + hw * 0.4} y={ground - 110 * scale} width={hw * 0.2} height={110 * scale} fill="#6B3E26" stroke={INK} strokeWidth={3} />
          </g>
        );
      })}
    </g>
  );
};

export const Road: React.FC<{offset: number; y: number; tracks?: boolean}> = ({offset, y, tracks}) => (
  <g>
    <rect x={0} y={y} width={W} height={H - y} fill="#8C8279" />
    <rect x={0} y={y} width={W} height={14} fill="#B4AA9F" />
    {[...Array(4)].map((_, row) =>
      [...Array(30)].map((__, i) => {
        const sw = 70;
        const xx = i * sw - ((offset + row * 35) % sw);
        return <rect key={`${row}-${i}`} x={xx} y={y + 24 + row * 40} width={sw - 8} height={30} rx={8} fill="#9E958B" stroke="#6F675F" strokeWidth={2} />;
      })
    )}
    {tracks && (
      <>
        <rect x={0} y={y + 95} width={W} height={8} fill="#5B5550" />
        <rect x={0} y={y + 140} width={W} height={8} fill="#5B5550" />
      </>
    )}
  </g>
);

export const SpeedLines: React.FC<{f: number; opacity?: number}> = ({f, opacity = 0.7}) => (
  <g opacity={opacity}>
    {[...Array(14)].map((_, i) => {
      const y = 120 + random(`sl${i}`) * 820;
      const len = 120 + random(`sll${i}`) * 260;
      const x = W - (((f * 70 + random(`slx${i}`) * W) % (W + 400)) - 200);
      return <line key={i} x1={x} y1={y} x2={x + len} y2={y} stroke="#fff" strokeWidth={5} strokeLinecap="round" />;
    })}
  </g>
);

export const Dust: React.FC<{f: number; x: number; y: number; dir?: number}> = ({f, x, y, dir = -1}) => (
  <g>
    {[0, 1, 2, 3, 4].map((i) => {
      const t = ((f + i * 4) % 20) / 20;
      return <circle key={i} cx={x + dir * t * 160} cy={y - t * 30} r={14 + t * 30} fill="#E8DCC8" opacity={(1 - t) * 0.8} />;
    })}
  </g>
);

export const Tram: React.FC<{x: number; y: number}> = ({x, y}) => (
  <g transform={`translate(${x} ${y})`}>
    <line x1={300} y1={-300} x2={380} y2={-430} stroke={INK} strokeWidth={6} />
    <line x1={380} y1={-300} x2={300} y2={-430} stroke={INK} strokeWidth={6} />
    <rect x={20} y={-310} width={560} height={30} rx={10} fill="#8E1B1B" stroke={INK} strokeWidth={4} />
    <rect x={0} y={-285} width={600} height={260} rx={30} fill="#C62828" stroke={INK} strokeWidth={5} />
    <rect x={0} y={-110} width={600} height={30} fill="#F1E3D3" stroke={INK} strokeWidth={3} />
    {[0, 1, 2, 3, 4].map((i) => (
      <rect key={i} x={70 + i * 98} y={-255} width={78} height={110} rx={10} fill="#BFE3F5" stroke={INK} strokeWidth={4} />
    ))}
    <rect x={14} y={-255} width={44} height={150} rx={8} fill="#BFE3F5" stroke={INK} strokeWidth={4} />
    <rect x={110} y={-305} width={200} height={34} rx={6} fill="#111" />
    <text x={210} y={-280} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={26} fill="#FFD60A">
      TAKSİM
    </text>
    <circle cx={14} cy={-60} r={14} fill="#FFF3A0" stroke={INK} strokeWidth={3} />
    {[90, 200, 400, 510].map((wx) => (
      <circle key={wx} cx={wx} cy={-18} r={26} fill="#333" stroke={INK} strokeWidth={4} />
    ))}
  </g>
);

export const SimitCart: React.FC<{x: number; y: number}> = ({x, y}) => (
  <g transform={`translate(${x} ${y})`}>
    <rect x={-150} y={-230} width={300} height={150} rx={10} fill="#D62828" stroke={INK} strokeWidth={5} />
    <rect x={-130} y={-330} width={260} height={110} rx={6} fill="rgba(200,235,255,0.6)" stroke={INK} strokeWidth={5} />
    {[-90, -30, 30, 90].map((sx) => (
      <Simit key={sx} x={sx} y={-275} r={22} />
    ))}
    <rect x={-150} y={-345} width={300} height={20} rx={6} fill="#B71C1C" stroke={INK} strokeWidth={4} />
    <text x={0} y={-140} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={52} fill="#FFF3D6">
      SİMİT
    </text>
    <circle cx={-90} cy={-40} r={40} fill="#444" stroke={INK} strokeWidth={5} />
    <circle cx={90} cy={-40} r={40} fill="#444" stroke={INK} strokeWidth={5} />
    <circle cx={-90} cy={-40} r={10} fill="#999" />
    <circle cx={90} cy={-40} r={10} fill="#999" />
  </g>
);

export const Ferry: React.FC<{x: number; y: number; f: number; smoke?: number}> = ({x, y, f, smoke = 0}) => (
  <g transform={`translate(${x} ${y + Math.sin(f / 12) * 6})`}>
    {smoke > 0 &&
      [0, 1, 2, 3].map((i) => {
        const t = ((f * 1.5 + i * 12) % 48) / 48;
        return <circle key={i} cx={470 - t * 120} cy={-370 - t * 220} r={30 + t * 50} fill="#E5E5E5" opacity={(1 - t) * smoke} />;
      })}
    <rect x={430} y={-370} width={80} height={130} fill="#FFFFFF" stroke={INK} strokeWidth={5} />
    <rect x={430} y={-370} width={80} height={34} fill="#111" />
    <path d="M0 -120 L900 -120 L840 0 L60 0 Z" fill="#FFFFFF" stroke={INK} strokeWidth={6} strokeLinejoin="round" />
    <rect x={30} y={-80} width={840} height={26} fill="#1D3557" />
    <rect x={120} y={-250} width={660} height={130} rx={12} fill="#F7F4EE" stroke={INK} strokeWidth={5} />
    {[...Array(8)].map((_, i) => (
      <circle key={i} cx={170 + i * 80} cy={-185} r={22} fill="#8EC5E8" stroke={INK} strokeWidth={4} />
    ))}
    <line x1={20} y1={-150} x2={900} y2={-150} stroke={INK} strokeWidth={4} />
    {[...Array(12)].map((_, i) => (
      <line key={i} x1={30 + i * 78} y1={-150} x2={30 + i * 78} y2={-120} stroke={INK} strokeWidth={4} />
    ))}
    <text x={450} y={-20} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={38} fill="#1D3557">
      VAPUR
    </text>
  </g>
);

export const Pier: React.FC<{right: number; y: number}> = ({right, y}) => (
  <g>
    <rect x={-20} y={y} width={right + 20} height={44} fill="#9C6B3F" stroke={INK} strokeWidth={5} />
    {[...Array(Math.ceil(right / 60))].map((_, i) => (
      <line key={i} x1={i * 60} y1={y} x2={i * 60} y2={y + 44} stroke="#6B4423" strokeWidth={3} />
    ))}
    {[60, 260, right - 40].map((px) => (
      <rect key={px} x={px - 18} y={y + 44} width={36} height={H - y} fill="#6B4423" stroke={INK} strokeWidth={4} />
    ))}
    <rect x={right - 70} y={y - 40} width={34} height={40} rx={8} fill="#333" />
  </g>
);

/* Çizgi film patlama yazısı */
export const Burst: React.FC<{x: number; y: number; text: string; p: number; color?: string; size?: number; rot?: number}> = ({
  x,
  y,
  text,
  p,
  color = '#FFD60A',
  size = 1,
  rot = -8,
}) => {
  if (p <= 0) return null;
  const sc = p < 0.3 ? (p / 0.3) * 1.2 : 1.2 - Math.min(0.2, (p - 0.3) * 0.6);
  const pts = [...Array(24)]
    .map((_, i) => {
      const r = i % 2 === 0 ? 200 : 130;
      const a = (i / 24) * Math.PI * 2;
      return `${Math.cos(a) * r * 1.3},${Math.sin(a) * r * 0.75}`;
    })
    .join(' ');
  return (
    <g transform={`translate(${x} ${y}) scale(${sc * size}) rotate(${rot})`} opacity={p > 0.85 ? (1 - p) / 0.15 : 1}>
      <polygon points={pts} fill={color} stroke={INK} strokeWidth={8} strokeLinejoin="round" />
      <text x={0} y={30} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={100} fill="#D62828" stroke={INK} strokeWidth={4} paintOrder="stroke">
        {text}
      </text>
    </g>
  );
};

export const Bubble: React.FC<{x: number; y: number; text: string; show: boolean; size?: number}> = ({x, y, text, show, size = 52}) => {
  if (!show) return null;
  const w = text.length * size * 0.55 + 60;
  return (
    <g transform={`translate(${x} ${y})`}>
      <rect x={-w / 2} y={-size - 20} width={w} height={size + 50} rx={40} fill="#fff" stroke={INK} strokeWidth={5} />
      <path d="M-20 28 L-40 70 L10 28 Z" fill="#fff" stroke={INK} strokeWidth={5} strokeLinejoin="round" />
      <rect x={-22} y={20} width={36} height={12} fill="#fff" />
      <text x={0} y={10} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={size} fill={INK}>
        {text}
      </text>
    </g>
  );
};
