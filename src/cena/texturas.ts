/**
 * Texturas de canvas (docs/design.md 13.8.5). Todas decorativas: repetem algo que já está no HTML e nunca são a única
 * fonte de um texto. Desenhadas depois de document.fonts.load() das fontes usadas, com colorSpace sRGB.
 */
import { CanvasTexture, SRGBColorSpace, Texture } from 'three';
import papelDia from '../assets/quarto/papel-dia.png?url';
import papelNoite from '../assets/quarto/papel-noite.png?url';
import retratoUrl from '../assets/quarto/retrato.webp?url';
import { P, css } from './paleta';

const nova = (l: number, a: number) => {
  const c = document.createElement('canvas');
  c.width = l;
  c.height = a;
  const ctx = c.getContext('2d')!;
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  t.anisotropy = 4;
  return { c, ctx, t };
};

const familia = (nome: string, padrao: string) => getComputedStyle(document.documentElement).getPropertyValue(nome).trim() || padrao;
export const fonteMono = () => familia('--font-mono', 'ui-monospace, monospace');

/** Espera as fontes do canvas (com limite: nunca trava a montagem da cena). */
export async function carregarFontes() {
  const mono = fonteMono();
  const espera = Promise.all([document.fonts.load(`500 28px ${mono}`), document.fonts.ready]);
  await Promise.race([espera, new Promise((r) => setTimeout(r, 1500))]);
}

/** Vapor da caneca: mancha branca suave (o sprite pinta a cor). */
export function texturaFumaca() {
  const { ctx, t } = nova(64, 64);
  const g = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 64, 64);
  return t;
}

