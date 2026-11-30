import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cakal, Marti, Simit} from './chars';
import {
  Bubble,
  Burst,
  Clouds,
  Dust,
  Ferry,
  H,
  Houses,
  Pier,
  Road,
  Sea,
  SimitCart,
  Skyline,
  Sky,
  SpeedLines,
  Tram,
  W,
} from './bg';

const c = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const lerp = (f: number, a: number, b: number, from: number, to: number) => interpolate(f, [a, b], [from, to], c);
const arc = (p: number, h: number) => -Math.sin(Math.min(1, Math.max(0, p)) * Math.PI) * h;
const burstP = (f: number, at: number, len = 30) => (f < at || f > at + len ? 0 : (f - at) / len);

const Frame: React.FC<{children: React.ReactNode; shake?: number}> = ({children, shake = 0}) => {
  const f = useCurrentFrame();
  const dx = shake ? Math.sin(f * 2.7) * shake : 0;
  const dy = shake ? Math.cos(f * 3.1) * shake : 0;
  return (
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{position: 'absolute', inset: 0}}>
      <g transform={`translate(${dx} ${dy})`}>{children}</g>
    </svg>
  );
};

/* ---------- SAHNE 1 (0–4 sn): Şafakta İstanbul + başlık ---------- */
export const TitleScene: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const title = "İSTANBUL'DA KOVALAMACA";
  const sunY = lerp(f, 0, 100, 760, 520);
  return (
    <Frame>
      <Sky top="#4A6FA5" mid="#F4A582" bottom="#FFD3A5" />
      <circle cx={960} cy={sunY} r={150} fill="#FFE08A" opacity={0.95} />
      <Clouds f={f} y={140} />
      <Skyline y={760} color="#5B3A5E" />
      <Sea f={f} y={760} color="#3C5A8A" light="#F4A582" />
      {/* martı gökyüzünde süzülür */}
      <Marti f={f} x={lerp(f, 0, 110, -200, 2150)} y={480 + Math.sin(f / 8) * 30} s={0.7} pose="fly" />
      {[...title].map((ch, i) => {
        const p = spring({frame: f - 12 - i * 2, fps, config: {damping: 9, stiffness: 140}});
        const x = 960 + (i - (title.length - 1) / 2) * 68;
        return (
          <text
            key={i}
            x={x}
            y={300 - (1 - p) * 300}
            opacity={p}
            textAnchor="middle"
            fontFamily="'Baloo 2', sans-serif"
            fontWeight={800}
            fontSize={120}
            fill={i < 12 ? '#FFD60A' : '#FFFFFF'}
            stroke="#2B1D14"
            strokeWidth={8}
            paintOrder="stroke"
            transform={`rotate(${Math.sin(f / 6 + i) * 3} ${x} 300)`}
          >
            {ch}
          </text>
        );
      })}
      <text
        x={960}
        y={400}
        opacity={lerp(f, 50, 65, 0, 1)}
        textAnchor="middle"
        fontFamily="'Baloo 2', sans-serif"
        fontWeight={700}
        fontSize={54}
        fill="#fff"
        stroke="#2B1D14"
        strokeWidth={5}
        paintOrder="stroke"
      >
        Martı Fırfır & Çakal Sinsi
      </text>
      {/* çakal sağ alttan kafasını uzatır */}
      <Cakal f={f} x={lerp(f, 60, 80, 2150, 1720)} y={1150} s={0.85} pose="stand" fork flip={false} rot={-15} />
    </Frame>
  );
};

