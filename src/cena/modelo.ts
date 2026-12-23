/**
 * Quarto modelado no Blender (blender/quarto.py) com a luz gravada em textura, de dia e de noite (blender/assar.py). Nada aqui
 * é iluminado em tempo real: a cor de cada ponto já vem pronta. Só o tema em uso é baixado; o outro chega na primeira troca.
 */
import {
  AlwaysStencilFunc, Box3, BufferAttribute, BufferGeometry, Color, DoubleSide, Group, KeepStencilOp, LinearFilter, LinearMipmapLinearFilter, Mesh,
  MeshBasicMaterial, NotEqualStencilFunc, ReplaceStencilOp, SRGBColorSpace, ShaderMaterial, Texture, Vector3,
} from 'three';
import type { Caixa, IdObjeto } from '../config/tipos';
import malhaUrl from '../assets/quarto/quarto.malha?url';
import cascaDia from '../assets/quarto/casca-dia.webp?url';
import cascaNoite from '../assets/quarto/casca-noite.webp?url';
import objetosDia from '../assets/quarto/objetos-dia.webp?url';
import objetosNoite from '../assets/quarto/objetos-noite.webp?url';
import cascaDiaLeve from '../assets/quarto/casca-dia-leve.webp?url';
import cascaNoiteLeve from '../assets/quarto/casca-noite-leve.webp?url';
import objetosDiaLeve from '../assets/quarto/objetos-dia-leve.webp?url';
import objetosNoiteLeve from '../assets/quarto/objetos-noite-leve.webp?url';
import cidadeDia from '../assets/quarto/cidade-dia.webp?url';
import cidadeNoite from '../assets/quarto/cidade-noite.webp?url';
import { P } from './paleta';

export type Tema = 'dia' | 'noite';
type Atlas = 'casca' | 'objetos';
export type Luz = Record<Atlas | 'cidade', Texture>;

const URLS = {
  completo: { dia: { casca: cascaDia, objetos: objetosDia, cidade: cidadeDia }, noite: { casca: cascaNoite, objetos: objetosNoite, cidade: cidadeNoite } },
  leve: { dia: { casca: cascaDiaLeve, objetos: objetosDiaLeve, cidade: cidadeDia }, noite: { casca: cascaNoiteLeve, objetos: objetosNoiteLeve, cidade: cidadeNoite } },
};

/** Soma o progresso de vários downloads: aoMudar recebe 0..1 pelos bytes já recebidos. */
export class Progresso {
  private partes: { total: number; feito: number }[] = [];
  constructor(private aoMudar: (p: number) => void) {}

  async baixar(url: string): Promise<Blob> {
    // Até o cabeçalho chegar, cada arquivo conta 1 MB; depois, o tamanho real.
    const parte = { total: 1e6, feito: 0 };
    this.partes.push(parte);
    const r = await fetch(url);
    if (!r.ok || !r.body) throw new Error(`falha ao baixar ${url}: ${r.status}`);
    parte.total = Number(r.headers.get('content-length')) || parte.total;
    const leitor = r.body.getReader();
    const pedacos: BlobPart[] = [];
    for (;;) {
      const { done, value } = await leitor.read();
      if (done) break;
      pedacos.push(value);
      parte.feito = Math.min(parte.total, parte.feito + value.length);
      this.avisar();
    }
    parte.feito = parte.total;
    this.avisar();
    return new Blob(pedacos, { type: r.headers.get('content-type') ?? '' });
  }

  private avisar() {
    const soma = (k: 'total' | 'feito') => this.partes.reduce((t, p) => t + p[k], 0);
    this.aoMudar(soma('feito') / soma('total'));
  }
}

