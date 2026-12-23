/** O quarto exportado do Blender precisa ter os 8 objetos clicáveis, cada um dentro da caixa que a config usa para clicar e enquadrar. */
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import { lerMalha } from '../src/cena/modelo';
import { quarto } from '../src/config/quarto';

it('a malha tem os 8 clicáveis dentro das suas caixas, com índices válidos', () => {
  const bruto = gunzipSync(readFileSync('src/assets/quarto/quarto.malha'));
  const partes = lerMalha(bruto.buffer.slice(bruto.byteOffset, bruto.byteOffset + bruto.byteLength) as ArrayBuffer);
  for (const p of partes) {
    const n = p.geo.attributes.position.count;
    expect(Math.max(...Array.from(p.geo.index!.array.slice(0, 50000))), p.id).toBeLessThan(n);
  }
  for (const o of quarto.objetos) {
    const { boundingBox: b } = (() => {
      const g = partes.find((p) => p.id === o.id)!.geo;
      g.computeBoundingBox();
      return g;
    })();
    const [min, max] = [b!.min.toArray(), b!.max.toArray()];
    const info = `${o.id} malha ${min.map((x) => x.toFixed(3))} a ${max.map((x) => x.toFixed(3))}`;
    for (const k of [0, 1, 2]) {
      expect(min[k], info).toBeGreaterThan(o.caixa.min[k] - 0.05);
      expect(max[k], info).toBeLessThan(o.caixa.max[k] + 0.05);
    }
  }
});