/* ---------- SAHNE 2 (4–10 sn): Eminönü, simit kapma, kovalamaca başlar ---------- */
export const EminonuScene: React.FC = () => {
  const f = useCurrentFrame();
  if (f < 112) {
    // A: simit arabası
    const mLandX = 1180;
    const mx = f < 30 ? lerp(f, 0, 30, -100, mLandX) : f < 72 ? mLandX : lerp(f, 72, 92, mLandX, 2250);
    const my = f < 30 ? lerp(f, 0, 30, 150, 700) : f < 72 ? 700 + (f > 40 && f < 46 ? -20 : 0) : lerp(f, 72, 80, 700, 930);
    const mPose = f < 30 ? 'fly' : f < 72 ? 'stand' : 'run';
    const cx = f < 60 ? lerp(f, 15, 58, -250, 620) : f < 72 ? 620 : lerp(f, 72, 110, 620, 2300);
    const cPose = f < 58 ? 'sneak' : f < 72 ? 'stand' : 'run';
    return (
      <Frame>
        <Sky top="#7EC8F2" mid="#BFE6FA" bottom="#E8F6FD" />
        <Clouds f={f + 200} />
        <Skyline y={620} color="#7C8FA6" s={1.1} />
        <Sea f={f} y={620} />
        <rect x={0} y={860} width={W} height={220} fill="#D8CBB5" />
        <rect x={0} y={860} width={W} height={12} fill="#B7A98F" />
        <SimitCart x={1180} y={940} />
        <Marti f={f} x={mx} y={my} s={0.75} pose={mPose} simit={f >= 42} flip={false} />
        <Burst x={1350} y={560} text="HAP!" p={burstP(f, 42, 20)} size={0.45} />
        <Cakal f={f} x={cx} y={950} s={0.85} pose={cPose} fork surprised={f >= 58 && f < 72} />
        <Bubble x={650} y={600} text="Benim o simit!" show={f >= 50 && f < 72} />
        <text x={1260} y={520} fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={140} fill="#D62828" stroke="#2B1D14" strokeWidth={6} paintOrder="stroke" opacity={f >= 58 && f < 72 ? 1 : 0}>
          !
        </text>
        <Burst x={1500} y={700} text="VIIIN!" p={burstP(f, 72, 30)} size={0.7} />
        {f >= 72 && <Dust f={f} x={Math.min(mx, 1900) - 80} y={940} />}
        {f >= 72 && <Dust f={f} x={Math.min(cx, 1900) - 120} y={950} />}
      </Frame>
    );
  }
  // B: Galata Köprüsü'nde koşu (kamera takip eder)
  const g = f - 112;
  const off = g * 38;
  return (
    <Frame>
      <Sky top="#7EC8F2" mid="#BFE6FA" bottom="#E8F6FD" />
      <g transform={`translate(${-(off * 0.15) % 600} 0)`}>
        <Skyline y={600} color="#7C8FA6" />
        <g transform="translate(1920 0)">
          <Skyline y={600} color="#7C8FA6" />
        </g>
      </g>
      <Sea f={f * 3} y={600} />
      {/* köprü korkuluğu + oltacılar */}
      <rect x={0} y={760} width={W} height={14} fill="#556270" />
      <rect x={0} y={860} width={W} height={220} fill="#A8A29A" />
      {[...Array(30)].map((_, i) => {
        const x = i * 80 - (off % 80);
        return <rect key={i} x={x} y={760} width={10} height={100} fill="#556270" />;
      })}
      {[0, 1, 2].map((i) => {
        const x = ((i * 700 - off) % 2100 + 2100) % 2100 - 100;
        return <line key={i} x1={x} y1={800} x2={x + 160} y2={560} stroke="#333" strokeWidth={4} />;
      })}
      <SpeedLines f={f} />
      <Marti f={f} x={1350} y={950} s={0.75} pose="run" simit />
      <Dust f={f} x={1260} y={950} />
      <Cakal f={f} x={620} y={965} s={0.85} pose="run" fork />
      <Dust f={f} x={480} y={965} />
      <Bubble x={1450} y={640} text="Ak ak!" show={g > 20} />
    </Frame>
  );
};