async function textura(blob: Blob, anisotropia: number): Promise<Texture> {
  // createImageBitmap decodifica fora da thread principal.
  const t = new Texture(await createImageBitmap(blob, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
  t.flipY = false;
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = anisotropia;
  t.minFilter = LinearMipmapLinearFilter;
  t.magFilter = LinearFilter;
  t.needsUpdate = true;
  return t;
}

export async function baixarLuz(tema: Tema, leve: boolean, prog: Progresso): Promise<Luz> {
  const urls = URLS[leve ? 'leve' : 'completo'][tema];
  const um = async (k: keyof Luz) => textura(await prog.baixar(urls[k]), leve ? 4 : 8);
  const [casca, objetos, cidade] = await Promise.all([um('casca'), um('objetos'), um('cidade')]);
  return { casca, objetos, cidade };
}

export interface Parte {
  atlas: Atlas | 'vidro' | 'rede';
  id: IdObjeto | 'fundo';
  geo: BufferGeometry;
}

/** Lê quarto.malha (formato em blender/assar.py): cabeçalho JSON + posições u16 quantizadas + uv u16 + índices u32. */
export function lerMalha(buf: ArrayBuffer): Parte[] {
  const n = new DataView(buf).getUint32(0, true);
  const cab = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as { min: number[]; max: number[]; partes: { atlas: Parte['atlas']; id: Parte['id']; v: number; i: number }[] };
  const V = cab.partes.reduce((t, p) => t + p.v, 0);
  let pos = 4 + n;
  let uv = pos + Math.ceil((V * 6) / 4) * 4;
  let idx = uv + V * 4;
  return cab.partes.map((p) => {
    const q = new Uint16Array(buf, pos, p.v * 3);
    const xyz = new Float32Array(p.v * 3);
    for (let k = 0; k < xyz.length; k++) xyz[k] = cab.min[k % 3] + (q[k] / 65535) * (cab.max[k % 3] - cab.min[k % 3]);
    const geo = new BufferGeometry();
    geo.setAttribute('position', new BufferAttribute(xyz, 3));
    geo.setAttribute('uv', new BufferAttribute(new Uint16Array(buf, uv, p.v * 2), 2, true));
    const i = new Uint32Array(buf, idx, p.i);
    geo.setIndex(new BufferAttribute(p.v < 65536 ? new Uint16Array(i) : i, 1));
    pos += p.v * 6;
    uv += p.v * 4;
    idx += p.i * 4;
    return { atlas: p.atlas, id: p.id, geo };
  });
}

export async function baixarMalha(prog: Progresso): Promise<Parte[]> {
  const blob = await prog.baixar(malhaUrl);
  return lerMalha(await new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}

/** Cor pronta da textura, com transição dia → noite (t) e o brilho do destaque. */
const material = (u: { dia: { value: Texture | null }; noite: { value: Texture | null }; t: { value: number } }) =>
  new ShaderMaterial({
    uniforms: { ...u, brilho: { value: 0 }, creme: { value: new Color(P.brilho) } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform sampler2D dia, noite; uniform float t, brilho; uniform vec3 creme; varying vec2 vUv;
      void main() {
        vec3 c = t <= 0.0 ? texture2D(dia, vUv).rgb : t >= 1.0 ? texture2D(noite, vUv).rgb : mix(texture2D(dia, vUv).rgb, texture2D(noite, vUv).rgb, t);
        gl_FragColor = vec4(c * (1.0 + 2.5 * brilho) + creme * brilho * mix(0.25, 0.03, t), 1.0);
        #include <colorspace_fragment>
      }`,
    side: DoubleSide,
    toneMapped: false,
  });

export interface Clicavel {
  id: IdObjeto;
  grupo: Group;
  contorno: Mesh<BufferGeometry, MeshBasicMaterial>;
  brilho(v: number): void;
}

export function montarModelo(partes: Parte[], caixas: { id: IdObjeto; caixa: Caixa }[]) {
  const t = { value: 0 };
  const mapas = { casca: { dia: { value: null as Texture | null }, noite: { value: null as Texture | null } }, objetos: { dia: { value: null as Texture | null }, noite: { value: null as Texture | null } } };
  const grupo = new Group();
  const clicaveis: Clicavel[] = [];
  const vidro = new MeshBasicMaterial({ color: 0xdfeaf0, transparent: true, opacity: 0.1, depthWrite: false, toneMapped: false });
  const rede = new MeshBasicMaterial({ color: 0x1e2024, transparent: true, opacity: 0.8, side: DoubleSide, toneMapped: false });
  for (const { atlas, id, geo } of partes) {
    if (atlas === 'vidro' || atlas === 'rede') {
      grupo.add(new Mesh(geo, atlas === 'vidro' ? vidro : rede));
      continue;
    }
    const m = material({ ...mapas[atlas], t });
    const malha = new Mesh(geo, m);
    if (id === 'fundo') {
      grupo.add(malha);
      continue;
    }
    // Contorno (só no hover/foco): cópia da peça ampliada em 6 mm por lado, desenhada onde a peça não está (estêncil).
    m.stencilWrite = true;
    m.stencilRef = 1;
    m.stencilFunc = AlwaysStencilFunc;
    m.stencilZPass = ReplaceStencilOp;
    malha.renderOrder = 1;
    const { min, max } = caixas.find((x) => x.id === id)!.caixa;
    const caixa = new Box3(new Vector3(...min), new Vector3(...max));
    const centro = caixa.getCenter(new Vector3());
    const tam = caixa.getSize(new Vector3());
    const escala = new Vector3(...tam.toArray().map((s) => (Math.max(s, 0.01) + 0.012) / Math.max(s, 0.01)));
    const contorno = new Mesh(
      geo,
      new MeshBasicMaterial({ color: P.contornoHover, side: DoubleSide, toneMapped: false, transparent: true, opacity: 0, depthWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: NotEqualStencilFunc, stencilZPass: KeepStencilOp }),
    );
    contorno.scale.copy(escala);
    contorno.position.copy(centro).multiply(new Vector3(1, 1, 1).sub(escala));
    contorno.renderOrder = 2;
    contorno.visible = false;
    const g = new Group();
    g.name = id;
    g.add(malha, contorno);
    grupo.add(g);
    clicaveis.push({ id, grupo: g, contorno, brilho: (v) => (m.uniforms.brilho.value = v) });
  }
  return {
    grupo,
    clicaveis,
    definirLuz(tema: Tema, luz: Luz) {
      mapas.casca[tema].value = luz.casca;
      mapas.objetos[tema].value = luz.objetos;
    },
    aplicar(v: number) {
      t.value = v;
      rede.color.setHex(0x1e2024).lerp(new Color(0x0c0d11), v);
      vidro.opacity = 0.1 - 0.06 * v;
    },
  };
}
