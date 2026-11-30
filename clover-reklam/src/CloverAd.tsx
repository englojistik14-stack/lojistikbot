import React from 'react';
import {AbsoluteFill, Audio, interpolate, Sequence, staticFile} from 'remotion';
import {SCENES, XFADE, s} from './theme';
import {BenefitsScene, IntroScene, OutroScene, ProblemScene, ProductScene, ResultScene} from './Scenes';
import manifest from './assets-manifest.json';

const TOTAL = s(30);

const scene = (key: keyof typeof SCENES, El: React.FC, last = false) => {
  const [a, b] = SCENES[key];
  // Her sahne kendi zamanında başlar; bir sonrakiyle XFADE kare örtüşerek yumuşak geçiş yapar.
  const dur = s(b) - s(a) + (last ? 0 : XFADE);
  return (
    <Sequence key={key} from={s(a)} durationInFrames={dur} name={key}>
      <El />
    </Sequence>
  );
};

export const CloverAd: React.FC = () => {
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {scene('intro', IntroScene)}
      {scene('problem', ProblemScene)}
      {scene('product', ProductScene)}
      {scene('benefits', BenefitsScene)}
      {scene('result', ResultScene)}
      {scene('outro', OutroScene, true)}
      {manifest.music && (
        <Audio
          src={staticFile('music.mp3')}
          // İlk 0.5 sn yumuşak giriş, son 2 saniyede (28–30 sn) ses kısılarak biter
          volume={(f) =>
            interpolate(f, [0, s(0.5), TOTAL - s(2), TOTAL], [0, 0.8, 0.8, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            })
          }
        />
      )}
    </AbsoluteFill>
  );
};