/* ---------- SAHNE 3 (10–16 sn): İstiklal, tramvay ---------- */
export const IstiklalScene: React.FC = () => {
  const f = useCurrentFrame();
  const off = Math.min(f, 100) * 36;
  const tramX = 2100 - Math.max(0, f - 50) * 56;
  const ground = 900;
  // martı tramvayın üstünden atlar
  const jp = (f - 54) / 26;
  const mJump = f >= 54 && f <= 80 ? arc(jp, 430) : 0;
  const mX = f < 100 ? 1320 : 1320 + (f - 100) * 32;
  // çakal çarpar ve geri savrulur
  const hit = 75;
  const cFlyP = (f - hit) / 25;
  const cX = f < hit ? 620 : f < hit + 25 ? lerp(f, hit, hit + 25, 620, 330) : 330;
  const cY = f < hit ? ground : f < hit + 25 ? ground + arc(cFlyP, 260) : ground;
  const cRot = f >= hit && f < hit + 25 ? cFlyP * -360 : 0;
  const shake = f >= hit && f < hit + 14 ? 18 * (1 - (f - hit) / 14) : 0;
  return (
    <Frame shake={shake}>
      <Sky top="#8ECAE6" mid="#CDEBF5" bottom="#F0F9FC" />
      <Clouds f={f} y={110} />
      <Houses offset={off} ground={ground - 40} />
      <Road offset={off} y={ground - 40} tracks />
      {f < 100 && <SpeedLines f={f} opacity={0.5} />}
      <Marti f={f} x={mX} y={ground + 10 + mJump} s={0.72} pose={f >= 54 && f <= 80 ? 'fly' : 'run'} simit />
      <Tram x={tramX} y={ground + 30} />
      <Cakal
        f={f}
        x={cX}
        y={cY + 20}
        s={0.82}
        pose={f < hit ? 'run' : f < hit + 25 ? 'fly' : 'dizzy'}
        fork={f < hit}
        rot={cRot}
        sx={f >= hit && f < hit + 6 ? 0.4 : 1}
        flip={false}
      />
      <Burst x={700} y={560} text="BOM!" p={burstP(f, hit, 32)} size={0.9} />
      <Bubble x={1060} y={520} text="Hı hı hı..." show={f > 30 && f < 70} size={44} />
      <Bubble x={1820} y={560} text="Ak ak!" show={f > 120 && f < 175} />
      {f < hit && <Dust f={f} x={480} y={ground + 20} />}
    </Frame>
  );
};

