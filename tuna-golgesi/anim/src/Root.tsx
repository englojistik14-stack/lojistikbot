import React from 'react';
import {AbsoluteFill, Composition, continueRender, delayRender, Sequence} from 'remotion';
import '@fontsource/cinzel/600.css';
import '@fontsource/cinzel/700.css';
import '@fontsource/eb-garamond/500.css';
import '@fontsource/eb-garamond/500-italic.css';
import {S01, S02, S03, S04, S05, S06} from './Scenes';

const h = delayRender('Fontlar');
Promise.all(["700 80px 'Cinzel'", "600 80px 'Cinzel'", "500 40px 'EB Garamond'", "italic 500 40px 'EB Garamond'"].map((f) => document.fonts.load(f, 'TUNA’NIN GÖLGESİ İıŞş')))
  .then(() => continueRender(h))
  .catch(() => continueRender(h));

const SCENES = [S01, S02, S03, S04, S05, S06];
const Film: React.FC = () => (
  <AbsoluteFill style={{background: '#000'}}>
    {SCENES.map((El, i) => (
      <Sequence key={i} from={i * 120} durationInFrames={120} name={`S0${i + 1}`}>
        <El />
      </Sequence>
    ))}
  </AbsoluteFill>
);

export const RemotionRoot: React.FC = () => (
  <Composition id="TunaAnimatik" component={Film} durationInFrames={720} fps={24} width={1920} height={1080} />
);
