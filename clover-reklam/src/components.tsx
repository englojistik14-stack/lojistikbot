import React from 'react';
import {AbsoluteFill, Img, interpolate, random, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, FONTS, XFADE} from './theme';
import manifest from './assets-manifest.json';

/* ---------- Sahne sarmalayıcı: yumuşak fade giriş/çıkış ---------- */
export const SceneFade: React.FC<{children: React.ReactNode; isLast?: boolean; isFirst?: boolean; bg?: string}> = ({
  children,
  isLast,
  isFirst,
  bg,
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const fadeIn = isFirst ? 1 : interpolate(frame, [0, XFADE], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const fadeOut = isLast
    ? 1
    : interpolate(frame, [durationInFrames - XFADE, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{opacity: Math.min(fadeIn, fadeOut), background: bg}}>{children}</AbsoluteFill>;
};

/* ---------- Kayarak + fade ile beliren metin ---------- */
export const RevealText: React.FC<{
  children: React.ReactNode;
  delay?: number;
  from?: number;
  style?: React.CSSProperties;
}> = ({children, delay = 0, from = 60, style}) => {
  const frame = useCurrentFrame() - delay;
  const p = interpolate(frame, [0, 22], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const ease = 1 - Math.pow(1 - p, 3);
  return (
    <div style={{opacity: ease, transform: `translateY(${(1 - ease) * from}px)`, filter: `blur(${(1 - ease) * 8}px)`, ...style}}>
      {children}
    </div>
  );
};

export const Headline: React.FC<{children: React.ReactNode; color?: string; size?: number; style?: React.CSSProperties}> = ({
  children,
  color = COLORS.ink,
  size = 92,
  style,
}) => (
  <div
    style={{
      fontFamily: FONTS.serif,
      fontWeight: 600,
      fontSize: size,
      lineHeight: 1.15,
      color,
      textAlign: 'center',
      padding: '0 90px',
      letterSpacing: '-0.5px',
      ...style,
    }}
  >
    {children}
  </div>
);

/* ---------- Yonca ikonu (4 kalp yaprak) ---------- */
export const CloverIcon: React.FC<{size?: number; color?: string; accent?: string}> = ({
  size = 300,
  color = COLORS.green,
  accent = COLORS.gold,
}) => {
  const heart = 'M0 0 C -6 -14, -30 -22, -36 -44 C -42 -66, -20 -80, 0 -62 C 20 -80, 42 -66, 36 -44 C 30 -22, 6 -14, 0 0 Z';
  return (
    <svg width={size} height={size} viewBox="-100 -100 200 200">
      <defs>
        <linearGradient id="leafGrad" x1="0" y1="-1" x2="0" y2="0">
          <stop offset="0%" stopColor="#6CCB78" />
          <stop offset="100%" stopColor={color} />
        </linearGradient>
      </defs>
      {[0, 90, 180, 270].map((r) => (
        <path key={r} d={heart} fill="url(#leafGrad)" transform={`rotate(${r + 45})`} stroke={COLORS.greenDark} strokeWidth={1.5} />
      ))}
      <path d="M0 0 Q 10 40 30 80" stroke={COLORS.greenDark} strokeWidth={6} fill="none" strokeLinecap="round" />
      <circle r={7} fill={accent} />
    </svg>
  );
};

/* ---------- Parıltı (yıldız) ---------- */
export const Sparkle: React.FC<{x: number; y: number; size: number; delay: number; color?: string}> = ({
  x,
  y,
  size,
  delay,
  color = COLORS.gold,
}) => {
  const frame = useCurrentFrame();
  const t = ((frame - delay) % 45) / 45;
  const scale = frame < delay ? 0 : Math.sin(t * Math.PI);
  return (
    <svg
      width={size}
      height={size}
      viewBox="-50 -50 100 100"
      style={{position: 'absolute', left: x - size / 2, top: y - size / 2, transform: `scale(${scale}) rotate(${t * 90}deg)`, opacity: scale}}
    >
      <path d="M0 -50 Q 6 -6 50 0 Q 6 6 0 50 Q -6 6 -50 0 Q -6 -6 0 -50 Z" fill={color} />
      <circle r={8} fill="#fff" />
    </svg>
  );
};

/* ---------- Yaprak + ışık parçacıkları ---------- */
const Leaf: React.FC<{size: number; color: string}> = ({size, color}) => (
  <svg width={size} height={size} viewBox="-50 -50 100 100">
    <path d="M0 -45 C 30 -30, 35 15, 0 45 C -35 15, -30 -30, 0 -45 Z" fill={color} />
    <path d="M0 -40 L0 40" stroke="rgba(255,255,255,0.45)" strokeWidth={3} />
  </svg>
);

export const Particles: React.FC<{seed: string; leaves?: number; lights?: number; intensity?: number; rise?: boolean}> = ({
  seed,
  leaves = 14,
  lights = 40,
  intensity = 1,
  rise = false,
}) => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{pointerEvents: 'none', overflow: 'hidden'}}>
      {new Array(lights).fill(0).map((_, i) => {
        const x = random(`${seed}-lx-${i}`) * width;
        const speed = 0.6 + random(`${seed}-ls-${i}`) * 1.6;
        const y0 = random(`${seed}-ly-${i}`) * height;
        const y = rise ? ((y0 - frame * speed * 2) % height + height) % height : y0 + Math.sin(frame / 25 + i) * 20;
        const r = 3 + random(`${seed}-lr-${i}`) * 9;
        const tw = 0.35 + 0.65 * Math.abs(Math.sin(frame / (12 + (i % 7)) + i));
        const gold = i % 3 === 0;
        return (
          <div
            key={`l${i}`}
            style={{
              position: 'absolute',
              left: x + Math.sin(frame / 40 + i) * 15,
              top: y,
              width: r * 2,
              height: r * 2,
              borderRadius: '50%',
              background: gold ? COLORS.gold : '#FFFDF5',
              boxShadow: `0 0 ${r * 4}px ${r * 1.5}px ${gold ? 'rgba(201,162,39,0.55)' : 'rgba(255,253,240,0.8)'}`,
              opacity: tw * intensity,
            }}
          />
        );
      })}
      {new Array(leaves).fill(0).map((_, i) => {
        const x0 = random(`${seed}-x-${i}`) * width;
        const speed = 1.2 + random(`${seed}-s-${i}`) * 2;
        const size = 40 + random(`${seed}-z-${i}`) * 70;
        const yStart = -150 - random(`${seed}-y-${i}`) * height;
        const y = yStart + frame * speed * 3;
        const yy = ((y % (height + 300)) + height + 300) % (height + 300) - 150;
        const rot = frame * (1 + (i % 3)) + i * 40;
        const sway = Math.sin(frame / 20 + i) * 50;
        return (
          <div
            key={`f${i}`}
            style={{position: 'absolute', left: x0 + sway, top: yy, transform: `rotate(${rot}deg)`, opacity: 0.85 * intensity}}
          >
            <Leaf size={size} color={i % 4 === 0 ? '#7FCC86' : i % 4 === 1 ? COLORS.greenDark : COLORS.green} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/* ---------- Ürün: assets/product.png varsa onu, yoksa SVG şişe yer tutucu ---------- */
export const Product: React.FC<{height?: number}> = ({height = 900}) => {
  if (manifest.product) {
    return <Img src={staticFile('product.png')} style={{height, objectFit: 'contain', filter: 'drop-shadow(0 40px 60px rgba(0,0,0,0.25))'}} />;
  }
  const w = height * 0.5;
  return (
    <svg width={w} height={height} viewBox="0 0 250 500" style={{filter: 'drop-shadow(0 40px 50px rgba(31,42,33,0.28))'}}>
      <defs>
        <linearGradient id="glass" x1="0" x2="1">
          <stop offset="0" stopColor="#2E8A3B" />
          <stop offset="0.45" stopColor="#4DB75B" />
          <stop offset="0.6" stopColor="#8FDC98" />
          <stop offset="1" stopColor="#2C7A38" />
        </linearGradient>
        <linearGradient id="cap" x1="0" x2="1">
          <stop offset="0" stopColor="#9C7A12" />
          <stop offset="0.5" stopColor="#F1D57A" />
          <stop offset="1" stopColor="#A8841A" />
        </linearGradient>
      </defs>
      <rect x="92" y="10" width="66" height="34" rx="6" fill="#E9E1D2" />
      <rect x="80" y="40" width="90" height="70" rx="10" fill="url(#cap)" />
      <rect x="100" y="108" width="50" height="22" fill="#2C7A38" />
      <rect x="25" y="125" width="200" height="360" rx="44" fill="url(#glass)" />
      <rect x="45" y="140" width="22" height="320" rx="11" fill="rgba(255,255,255,0.28)" />
      <rect x="50" y="225" width="150" height="170" rx="12" fill={COLORS.cream} />
      <g transform="translate(125 270) scale(0.32)">
        {[0, 90, 180, 270].map((r) => (
          <path
            key={r}
            d="M0 0 C -6 -14, -30 -22, -36 -44 C -42 -66, -20 -80, 0 -62 C 20 -80, 42 -66, 36 -44 C 30 -22, 6 -14, 0 0 Z"
            fill={COLORS.green}
            transform={`rotate(${r + 45})`}
          />
        ))}
      </g>
      <text x="125" y="335" textAnchor="middle" fontFamily={FONTS.serif} fontWeight={600} fontSize="26" fill={COLORS.ink}>
        Clover
      </text>
      <text x="125" y="362" textAnchor="middle" fontFamily={FONTS.sans} fontWeight={600} fontSize="12" letterSpacing="5" fill={COLORS.gold}>
        BEAUTY
      </text>
      <text x="125" y="382" textAnchor="middle" fontFamily={FONTS.sans} fontSize="9" letterSpacing="1.5" fill="#6B6B5E">
        GLOW SERUM · 30 ml
      </text>
    </svg>
  );
};

/* ---------- Logo: assets/logo.png varsa onu, yoksa yonca + yazı ---------- */
export const Logo: React.FC<{size?: number}> = ({size = 320}) => {
  if (manifest.logo) {
    return <Img src={staticFile('logo.png')} style={{width: size * 1.6, objectFit: 'contain'}} />;
  }
  return (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <CloverIcon size={size} />
      <div style={{fontFamily: FONTS.serif, fontWeight: 600, fontSize: size * 0.36, color: COLORS.ink, marginTop: -10}}>Clover</div>
      <div style={{fontFamily: FONTS.sans, fontWeight: 600, fontSize: size * 0.1, letterSpacing: size * 0.05, color: COLORS.gold}}>
        BEAUTY
      </div>
    </div>
  );
};

/* ---------- Gülümseyen yüz yer tutucu illüstrasyonu ---------- */
export const SmilingFace: React.FC<{size?: number; glow?: number; tired?: boolean}> = ({size = 700, glow = 1, tired = false}) => {
  const skin = tired ? '#C9B8A8' : '#F2C9A6';
  const cheek = tired ? 'rgba(0,0,0,0)' : `rgba(240,128,128,${0.45 * glow})`;
  return (
    <svg width={size} height={size * 1.15} viewBox="0 0 400 460">
      <defs>
        <radialGradient id={tired ? 'skinT' : 'skinG'} cx="0.4" cy="0.35" r="0.7">
          <stop offset="0" stopColor={tired ? '#D6C7B8' : '#FFE3CC'} />
          <stop offset="1" stopColor={skin} />
        </radialGradient>
      </defs>
      {/* saç */}
      <path d="M60 210 C 40 60, 360 60, 340 210 L 350 420 C 300 440, 100 440, 50 420 Z" fill={tired ? '#5B4A42' : '#6B3F2A'} />
      {/* boyun */}
      <rect x="165" y="330" width="70" height="90" fill={skin} />
      <path d="M90 460 C 110 400, 290 400, 310 460 Z" fill={tired ? '#9AA39B' : COLORS.green} />
      {/* yüz */}
      <ellipse cx="200" cy="225" rx="122" ry="148" fill={`url(#${tired ? 'skinT' : 'skinG'})`} />
      {/* kahkül */}
      <path d="M76 205 C 66 55, 334 55, 324 205 C 300 135, 240 115, 205 135 C 165 112, 105 130, 76 205 Z" fill={tired ? '#5B4A42' : '#6B3F2A'} />
      {/* yanaklar */}
      <ellipse cx="128" cy="265" rx="30" ry="18" fill={cheek} />
      <ellipse cx="272" cy="265" rx="30" ry="18" fill={cheek} />
      {/* gözler */}
      {tired ? (
        <>
          <path d="M120 222 Q 150 232 180 222" stroke="#3A2E2A" strokeWidth="6" fill="none" strokeLinecap="round" />
          <path d="M220 222 Q 250 232 280 222" stroke="#3A2E2A" strokeWidth="6" fill="none" strokeLinecap="round" />
          <path d="M125 240 Q 150 250 175 240" stroke="rgba(90,70,80,0.35)" strokeWidth="5" fill="none" />
          <path d="M225 240 Q 250 250 275 240" stroke="rgba(90,70,80,0.35)" strokeWidth="5" fill="none" />
        </>
      ) : (
        <>
          <path d="M120 228 Q 150 200 180 228" stroke="#3A2E2A" strokeWidth="7" fill="none" strokeLinecap="round" />
          <path d="M220 228 Q 250 200 280 228" stroke="#3A2E2A" strokeWidth="7" fill="none" strokeLinecap="round" />
        </>
      )}
      {/* burun */}
      <path d="M200 240 Q 192 275 205 282" stroke={tired ? '#A89585' : '#D9A07E'} strokeWidth="5" fill="none" strokeLinecap="round" />
      {/* ağız */}
      {tired ? (
        <path d="M168 322 Q 200 314 232 322" stroke="#8C5E58" strokeWidth="7" fill="none" strokeLinecap="round" />
      ) : (
        <path d="M155 310 Q 200 360 245 310 Q 200 330 155 310 Z" fill="#C8505A" stroke="#A23A45" strokeWidth="3" />
      )}
      {/* ışıltı */}
      {!tired && (
        <>
          <ellipse cx="150" cy="160" rx="40" ry="14" fill={`rgba(255,255,255,${0.35 * glow})`} transform="rotate(-20 150 160)" />
          <ellipse cx="282" cy="238" rx="12" ry="7" fill={`rgba(255,255,255,${0.6 * glow})`} />
        </>
      )}
    </svg>
  );
};
