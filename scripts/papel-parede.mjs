// Papel de parede em pixel art da área de trabalho do monitor (cidade de dia e à noite). Desenho próprio, sem imagem de terceiros.
// Uso: node scripts/papel-parede.mjs  →  src/assets/quarto/papel-{dia,noite}.png (256 × 144, ampliado sem suavizar no site)
import sharp from 'sharp';
const L = 256, A = 144;
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const hex = (c) => [c >> 16, (c >> 8) & 255, c & 255];
const TEMAS = {
  dia: { ceu: [0x8fd0ee, 0xa9dcf0, 0xc6e8ef, 0xe4f0e4, 0xfbeccb, 0xffdca8], astro: 0xfff3c4, halo: 0xffe49a, nuvem: 0xffffff, camadas: [0xa9c3cf, 0x6f98a8, 0x35606b], janela: [0x8fb0bd, 0x4f7c8a], acesa: 0.3, arvore: 0x2f6b4a },
  noite: { ceu: [0x0d1030, 0x161642, 0x241c55, 0x3b2464, 0x5b2f6e, 0x7d3f70], astro: 0xf4efd8, halo: 0x3a2f6b, nuvem: 0x2c2459, camadas: [0x33275f, 0x201a45, 0x100e28], janela: [0xffc46b, 0xffd98f], acesa: 0.34, arvore: 0x0b1a22 },
};
for (const [nome, t] of Object.entries(TEMAS)) {
  let s = 7;
  const rnd = () => ((s = (s * 1103515245 + 12345) & 0x7fffffff) >> 8) / 0x7fffff;
  const buf = Buffer.alloc(L * A * 3);
  const px = (x, y, c) => { if (x >= 0 && y >= 0 && x < L && y < A) hex(c).forEach((v, k) => (buf[(y * L + x) * 3 + k] = v)); };
  const ret = (x, y, l, a, c) => { for (let j = y; j < y + a; j++) for (let i = x; i < x + l; i++) px(i, j, c); };
  // Céu em faixas com pontilhado
  for (let y = 0; y < A; y++) for (let x = 0; x < L; x++) {
    const f = Math.min(t.ceu.length - 1.001, (y / 112) * (t.ceu.length - 1));
    px(x, y, t.ceu[Math.floor(f) + (f % 1 > (BAYER[(y % 4) * 4 + (x % 4)] + 0.5) / 16 ? 1 : 0)]);
  }
  if (nome === 'noite') for (let i = 0; i < 70; i++) px(Math.floor(rnd() * L), Math.floor(rnd() * 70), rnd() < 0.3 ? 0xffffff : 0x9d95d6);
  // Sol ou lua
  const [cx, cy, r] = nome === 'dia' ? [182, 62, 20] : [190, 34, 13];
  for (let y = -r - 4; y <= r + 4; y++) for (let x = -r - 4; x <= r + 4; x++) {
    const d = Math.hypot(x, y);
    if (d <= r) px(cx + x, cy + y, t.astro);
    else if (d <= r + 3 && (x + y) % 2 === 0) px(cx + x, cy + y, t.halo);
  }
  if (nome === 'noite') for (const [x, y, q] of [[-4, -3, 3], [4, 4, 2], [3, -6, 2]]) ret(cx + x, cy + y, q, q, 0xd5cdb4);
  for (const [x, y, l] of [[96, 26, 30], [140, 44, 22], [214, 22, 26], [36, 48, 20]]) { ret(x, y, l, 3, t.nuvem); ret(x + 5, y - 3, l - 13, 3, t.nuvem); ret(x + 9, y - 5, l - 22, 2, t.nuvem); }
  // Três camadas de prédios
  t.camadas.forEach((cor, k) => {
    const base = [84, 98, 114][k], var_ = [22, 26, 18][k];
    for (let x = -4; x < L; ) {
      const l = 10 + Math.floor(rnd() * 13), topo = base - Math.floor(rnd() * var_) + (x < 70 ? 10 : 0);
      ret(x, topo, l, A - topo, cor);
      if (rnd() < 0.3) ret(x + (l >> 1), topo - 7, 1, 7, cor);
      if (rnd() < 0.4) ret(x + 2, topo - 2, l - 5, 2, cor);
      if (k) for (let j = topo + 3; j < A - 12; j += 4) for (let i = x + 2; i < x + l - 2; i += 3) if (rnd() < t.acesa) ret(i, j, 1, 2, t.janela[k - 1]);
      x += l + (k === 0 ? 0 : Math.floor(rnd() * 5));
    }
  });
  for (let x = 0; x < L; x += 5) { const h = 5 + Math.floor(rnd() * 5); ret(x, A - h - 6, 6, h + 6, t.arvore); ret(x + 1, A - h - 7, 4, 1, t.arvore); }
  await sharp(buf, { raw: { width: L, height: A, channels: 3 } }).png({ palette: true, colours: 32, dither: 0 }).toFile(`src/assets/quarto/papel-${nome}.png`);
}
