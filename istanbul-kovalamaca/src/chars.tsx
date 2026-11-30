import React from 'react';

const INK = '#2B1D14';

export const Simit: React.FC<{x?: number; y?: number; r?: number}> = ({x = 0, y = 0, r = 22}) => (
  <g transform={`translate(${x} ${y})`}>
    <circle r={r} fill="none" stroke="#B9722E" strokeWidth={r * 0.55} />
    <circle r={r} fill="none" stroke="#D99A4E" strokeWidth={r * 0.3} />
    {[0, 50, 100, 150, 200, 250, 300].map((a) => (
      <ellipse
        key={a}
        cx={Math.cos((a * Math.PI) / 180) * r}
        cy={Math.sin((a * Math.PI) / 180) * r}
        rx={2.5}
        ry={1.5}
        fill="#FFF3D6"
      />
    ))}
  </g>
);

/* ===================== MARTI "FIRFIR" ===================== */
export type MartiPose = 'run' | 'fly' | 'stand' | 'hop';
export const Marti: React.FC<{
  f: number;
  x: number;
  y: number;
  s?: number;
  pose?: MartiPose;
  flip?: boolean;
  simit?: boolean;
  rot?: number;
}> = ({f, x, y, s = 1, pose = 'stand', flip = false, simit = false, rot = 0}) => {
  const run = pose === 'run';
  const a = run ? Math.sin(f * 1.1) * 45 : 0;
  const bob = run ? -Math.abs(Math.sin(f * 1.1)) * 10 : pose === 'hop' ? -Math.abs(Math.sin(f * 0.35)) * 40 : 0;
  const flap = pose === 'fly' ? Math.sin(f * 0.8) * 50 : run ? Math.sin(f * 1.1) * 18 : 0;
  const tucked = pose === 'fly';
  const Leg: React.FC<{dx: number; ang: number}> = ({dx, ang}) => (
    <g transform={`translate(${dx} -75) rotate(${tucked ? 65 : ang})`}>
      <line x1={0} y1={0} x2={0} y2={tucked ? 45 : 75} stroke="#F28C28" strokeWidth={9} strokeLinecap="round" />
      <path d={`M-8 ${tucked ? 45 : 75} L22 ${tucked ? 45 : 75}`} stroke="#F28C28" strokeWidth={9} strokeLinecap="round" />
    </g>
  );
  return (
    <g transform={`translate(${x} ${y}) scale(${flip ? -s : s} ${s}) rotate(${rot})`}>
      <ellipse cx={0} cy={4} rx={55} ry={9} fill="rgba(0,0,0,0.18)" opacity={tucked ? 0 : 1} />
      <Leg dx={-15} ang={a} />
      <Leg dx={15} ang={-a} />
      <g transform={`translate(0 ${bob})`}>
        <path d="M-60 -145 L-118 -172 L-112 -150 L-122 -128 L-60 -120 Z" fill="#5D6B78" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
        <ellipse cx={0} cy={-130} rx={72} ry={56} fill="#FFFFFF" stroke={INK} strokeWidth={5} />
        <g transform={`translate(-8 -150) rotate(${-flap})`}>
          <path d="M0 0 C -30 -12 -95 -4 -120 30 C -85 40 -35 34 0 18 Z" fill="#A9B4BF" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M-70 18 L-120 30" stroke="#3E4851" strokeWidth={8} strokeLinecap="round" />
        </g>
        {/* kırmızı fular */}
        <path d="M22 -175 Q 55 -160 80 -178 L 84 -160 Q 55 -142 20 -158 Z" fill="#D62828" stroke={INK} strokeWidth={3} />
        <circle cx={52} cy={-205} r={42} fill="#FFFFFF" stroke={INK} strokeWidth={5} />
        {/* göz + kaş */}
        <circle cx={68} cy={-214} r={15} fill="#fff" stroke={INK} strokeWidth={3} />
        <circle cx={74} cy={-213} r={7} fill={INK} />
        <circle cx={76} cy={-216} r={2.5} fill="#fff" />
        <path d="M54 -236 Q 70 -244 86 -232" stroke={INK} strokeWidth={5} fill="none" strokeLinecap="round" />
        {/* gaga */}
        <path d="M88 -208 L146 -196 L88 -184 Z" fill="#F5C518" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
        <circle cx={130} cy={-193} r={4.5} fill="#D62828" />
        {simit && <Simit x={150} y={-192} r={24} />}
        {/* lacivert denizci şapkası */}
        <g transform="translate(40 -242) rotate(-14)">
          <path d="M-38 2 Q -30 -38 6 -36 Q 40 -34 38 2 Z" fill="#1D3557" stroke={INK} strokeWidth={4} />
          <rect x={-40} y={-4} width={80} height={11} rx={4} fill="#fff" stroke={INK} strokeWidth={3} />
          <path d="M18 6 L62 14 L20 16 Z" fill="#111" />
          <circle cx={0} cy={-18} r={5} fill="#F5C518" />
        </g>
      </g>
    </g>
  );
};