/* ---------- SAHNE 4 (16–22 sn): Galata merdivenleri, sepet tuzağı ---------- */
const stairY = (x: number) => 360 + (x - 100) * 0.42;
export const StairsScene: React.FC = () => {
  const f = useCurrentFrame();
  const pull = 100;
  // martı merdivenden hoplayarak iner
  const mx = f < 30 ? 120 : f < 92 ? lerp(f, 30, 92, 120, 1000) : f < pull ? 1000 : lerp(f, pull, pull + 18, 1000, 300);
  const my = f < pull ? stairY(mx) : lerp(f, pull, pull + 18, stairY(1000), 220);
  const mPose = f < 30 ? 'stand' : f < 92 ? 'hop' : f < pull ? 'stand' : 'fly';
  // sepet
  const basketX = 1120;
  const stickFall = f >= pull;
  const basketDrop = stickFall ? lerp(f, pull, pull + 6, 0, 1) : 0;
  const basketLift = f >= 132 && f < 142 ? lerp(f, 132, 138, 0, 1) : f >= 142 ? 1 : 0;
  // çakal duvarın arkasında, sonra koşar, kayar ve yuvarlanır
  const cx = f < 112 ? 1560 : f < 130 ? lerp(f, 112, 130, 1560, 1250) : f < 146 ? 1250 : lerp(f, 146, 180, 1250, 2200);
  const cPose = f < 112 ? 'sneak' : f < 130 ? 'run' : f < 146 ? 'stand' : 'ball';
  const cy = cPose === 'ball' ? stairY(cx) + 30 + Math.abs(Math.sin(f * 0.6)) * -40 : f < 112 ? 960 : stairY(cx) + 40;
  const by = stairY(basketX);
  return (
    <Frame>
      <Sky top="#A7D3F2" mid="#E3F1FB" bottom="#FFF4E0" />
      <Houses offset={0} ground={560} scale={0.75} />
      {/* merdiven */}
      <path
        d={`M0 ${stairY(0)} ${[...Array(40)]
          .map((_, i) => {
            const x = i * 50;
            return `L${x} ${stairY(x)} L${x + 50} ${stairY(x)}`;
          })
          .join(' ')} L${W} ${H} L0 ${H} Z`}
        fill="#CFC3B0"
        stroke="#2B1D14"
        strokeWidth={4}
        strokeLinejoin="round"
      />
      <path d={`M0 ${stairY(0) - 70} L${W} ${stairY(W) - 70}`} stroke="#3B3B3B" strokeWidth={8} />
      {[...Array(10)].map((_, i) => (
        <line key={i} x1={i * 200} y1={stairY(i * 200) - 70} x2={i * 200} y2={stairY(i * 200)} stroke="#3B3B3B" strokeWidth={6} />
      ))}
      {/* saklanma duvarı */}
      <Cakal f={f} x={cx} y={cy} s={0.78} pose={cPose} flip={f < 112 || (f >= 112 && f < 146)} rot={cPose === 'ball' ? f * 22 : 0} surprised={f >= 138 && f < 146} />
      {f < 112 && <rect x={1450} y={760} width={360} height={320} fill="#B5651D" stroke="#2B1D14" strokeWidth={5} />}
      {f < 112 && <text x={1630} y={900} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={54} fill="#FFE8C2">BAKKAL</text>}
      {/* ip */}
      {f < pull + 2 && <path d={`M${basketX + 60} ${by - 60} Q ${(basketX + 1460) / 2} ${by + (f >= pull ? -40 : 30)} 1460 860`} stroke="#5A3A1A" strokeWidth={4} fill="none" />}
      {/* yem simit */}
      {f < 96 && <Simit x={basketX} y={by - 20} r={24} />}
      {/* sepet */}
      <g transform={`translate(${basketX} ${by - 150 * (1 - basketDrop) * (1 - basketLift) - basketLift * 160}) rotate(${stickFall ? 0 : -25} -80 150)`}>
        <path d="M-100 0 L-80 -140 L80 -140 L100 0 Z" fill="#C8903E" stroke="#2B1D14" strokeWidth={5} />
        {[...Array(6)].map((_, i) => (
          <line key={i} x1={-90 + i * 36} y1={0} x2={-74 + i * 30} y2={-140} stroke="#8A5A1E" strokeWidth={4} />
        ))}
        {[1, 2, 3].map((i) => (
          <line key={i} x1={-98 + i * 4} y1={-i * 35} x2={98 - i * 4} y2={-i * 35} stroke="#8A5A1E" strokeWidth={4} />
        ))}
      </g>
      {!stickFall && <line x1={basketX + 60} y1={by} x2={basketX + 60} y2={by - 60} stroke="#6B4423" strokeWidth={8} />}
      <Marti f={f} x={mx} y={my} s={0.62} pose={mPose} simit={f >= 96} flip={f >= pull} />
      <Bubble x={1500} y={640} text="Hehehe..." show={f > 10 && f < 90} />
      <Burst x={basketX} y={by - 250} text="ŞAK!" p={burstP(f, pull + 5, 22)} size={0.55} />
      <text x={1170} y={by - 240} fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={130} fill="#2B1D14" opacity={f >= 138 && f < 148 ? 1 : 0}>
        ?
      </text>
      <Burst x={1500} y={300} text="TANGIR TUNGUR!" p={burstP(f, 148, 32)} size={0.55} color="#FFB703" />
      <Bubble x={420} y={130} text="Ak ak!" show={f > 120} />
    </Frame>
  );
};

