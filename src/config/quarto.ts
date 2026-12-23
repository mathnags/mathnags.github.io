/**
 * ÚNICA fonte de caixa, foco, janela, destino, vista e âncora do marcador numerado dos objetos do quarto 3D
 * (docs/design.md 13.4, 13.8.2, 13.12). Mover, trocar ou remover um objeto é uma edição aqui.
 *
 * - Unidades: metros no espaço da cena (eixo y para cima; origem no canto interno do piso entre a parede do fundo e a esquerda).
 * - Textos de cada objeto: textos.<lang>.json > quarto.objetos.<id> (tema, comum, legenda) e tour.<destino>.resumo.
 * - A config é validada ao ser importada (validarQuarto): um valor inválido derruba a build.
 * - O JS do cliente não tem coordenadas fixas de câmera: ele lê configCliente(), serializada no HTML em #quarto-config.
 *   A geometria de cada peça fica em blender/ (quarto.py e resto.py); mover algo lá pede regravar a luz (blender/assar.py).
 * - Calibração visual: abra a página em desenvolvimento com ?calibrar=1 (alvos de clique, focos, janelas e âncoras).
 */
import type { ConfigQuarto, ObjetoQuarto } from './tipos';
import { validarQuarto } from './validar-quarto';

export const quarto: ConfigQuarto = validarQuarto({
  limites: { min: [-0.12, -0.12, -0.12], max: [5.6, 2.8, 3.0] },
  geral: { alvo: [2.75, 1.02, 1.25], az: 32, el: 16, margem: 0.03, fov: 30,
    // Retrato (compacto): enquadra só a faixa dos 8 objetos (sem as bordas da parede), mais de frente e de cima, para o quarto usar a largura toda.
    retrato: { alvo: [2.65, 0.95, 0.4], az: 10, el: 38, margem: 0.01, caixa: { min: [-0.3, 0, 0], max: [5.6, 2.0, 2.5] } },
  },
  paredeNome: { ancora: [2.8, 2.58, 0.004], pxPorMetro: 200 },
  objetos: [
    {
      id: 'monitor', capitulo: 3, destino: 'vertice', secoes: ['vertice'],
      caixa: { min: [0.7, 0.76, 0.2], max: [1.5, 1.45, 0.4] },
      foco: { alvo: [1.1, 1.22, 0.31], az: 0, el: 0 },
      janela: { min: [0.72, 1.008, 0.31], max: [1.48, 1.438, 0.31] },
      preencher: { lVw: 0.92, lMax: 1100, aVh: 0.86, aMenos: 56, aMax: 700 },
      vista: { tipo: 'tela' },
      tour: { lado: 'direita' },
      marcador: [1.1, 1.105, 0.41],
    },
    {
      id: 'porta-retrato', capitulo: 1, destino: 'sobre', secoes: ['ficha', 'sobre'],
      caixa: { min: [0.1, 0.68, 2.1], max: [0.3, 0.94, 2.34] },
      foco: { alvo: [0.2, 0.81, 2.22], az: 60, el: 14 },
      vista: { tipo: 'porta-retrato', lado: 'esquerda' },
      tour: { lado: 'direita' },
      marcador: [0.3, 0.83, 2.22],
    },
    {
      id: 'mural', capitulo: 4, destino: 'experiencia', secoes: ['experiencia'],
      caixa: { min: [2.42, 1.03, 0.0], max: [3.48, 1.87, 0.06] },
      foco: { alvo: [2.95, 1.45, 0.03], az: 0, el: 0 },
      janela: { min: [2.45, 1.06, 0.03], max: [3.45, 1.84, 0.03] },
      preencher: { lVw: 0.86, lMax: 1040, aVh: 0.8, aMenos: 56, aMax: 680 },
      vista: { tipo: 'cortica' },
      tour: { lado: 'direita' },
      marcador: [2.95, 1.45, 0.08],
    },
    {
      id: 'caderno', capitulo: 2, destino: 'projetos', secoes: ['projetos'],
      caixa: { min: [0.07, 0.68, 1.4], max: [0.43, 0.715, 1.88] },
      foco: { alvo: [0.25, 0.7, 1.64], az: 60, el: 45 },
      vista: { tipo: 'caderno', lado: 'esquerda' },
      tour: { lado: 'direita' },
      marcador: [0.36, 0.73, 1.64],
    },
    {
      id: 'caixa', capitulo: 5, destino: 'habilidades', secoes: ['habilidades'],
      caixa: { min: [3.0, 0.0, 0.0], max: [3.4, 0.56, 0.34] },
      foco: { alvo: [3.2, 0.27, 0.18], az: 12, el: 20 },
      vista: { tipo: 'caixa', lado: 'direita' },
      tour: { lado: 'esquerda' },
      marcador: [3.2, 0.3, 0.3],
    },
    {
      id: 'estante', capitulo: 6, destino: 'formacao', secoes: ['formacao'],
      caixa: { min: [3.65, 0.0, 0.0], max: [4.55, 1.95, 0.34] },
      foco: { alvo: [4.1, 0.985, 0.34], az: 0, el: 0 },
      janela: { min: [3.68, 0.05, 0.34], max: [4.52, 1.92, 0.34] },
      preencher: { lVw: 0.92, lMax: 99999, aVh: 1, aMenos: 88, aMax: 99999 },
      vista: { tipo: 'estante' },
      tour: { lado: 'esquerda' },
      marcador: [4.1, 0.975, 0.36],
    },
    {
      id: 'lenco', capitulo: 7, destino: 'alem', secoes: ['alem'],
      caixa: { min: [4.91, 1.32, 0.035], max: [5.29, 1.81, 0.09] },
      foco: { alvo: [5.1, 1.565, 0.06], az: -22, el: 6 },
      vista: { tipo: 'tecido', lado: 'esquerda' },
      tour: { lado: 'esquerda' },
      marcador: [5.1, 1.585, 0.11],
    },
    {
      id: 'envelope', capitulo: 8, destino: 'contato', secoes: ['contato'],
      // Celular deitado na mesa, à direita do mousepad Foco de cima e de frente.
      caixa: { min: [1.78, 0.76, 0.51], max: [1.9, 0.78, 0.69] },
      foco: { alvo: [1.84, 0.77, 0.6], az: 0, el: 55 },
      vista: { tipo: 'carta', lado: 'esquerda' },
      tour: { lado: 'esquerda' },
      marcador: [1.84, 0.79, 0.6],
    },
  ],
  anotacoes: [
    { id: 'comece', relativoA: 'porta-retrato', dx: -310, dy: -40, rot: -4, larguraMax: 150 },
    { id: 'role', tela: { x: '50%', base: 96 }, rot: 0, larguraMax: 320 },
  ],
} satisfies ConfigQuarto);

/** Objetos na ordem de Tab (= ordem dos capítulos). */
export const objetosEmOrdem = [...quarto.objetos].sort((a, b) => a.capitulo - b.capitulo);

/** Subconjunto serializado no HTML para o JS do cliente: sem nada que o cliente não use. */
export function configCliente() {
  return {
    limites: quarto.limites,
    geral: quarto.geral,
    paredeNome: quarto.paredeNome,
    anotacoes: quarto.anotacoes,
    objetos: objetosEmOrdem.map((o: ObjetoQuarto) => ({
      id: o.id,
      capitulo: o.capitulo,
      destino: o.destino,
      secoes: o.secoes,
      caixa: o.caixa,
      foco: o.foco,
      janela: o.janela,
      preencher: o.preencher,
      vista: o.vista,
      tour: o.tour,
      marcador: o.marcador,
    })),
  };
}
