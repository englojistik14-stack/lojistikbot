import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS, FONTS, INSTAGRAM} from './theme';
import {CloverIcon, Headline, Logo, Particles, Product, RevealText, SceneFade, SmilingFace, Sparkle} from './components';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* Sahne 1 (0–3 sn): siyahtan açılış, dönen yonca + parıltı, "Clover Beauty" */
export const IntroScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const fromBlack = interpolate(frame, [0, 25], [0, 1], clamp);
  const pop = spring({frame: frame - 5, fps, config: {damping: 12, mass: 0.8}});
  const rot = interpolate(frame, [0, 90], [-180, 30]);
  const halo = interpolate(frame, [10, 50], [0, 1], clamp);
  return (
    <SceneFade isFirst bg="#000">
      <AbsoluteFill style={{opacity: fromBlack, background: `radial-gradient(circle at 50% 45%, #163A1C 0%, #050805 70%)`}} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: fromBlack}}>
        <div
          style={{
            position: 'absolute',
            width: 720,
            height: 720,
            borderRadius: '50%',
            top: 500,
            background: 'radial-gradient(circle, rgba(201,162,39,0.45) 0%, rgba(63,163,77,0.15) 40%, transparent 70%)',
            transform: `scale(${0.6 + halo * 0.5})`,
            opacity: halo,
          }}
        />
        <div style={{position: 'absolute', top: 610, transform: `scale(${pop}) rotate(${rot}deg)`}}>
          <CloverIcon size={500} />
        </div>
        <Sparkle x={330} y={640} size={90} delay={18} />
        <Sparkle x={770} y={760} size={70} delay={28} />
        <Sparkle x={700} y={1080} size={110} delay={38} />
        <Sparkle x={380} y={1030} size={60} delay={48} />
        <div style={{position: 'absolute', top: 1220, width: '100%'}}>
          <RevealText delay={30}>
            <Headline color={COLORS.cream} size={128}>
              Clover <span style={{color: COLORS.gold, fontStyle: 'italic'}}>Beauty</span>
            </Headline>
          </RevealText>
        </div>
      </AbsoluteFill>
      <Particles seed="intro" leaves={0} lights={30} intensity={fromBlack * 0.8} />
    </SceneFade>
  );
};

