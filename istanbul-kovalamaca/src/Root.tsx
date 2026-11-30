import React from 'react';
import {Composition, continueRender, delayRender} from 'remotion';
import '@fontsource/baloo-2/700.css';
import '@fontsource/baloo-2/800.css';
import {Cartoon} from './Cartoon';

const h = delayRender('Font');
Promise.all(['700 60px "Baloo 2"', '800 60px "Baloo 2"'].map((f) => document.fonts.load(f, 'İıŞşĞğÇçÖöÜü')))
  .then(() => continueRender(h))
  .catch(() => continueRender(h));

export const RemotionRoot: React.FC = () => (
  <Composition id="IstanbulKovalamaca" component={Cartoon} durationInFrames={900} fps={30} width={1920} height={1080} />
);
