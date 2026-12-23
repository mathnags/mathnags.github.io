/** Cores usadas pela cena fora das texturas gravadas: telas de canvas, brilho e contorno do destaque. */
export const P = {
  papel: 0xfffdf7,
  coral: 0xff5f57,
  preto: 0x1b1d22,
  grafite: 0x3b3f47,
  brilho: 0xfff1d0,
  contornoHover: 0xfffaf0,
} as const;

/** Mesmas cores em texto, para as texturas de canvas. */
export const css = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
