import React from 'react';
import {AbsoluteFill, Audio, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {EminonuScene, EndScene, FerryScene, IstiklalScene, StairsScene, TitleScene} from './Scenes';

// Sahne zamanları (kare, 30 fps)
const SCENES: [number, number, React.FC, string][] = [
  [0, 120, TitleScene, '1 Başlık'],
  [120, 300, EminonuScene, '2 Eminönü'],
  [300, 480, IstiklalScene, '3 İstiklal'],
  [480, 660, StairsScene, '4 Merdivenler'],
  [660, 810, FerryScene, '5 Vapur'],
  [810, 900, EndScene, '6 Final'],
];

// Sahne sonlarında çizgi film usulü hızlı beyaz flaş geçişi
const Flash: React.FC<{len: number}> = ({len}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 3, 8], [0, 0.85, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{background: '#FFF8E7', opacity: len ? o : 0}} />;
};

export const Cartoon: React.FC = () => (
  <AbsoluteFill style={{background: '#000'}}>
    {SCENES.map(([a, b, El, name]) => (
      <Sequence key={name} from={a} durationInFrames={b - a} name={name}>
        <El />
      </Sequence>
    ))}
    {SCENES.slice(1).map(([a, , , name]) => (
      <Sequence key={`fx-${name}`} from={a - 3} durationInFrames={10} name={`geçiş ${name}`}>
        <Flash len={1} />
      </Sequence>
    ))}
    <Audio src={staticFile('music.wav')} volume={0.9} />
  </AbsoluteFill>
);