/* ===================== ÇAKAL "SİNSİ" ===================== */
export type CakalPose = 'run' | 'stand' | 'sneak' | 'dizzy' | 'sit' | 'ball' | 'swim' | 'fly';
const FUR = '#D86A2E';
const FUR_D = '#9C3F14';
const CREAM = '#F6E2BF';

export const Cakal: React.FC<{
  f: number;
  x: number;
  y: number;
  s?: number;
  pose?: CakalPose;
  flip?: boolean;
  fork?: boolean;
  wet?: boolean;
  rot?: number;
  sx?: number;
  surprised?: boolean;
  happy?: boolean;
  simit?: boolean;
}> = ({f, x, y, s = 1, pose = 'stand', flip = false, fork = false, wet = false, rot = 0, sx = 1, surprised = false, happy = false, simit = false}) => {
  if (pose === 'ball') {
    return (
      <g transform={`translate(${x} ${y - 110 * s}) scale(${s}) rotate(${rot})`}>
        <circle r={110} fill={FUR} stroke={INK} strokeWidth={5} />
        <path d="M-60 -40 Q 0 -90 60 -40" stroke={FUR_D} strokeWidth={10} fill="none" />
        <path d="M-40 50 Q 0 80 40 50" stroke={FUR_D} strokeWidth={10} fill="none" />
        <path d="M90 -60 C 150 -100 190 -40 160 -10" fill={FUR} stroke={INK} strokeWidth={4} />
        <g transform="translate(-30 -110) rotate(-20)">
          <path d="M-25 0 L-18 -45 L18 -45 L25 0 Z" fill="#C1121F" stroke={INK} strokeWidth={4} />
        </g>
        <circle cx={20} cy={-10} r={14} fill="#fff" stroke={INK} strokeWidth={3} />
        <path d="M12 -18 L28 -2 M28 -18 L12 -2" stroke={INK} strokeWidth={4} />
      </g>
    );
  }
  const running = pose === 'run' || pose === 'fly';
  const sneak = pose === 'sneak';
  const sit = pose === 'sit';
  const a = running ? Math.sin(f * 1.0) * (pose === 'fly' ? 20 : 48) : sneak ? Math.sin(f * 0.25) * 22 : 0;
  const bob = running ? -Math.abs(Math.sin(f * 1.0)) * 12 : sneak ? -Math.abs(Math.sin(f * 0.25)) * 8 : 0;
  const legLen = sit ? 55 : 120;
  const bodyDrop = sit ? 65 : 0;
  const dizzy = pose === 'dizzy';
  const furCol = wet ? '#B4592A' : FUR;
  const Leg: React.FC<{dx: number; ang: number; back?: boolean}> = ({dx, ang, back}) => (
    <g transform={`translate(${dx} ${-legLen}) rotate(${ang})`}>
      <path d={`M-9 0 L-6 ${legLen} L6 ${legLen} L9 0 Z`} fill={back ? FUR_D : furCol} stroke={INK} strokeWidth={3} />
      <ellipse cx={8} cy={legLen} rx={18} ry={9} fill="#5A2A10" stroke={INK} strokeWidth={3} />
    </g>
  );
  const headTilt = sneak ? 8 : dizzy ? Math.sin(f * 0.3) * 12 : 0;
  return (
    <g transform={`translate(${x} ${y}) scale(${(flip ? -s : s) * sx} ${s}) rotate(${rot})`}>
      {pose !== 'swim' && <ellipse cx={0} cy={4} rx={110 * sx} ry={11} fill="rgba(0,0,0,0.18)" />}
      {pose !== 'swim' && (
        <>
          <Leg dx={-60} ang={-a} back />
          <Leg dx={55} ang={a} back />
          <Leg dx={-45} ang={a} />
          <Leg dx={70} ang={-a} />
        </>
      )}
      <g transform={`translate(0 ${bob + bodyDrop})`}>
        {/* kabarık kuyruk */}
        <g transform={`translate(-85 -165) rotate(${Math.sin(f * 0.4) * 12 + (running ? -15 : 10)})`}>
          <path d="M0 0 C -50 -40 -120 -20 -160 -55 C -150 0 -90 40 0 25 Z" fill={furCol} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M-125 -40 C -140 -45 -152 -50 -160 -55 C -158 -30 -148 -15 -132 -8 Z" fill={CREAM} />
        </g>
        <ellipse cx={0} cy={-165} rx={100} ry={56} fill={furCol} stroke={INK} strokeWidth={5} />
        <ellipse cx={15} cy={-140} rx={62} ry={28} fill={CREAM} />
        {/* mor yelek, sarı düğmeler */}
        <path d="M5 -218 Q 70 -214 96 -168 Q 78 -118 5 -112 Z" fill="#6A2C70" stroke={INK} strokeWidth={4} />
        <circle cx={58} cy={-178} r={6} fill="#F2C14E" />
        <circle cx={60} cy={-150} r={6} fill="#F2C14E" />
        {fork && (
          <g transform="translate(95 -150) rotate(-25)">
            <line x1={0} y1={0} x2={0} y2={-110} stroke="#B8BEC6" strokeWidth={8} strokeLinecap="round" />
            {[-12, 0, 12].map((d) => (
              <line key={d} x1={d} y1={-110} x2={d} y2={-145} stroke="#B8BEC6" strokeWidth={5} strokeLinecap="round" />
            ))}
            <path d="M-14 -110 L14 -110" stroke="#B8BEC6" strokeWidth={6} />
            <circle cx={0} cy={0} r={13} fill={furCol} stroke={INK} strokeWidth={3} />
          </g>
        )}
        {/* baş */}
        <g transform={`translate(100 -225) rotate(${headTilt})`}>
          <path d="M-30 -30 L-48 -118 L4 -48 Z" fill={furCol} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M-30 -42 L-42 -98 L-8 -50 Z" fill={FUR_D} />
          <path d="M6 -40 L26 -122 L40 -38 Z" fill={furCol} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <path d="M12 -44 L26 -100 L33 -44 Z" fill={FUR_D} />
          <ellipse cx={0} cy={0} rx={52} ry={44} fill={furCol} stroke={INK} strokeWidth={5} />
          <path d="M18 -14 Q 112 -10 122 8 Q 92 32 18 28 Z" fill={CREAM} stroke={INK} strokeWidth={4} strokeLinejoin="round" />
          <ellipse cx={120} cy={5} rx={13} ry={10} fill="#1B1B1B" />
          {surprised ? (
            <ellipse cx={80} cy={24} rx={12} ry={10} fill="#5A1010" />
          ) : happy ? (
            <path d="M52 18 Q 82 40 108 18" stroke={INK} strokeWidth={5} fill="#5A1010" />
          ) : (
            <>
              <path d="M48 20 Q 80 32 108 16" stroke={INK} strokeWidth={5} fill="none" strokeLinecap="round" />
              <path d="M70 26 L74 38 L80 27 Z" fill="#fff" stroke={INK} strokeWidth={2} />
            </>
          )}
          {simit && <Simit x={95} y={28} r={20} />}
          {/* göz */}
          {dizzy ? (
            <path d="M-6 -24 L20 0 M20 -24 L-6 0" stroke={INK} strokeWidth={6} strokeLinecap="round" />
          ) : (
            <>
              <ellipse cx={8} cy={-12} rx={16} ry={18} fill="#FFF8C8" stroke={INK} strokeWidth={3} />
              <circle cx={surprised ? 8 : 14} cy={surprised ? -14 : -8} r={surprised ? 5 : 7} fill={INK} />
              {!surprised && !happy && <path d="M-9 -16 Q 8 -36 25 -14 Z" fill={furCol} stroke={INK} strokeWidth={3} />}
              <path d={surprised ? 'M-8 -38 Q 8 -50 26 -40' : 'M-10 -22 Q 10 -30 30 -18'} stroke={INK} strokeWidth={5} fill="none" strokeLinecap="round" />
            </>
          )}
          {/* fes */}
          <g transform="translate(-8 -40) rotate(-14)">
            <path d="M-26 0 L-18 -46 L18 -46 L26 0 Z" fill="#C1121F" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
            <path d="M0 -46 Q 28 -42 30 -10" stroke="#111" strokeWidth={4} fill="none" />
            <circle cx={30} cy={-8} r={6} fill="#111" />
          </g>
          {/* baş dönmesi yıldızları */}
          {dizzy &&
            [0, 1, 2, 3].map((i) => {
              const ang = f * 0.18 + (i * Math.PI) / 2;
              return (
                <g key={i} transform={`translate(${Math.cos(ang) * 85} ${-80 + Math.sin(ang) * 22})`}>
                  <path d="M0 -14 L4 -4 L14 -4 L6 3 L9 13 L0 7 L-9 13 L-6 3 L-14 -4 L-4 -4 Z" fill="#FFD60A" stroke={INK} strokeWidth={2} />
                </g>
              );
            })}
        </g>
        {wet &&
          [0, 1, 2, 3, 4].map((i) => {
            const t = ((f + i * 9) % 30) / 30;
            return <ellipse key={i} cx={-70 + i * 40} cy={-110 + t * 110} rx={6} ry={9} fill="#5AB0E8" opacity={1 - t} />;
          })}
      </g>
    </g>
  );
};
