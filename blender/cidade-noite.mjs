// Versão noturna da vista de São Paulo (foto CC0): céu escuro em degradê, prédios em sombra azulada e janelas acesas.
// Uso: node blender/cidade-noite.mjs <saopaulo.png> <saida.png>
import sharp from 'sharp';
const [, , ENT, SAI] = process.argv;
const { data, info } = await sharp(ENT).removeAlpha().raw().toBuffer({ resolveWithObject: true });
const { width: L, height: A } = info;
let s = 11;
const rnd = () => ((s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
const px = (x, y) => (y * L + x) * 3;
const ceu = (x, y) => { const i = px(x, y), [r, , b] = [data[i], data[i + 1], data[i + 2]]; return y < 465 || (y < 660 && b > r * 1.45 && b > 120); };
const out = Buffer.alloc(L * A * 3);
for (let y = 0; y < A; y++) for (let x = 0; x < L; x++) {
  const i = px(x, y), t = Math.min(1, y / 650);
  if (ceu(x, y)) [9 + 46 * t ** 2, 14 + 38 * t ** 2, 34 + 44 * t].forEach((v, k) => (out[i + k] = v));
  else { const l = (data[i] * 0.3 + data[i + 1] * 0.6 + data[i + 2] * 0.1) / 255, k = l ** 1.3; [10 + 34 * k, 13 + 40 * k, 26 + 58 * k].forEach((v, j) => (out[i + j] = v)); }
}
// Janelas: células escuras (vidro) cercadas de fachada clara, entre o topo dos prédios e as árvores.
for (let y = 520; y < 940; y += 13) for (let x = 0; x < L - 8; x += 11) {
  if (ceu(x + 4, y + 4) || ceu(x + 4, y - 6)) continue;
  const i = px(x + 4, y + 4), verde = data[i + 1] > data[i] * 1.12 && data[i + 1] > data[i + 2] * 1.12;
  if (verde || rnd() > 0.13) continue;
  const f = 0.3 + 0.55 * rnd(), c = rnd() < 0.8 ? [255, 196, 112] : [214, 226, 255];
  for (let dy = 0; dy < 7; dy++) for (let dx = 0; dx < 6; dx++) c.forEach((v, k) => (out[px(x + dx, y + dy) + k] = v * f));
}
const brilho = await sharp(out, { raw: { width: L, height: A, channels: 3 } }).blur(5).raw().toBuffer();
for (let i = 0; i < out.length; i++) out[i] = Math.min(255, out[i] + brilho[i] * 0.35);
await sharp(out, { raw: { width: L, height: A, channels: 3 } }).blur(0.6).png().toFile(SAI);