/** Rótulo do relógio (hover): pílula escura com o texto em fonte comum. */
export function texturaRotulo() {
  const { c, ctx, t } = nova(512, 128);
  const mono = fonteMono();
  let atual = '';
  return {
    textura: t,
    desenhar(texto: string) {
      if (texto === atual) return;
      atual = texto;
      ctx.clearRect(0, 0, 512, 128);
      ctx.fillStyle = 'rgba(43,47,56,0.92)';
      ctx.beginPath();
      ctx.roundRect(4, 16, c.width - 8, 96, 48);
      ctx.fill();
      ctx.fillStyle = css(P.papel);
      ctx.font = `600 50px ${mono}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(texto, 256, 66);
      t.needsUpdate = true;
    },
  };
}

/* ---------- Tela do monitor: a área de trabalho do SO (Vertice.astro), com os mesmos ícones, nomes e papel de parede ---------- */
type Papeis = { dia: HTMLImageElement; noite: HTMLImageElement };

/** Papéis de parede do monitor e a foto do porta-retrato. */
export async function carregarImagens(): Promise<{ papeis: Papeis; retrato: Texture }> {
  const um = async (src: string) => {
    const i = new Image();
    i.src = src;
    await i.decode();
    return i;
  };
  const [dia, noite, foto] = await Promise.all([um(papelDia), um(papelNoite), um(retratoUrl)]);
  const retrato = new Texture(foto);
  retrato.colorSpace = SRGBColorSpace;
  retrato.anisotropy = 4;
  retrato.needsUpdate = true;
  return { papeis: { dia, noite }, retrato };
}

export interface TelaMonitor {
  textura: CanvasTexture;
  desenhar(escuro: boolean): void;
  /** Hora da barra de tarefas (a mesma do relógio da parede). */
  hora(h: number, m: number): void;
}

// Mesmos traços dos ícones do SO (viewBox 48 × 40).
const FOLHA = new Path2D('M12 3h18l8 8v26a2 2 0 0 1-2 2H12a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z');
const DOBRA = new Path2D('M30 3v8h8M15 20h18M15 26h18M15 32h11');
const PASTA = new Path2D('M3 8a3 3 0 0 1 3-3h13l4 5h19a3 3 0 0 1 3 3v21a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3z');
const GLOBO = new Path2D('M39 20a15 15 0 1 1-30 0a15 15 0 1 1 30 0M9 20h30M24 5c-7 8-7 22 0 30M24 5c7 8 7 22 0 30');

export function criarTelaMonitor(leve: boolean, papeis: Papeis): TelaMonitor {
  const L = leve ? 768 : 1024;
  const A = leve ? 432 : 576;
  const { ctx, t } = nova(L, A);
  const mono = fonteMono();
  const icones = [...document.querySelectorAll('#vertice .so-icone')].map((el) => ({
    // Sem o aviso de link externo, que só o leitor de tela lê.
    nome: [...(el.querySelector('.so-nome')?.childNodes ?? [])].filter((n) => !(n instanceof Element && n.matches('.sr-only'))).map((n) => n.textContent).join('').trim(),
    tipo: el.querySelector('.so-ico-pasta') ? PASTA : el.querySelector('.so-ico-arquivo') ? FOLHA : GLOBO,
  }));
  const mmn = document.querySelector('#vertice .so-mmn')?.textContent ?? '';
  let escuro = false;
  let relogio = '';
  const pintar = () => {
    const cor = escuro ? { fundo: '#1d2029', texto: '#f3efe4', traco: '#a3a6ae', laranja: '#ff8a4c' } : { fundo: '#fffdf7', texto: '#15171c', traco: '#4f545c', laranja: '#b8400f' };
    ctx.setTransform(L / 1024, 0, 0, A / 576, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(papeis[escuro ? 'noite' : 'dia'], 0, 0, 1024, 576);
    ctx.lineJoin = 'round';
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'center';
    ctx.font = `500 16px ${mono}`;
    icones.forEach(({ nome, tipo }, i) => {
      const x = 96 + (i % 2) * 160;
      const y = 22 + Math.floor(i / 2) * 124;
      ctx.save();
      ctx.translate(x - 34, y);
      ctx.scale(1.42, 1.42);
      ctx.fillStyle = cor.fundo;
      ctx.strokeStyle = tipo === FOLHA ? cor.traco : cor.laranja;
      ctx.lineWidth = 2;
      ctx.fill(tipo);
      ctx.stroke(tipo);
      if (tipo === FOLHA) ctx.stroke(DOBRA);
      ctx.restore();
      const l = Math.min(154, ctx.measureText(nome).width + 12);
      ctx.fillStyle = cor.fundo;
      ctx.beginPath();
      ctx.roundRect(x - l / 2, y + 63, l, 24, 5);
      ctx.fill();
      ctx.fillStyle = cor.texto;
      ctx.fillText(nome, x, y + 76, 146);
    });
    ctx.fillStyle = cor.fundo;
    ctx.fillRect(0, 534, 1024, 42);
    ctx.fillStyle = cor.texto;
    ctx.font = `500 20px ${mono}`;
    ctx.textAlign = 'left';
    ctx.fillText(mmn, 18, 556);
    ctx.textAlign = 'right';
    ctx.fillText(relogio, 1006, 556);
    t.needsUpdate = true;
  };
  return {
    textura: t,
    desenhar(e) {
      escuro = e;
      pintar();
    },
    hora(h, m) {
      relogio = `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
      pintar();
    },
  };
}

/* ---------- Tela do celular (288×628): notificação com o texto do post-it de contato; sem logo, marca nem número ---------- */
export function texturaCelular(mensagem: string) {
  const { ctx, t } = nova(288, 628);
  ctx.fillStyle = css(P.preto);
  ctx.fillRect(0, 0, 288, 628);
  ctx.fillStyle = css(P.grafite);
  ctx.beginPath();
  ctx.roundRect(104, 18, 80, 18, 9); // ilha da câmera
  ctx.fill();
  ctx.fillStyle = css(P.papel);
  ctx.beginPath();
  ctx.roundRect(20, 120, 248, 110, 22);
  ctx.fill();
  ctx.fillStyle = css(P.coral);
  ctx.beginPath();
  ctx.arc(60, 175, 20, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = css(P.preto);
  ctx.font = `700 30px ${familia('--font-display', 'sans-serif')}`;
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.fillText(mensagem, 92, 176, 164);
  return t;
}
