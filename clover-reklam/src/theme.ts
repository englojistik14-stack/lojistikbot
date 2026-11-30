export const COLORS = {
  green: '#3FA34D',
  greenDark: '#2C7A38',
  cream: '#F7F1E8',
  gold: '#C9A227',
  ink: '#1F2A21',
};

export const FONTS = {
  serif: '"Playfair Display", Georgia, serif',
  sans: '"Montserrat", Arial, sans-serif',
};

export const FPS = 30;
export const s = (sec: number) => Math.round(sec * FPS);

/** Sahne zamanlamaları (saniye) – brief ile birebir */
export const SCENES = {
  intro: [0, 3],
  problem: [3, 8],
  product: [8, 15],
  benefits: [15, 22],
  result: [22, 27],
  outro: [27, 30],
} as const;

/** Geçişlerde bir sonraki sahneyle örtüşme (kare) */
export const XFADE = 12;

export const INSTAGRAM = '@cloverbeauty';