/* ---------- SAHNE 5 (22–27 sn): Vapur iskelesi ---------- */
export const FerryScene: React.FC = () => {
  const f = useCurrentFrame();
  const seaY = 740;
  const ferryX = 820 + f * 3.2;
  const deck = seaY - 150;
  const mx = f < 30 ? lerp(f, 0, 30, -150, ferryX + 200) : ferryX + 200;
  const my = f < 30 ? lerp(f, 0, 30, 120, deck) : deck + Math.sin(f / 12) * 6;
  const jumpStart = 55;
  const jumpEnd = 85;
  const cx = f < jumpStart ? lerp(f, 15, jumpStart, -250, 470) : f < jumpEnd ? lerp(f, jumpStart, jumpEnd, 470, 800) : 800;
  const cy = f < jumpStart ? seaY - 20 : f < jumpEnd ? lerp(f, jumpStart, jumpEnd, seaY - 20, seaY + 80) + arc((f - jumpStart) / (jumpEnd - jumpStart), 260) : seaY + 60;
  const splash = burstP(f, jumpEnd, 30);
  return (
    <Frame>
      <Sky top="#6FB3E0" mid="#BFE0F5" bottom="#E9F5FC" />
      <Clouds f={f} y={120} />
      <Skyline y={560} color="#8A9BB0" s={0.8} />
      <Sea f={f} y={seaY - 160} color="#2A7AB8" light="#8FD0F5" />
      <Ferry x={ferryX} y={seaY} f={f} smoke={f >= 95 ? 1 : 0.4} />
      <Pier right={560} y={seaY - 20} />
      <Marti f={f} x={mx} y={my} s={0.6} pose={f < 30 ? 'fly' : 'stand'} simit />
      {f < jumpEnd ? (
        <Cakal f={f} x={cx} y={cy} s={0.8} pose={f < jumpStart ? 'run' : 'fly'} fork rot={f >= jumpStart ? lerp(f, jumpStart, jumpEnd, -10, 40) : 0} surprised={f > 70} />
      ) : (
        f > 105 && (
          <g transform={`translate(800 ${seaY + 20 + Math.sin(f / 6) * 6})`}>
            <Cakal f={f} x={0} y={60} s={0.8} pose="swim" wet />
            <rect x={-200} y={-30} width={420} height={140} fill="#2A7AB8" />
          </g>
        )
      )}
      {splash > 0 &&
        [...Array(12)].map((_, i) => {
          const a = (-Math.PI * (i + 1)) / 13;
          return <circle key={i} cx={800 + Math.cos(a) * splash * 260} cy={seaY - 10 + Math.sin(a) * splash * 300 + splash * splash * 200} r={18 * (1 - splash) + 6} fill="#BDE6FF" stroke="#2B1D14" strokeWidth={2} />;
        })}
      <Burst x={800} y={430} text="ŞLAAP!" p={splash} size={0.8} color="#8FD0F5" />
      <Burst x={1500} y={170} text="DÜÜÜT!" p={burstP(f, 95, 40)} size={0.6} color="#FFFFFF" rot={6} />
      <Bubble x={ferryX + 420} y={deck - 260} text="Ak ak ak!" show={f > 100} />
      <Bubble x={430} y={420} text="Vapuru kaçırma!" show={f > 22 && f < 55} size={44} />
    </Frame>
  );
};

/* ---------- SAHNE 6 (27–30 sn): Gün batımında barış + iris kapanış ---------- */
export const EndScene: React.FC = () => {
  const f = useCurrentFrame();
  const mx = f < 22 ? lerp(f, 0, 22, 1900, 1080) : 1080;
  const my = f < 22 ? lerp(f, 0, 22, 150, 720) : 720;
  const give = f >= 30;
  const iris = lerp(f, 64, 88, 1300, 0);
  return (
    <Frame>
      <defs>
        <mask id="iris">
          <rect width={W} height={H} fill="black" />
          <circle cx={900} cy={560} r={iris} fill="white" />
        </mask>
      </defs>
      <rect width={W} height={H} fill="#000" />
      <g mask="url(#iris)">
        <Sky top="#3D2C5E" mid="#E76F51" bottom="#F4A261" />
        <circle cx={1500} cy={620} r={130} fill="#FFB347" />
        <Skyline y={620} color="#3B2440" />
        <Sea f={f} y={620} color="#7A3E5C" light="#F4A261" />
        <Pier right={1400} y={720} />
        <Cakal f={f} x={760} y={725} s={0.85} pose="sit" wet={!give} happy={f >= 40} simit={f >= 40} />
        <Marti f={f} x={mx} y={my} s={0.65} pose={f < 22 ? 'fly' : 'stand'} flip simit={!give} />
        {give && f < 40 && <Simit x={lerp(f, 30, 40, 1000, 860)} y={lerp(f, 30, 40, 590, 530)} r={22} />}
        <Bubble x={1150} y={430} text="Yarısı senin!" show={f > 22 && f < 46} size={46} />
        <text
          x={960}
          y={230}
          textAnchor="middle"
          fontFamily="'Baloo 2', sans-serif"
          fontWeight={800}
          fontSize={130}
          fill="#FFD60A"
          stroke="#2B1D14"
          strokeWidth={8}
          paintOrder="stroke"
          opacity={lerp(f, 44, 54, 0, 1)}
        >
          SON... şimdilik!
        </text>
      </g>
    </Frame>
  );
};
