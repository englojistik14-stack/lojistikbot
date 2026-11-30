import React from 'react';
import {Composition, continueRender, delayRender} from 'remotion';
import '@fontsource/playfair-display/600.css';
import '@fontsource/playfair-display/600-italic.css';
import '@fontsource/montserrat/400.css';
import '@fontsource/montserrat/500.css';
import '@fontsource/montserrat/600.css';
import {CloverAd} from './CloverAd';

// Fontlar yüklenmeden kare çekilmesin
const fontHandle = delayRender('Fontlar yükleniyor');
Promise.all(
  [
    '600 80px "Playfair Display"',
    'italic 600 80px "Playfair Display"',
    '400 40px "Montserrat"',
    '500 40px "Montserrat"',
    '600 40px "Montserrat"',
  ].map((f) => document.fonts.load(f, 'ĞğİıŞşÇçÖöÜü Clover'))
)
  .then(() => continueRender(fontHandle))
  .catch(() => continueRender(fontHandle));

export const RemotionRoot: React.FC = () => (
  <Composition id="CloverAd" component={CloverAd} durationInFrames={900} fps={30} width={1080} height={1920} />
);