/* Sahne 2 (3–8 sn): problem – yorgun, mat cilt, soluk ton */
export const ProblemScene: React.FC = () => {
  const frame = useCurrentFrame();
  const drift = interpolate(frame, [0, 150], [1.0, 1.08]);
  const dull = interpolate(frame, [0, 60], [0.6, 0.15], clamp);
  return (
    <SceneFade bg="#B9B4AC">
      <AbsoluteFill style={{background: 'linear-gradient(180deg, #CFCAC2 0%, #A9A49C 100%)', filter: `saturate(${dull})`}}>
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
          <div style={{transform: `scale(${drift}) translateY(-120px)`, filter: `saturate(${dull}) brightness(0.92) contrast(0.85)`}}>
            <SmilingFace size={760} tired />
          </div>
        </AbsoluteFill>
      </AbsoluteFill>
      {/* mat, kirli gri sis */}
      <AbsoluteFill style={{background: 'rgba(120,115,108,0.25)', mixBlendMode: 'multiply'}} />
      <AbsoluteFill style={{justifyContent: 'flex-end', paddingBottom: 260}}>
        <RevealText delay={15}>
          <Headline color="#3B3A36" size={96}>
            Cildin yorgun mu
            <br />
            görünüyor?
          </Headline>
        </RevealText>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* Sahne 3 (8–15 sn): ürün ekrana kayarak girer, yaprak + ışık parçacıkları */
export const ProductScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const slide = spring({frame: frame - 6, fps, config: {damping: 16, stiffness: 90}});
  const x = interpolate(slide, [0, 1], [1100, 0]);
  const tilt = interpolate(slide, [0, 1], [18, 0]);
  const float = Math.sin(frame / 18) * 14;
  const glow = interpolate(frame, [20, 60], [0, 1], clamp);
  return (
    <SceneFade bg={COLORS.cream}>
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% 42%, #FFFFFF 0%, ${COLORS.cream} 55%, #E9DFCC 100%)`}} />
      <Particles seed="product" leaves={16} lights={45} intensity={glow} />
      <AbsoluteFill style={{alignItems: 'center'}}>
        <div
          style={{
            position: 'absolute',
            top: 380,
            width: 760,
            height: 760,
            borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(201,162,39,0.35) 0%, rgba(63,163,77,0.18) 45%, transparent 70%)',
            opacity: glow,
          }}
        />
        <div style={{position: 'absolute', top: 240, transform: `translateX(${x}px) translateY(${float}px) rotate(${tilt}deg)`}}>
          <Product height={950} />
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{justifyContent: 'flex-end', paddingBottom: 230}}>
        <RevealText delay={35}>
          <div style={{fontFamily: FONTS.sans, fontWeight: 600, fontSize: 30, letterSpacing: 10, color: COLORS.gold, textAlign: 'center', marginBottom: 24}}>
            YENİ
          </div>
          <Headline color={COLORS.ink} size={92}>
            Doğadan ilham alan <span style={{color: COLORS.green, fontStyle: 'italic'}}>formül.</span>
          </Headline>
        </RevealText>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* Sahne 4 (15–22 sn): üç rozet tek tek belirir */
const BadgeIcon: React.FC<{kind: 'drop' | 'shine' | 'leaf'}> = ({kind}) => (
  <svg width={110} height={110} viewBox="-50 -50 100 100">
    <circle r={48} fill={COLORS.green} />
    {kind === 'drop' && <path d="M0 -28 C 14 -8, 22 4, 22 14 A 22 22 0 0 1 -22 14 C -22 4, -14 -8, 0 -28 Z" fill={COLORS.cream} />}
    {kind === 'shine' && <path d="M0 -30 Q 5 -5 30 0 Q 5 5 0 30 Q -5 5 -30 0 Q -5 -5 0 -30 Z" fill={COLORS.gold} />}
    {kind === 'leaf' && (
      <>
        <path d="M-20 22 C -24 -10, 0 -28, 26 -26 C 26 4, 8 26, -20 22 Z" fill={COLORS.cream} />
        <path d="M-20 22 L 14 -12" stroke={COLORS.green} strokeWidth={4} />
      </>
    )}
  </svg>
);

export const BenefitsScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const items: {label: string; kind: 'drop' | 'shine' | 'leaf'; at: number}[] = [
    {label: 'Nemlendirir', kind: 'drop', at: 20},
    {label: 'Işıltı verir', kind: 'shine', at: 70},
    {label: 'Doğal içerik', kind: 'leaf', at: 120},
  ];
  return (
    <SceneFade bg={COLORS.cream}>
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${COLORS.cream} 0%, #EFE6D4 100%)`}} />
      <Particles seed="benefits" leaves={8} lights={25} intensity={0.6} />
      <AbsoluteFill style={{alignItems: 'center', paddingTop: 230}}>
        <RevealText>
          <div style={{transform: 'scale(0.55)', marginBottom: -110, marginTop: -100}}>
            <Product height={620} />
          </div>
        </RevealText>
        <div style={{display: 'flex', flexDirection: 'column', gap: 54, marginTop: 40}}>
          {items.map((it, i) => {
            const p = spring({frame: frame - it.at, fps, config: {damping: 13, stiffness: 110}});
            const x = interpolate(p, [0, 1], [i % 2 === 0 ? -900 : 900, 0]);
            return (
              <div
                key={it.label}
                style={{
                  transform: `translateX(${x}px) scale(${0.7 + 0.3 * p})`,
                  opacity: p,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 36,
                  width: 780,
                  padding: '28px 40px',
                  borderRadius: 999,
                  background: '#FFFFFF',
                  border: `4px solid ${COLORS.gold}`,
                  boxShadow: '0 20px 50px rgba(63,163,77,0.18)',
                }}
              >
                <BadgeIcon kind={it.kind} />
                <div style={{fontFamily: FONTS.sans, fontWeight: 600, fontSize: 64, color: COLORS.ink}}>{it.label}</div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* Sahne 5 (22–27 sn): renkler canlanır, ışıltılı cilt, gülümseyen yüz */
export const ResultScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const vivid = interpolate(frame, [0, 40], [0.3, 1.15], clamp);
  const glow = interpolate(frame, [10, 60], [0, 1], clamp);
  const pop = spring({frame, fps, config: {damping: 14}});
  return (
    <SceneFade bg={COLORS.cream}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 38%, #FFF8E1 0%, #DDF0D9 45%, ${COLORS.green} 130%)`,
          filter: `saturate(${vivid})`,
        }}
      />
      <AbsoluteFill style={{alignItems: 'center'}}>
        <div
          style={{
            position: 'absolute',
            top: 180,
            width: 900,
            height: 900,
            borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(255,240,190,0.9) 0%, rgba(201,162,39,0.25) 45%, transparent 70%)',
            opacity: glow,
          }}
        />
        <div style={{position: 'absolute', top: 200, transform: `scale(${0.9 + 0.1 * pop})`, filter: `saturate(${vivid})`}}>
          <SmilingFace size={720} glow={glow} />
        </div>
      </AbsoluteFill>
      <Sparkle x={250} y={420} size={90} delay={20} />
      <Sparkle x={840} y={560} size={110} delay={30} />
      <Sparkle x={790} y={980} size={70} delay={42} />
      <Sparkle x={290} y={900} size={80} delay={55} />
      <Particles seed="result" leaves={10} lights={50} intensity={glow} rise />
      <AbsoluteFill style={{justifyContent: 'flex-end', paddingBottom: 240}}>
        <RevealText delay={25}>
          <Headline color={COLORS.ink} size={100}>
            Doğal ışıltın,
            <br />
            <span style={{color: COLORS.greenDark, fontStyle: 'italic'}}>her gün seninle.</span>
          </Headline>
        </RevealText>
      </AbsoluteFill>
    </SceneFade>
  );
};

/* Sahne 6 (27–30 sn): logo, Instagram hesabı, çağrı */
export const OutroScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pop = spring({frame: frame - 4, fps, config: {damping: 12}});
  const pulse = 1 + Math.sin(frame / 6) * 0.03;
  return (
    <SceneFade isLast bg={COLORS.cream}>
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% 40%, #FFFFFF 0%, ${COLORS.cream} 60%, #EADFC9 100%)`}} />
      <Particles seed="outro" leaves={6} lights={30} intensity={0.7} />
      <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', gap: 70}}>
        <div style={{transform: `scale(${pop})`}}>
          <Logo size={340} />
        </div>
        <RevealText delay={14}>
          <div style={{fontFamily: FONTS.sans, fontWeight: 500, fontSize: 52, color: COLORS.greenDark, textAlign: 'center'}}>
            {INSTAGRAM}
          </div>
        </RevealText>
        <RevealText delay={24}>
          <div
            style={{
              transform: `scale(${pulse})`,
              fontFamily: FONTS.sans,
              fontWeight: 600,
              fontSize: 50,
              color: '#FFFFFF',
              background: `linear-gradient(90deg, ${COLORS.green}, ${COLORS.greenDark})`,
              padding: '34px 64px',
              borderRadius: 999,
              border: `4px solid ${COLORS.gold}`,
              boxShadow: '0 20px 50px rgba(63,163,77,0.35)',
            }}
          >
            Hemen keşfet – linki takip et
          </div>
        </RevealText>
      </AbsoluteFill>
    </SceneFade>
  );
};
