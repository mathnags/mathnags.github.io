/**
 * O que muda no quarto e por isso não vem gravado na textura: vista da janela, tela do monitor e do celular, foto do porta-retrato, relógio (hora de São Paulo)
 * e vapor da caneca.
 */
import { BufferAttribute, BufferGeometry, Color, Group, Mesh, MeshBasicMaterial, PlaneGeometry, Sphere, Sprite, SpriteMaterial, Vector3, type Ray, type Texture } from 'three';
import type { V3 } from '../config/tipos';
import type { Luz, Tema } from './modelo';
import { horaSaoPaulo, rotuloHora } from './relogio';
import type { TelaMonitor, texturaRotulo } from './texturas';

const RELOGIO: V3 = [5.1, 2.4, 0];
const VAPOR: V3 = [1.62, 0.87, 0.26];
/** Área visível da tela do monitor (blender/quarto.py: monitor(0.78, 0.455, 'tela', (1.1, 1.22, 0.3))). */
const TELA = { l: 0.764, a: 0.433, p: [1.1, 1.223, 0.3096] as V3 };

export function criarVivo(o: { tela: TelaMonitor; retrato: Texture; celular: Texture; fumaca: Texture; rotulo: ReturnType<typeof texturaRotulo> }) {
  const g = new Group();
  const plano = (l: number, a: number, map: Texture | null) => new Mesh(new PlaneGeometry(l, a), new MeshBasicMaterial({ map, toneMapped: false }));

  // São Paulo pela janela: plano atrás da parede esquerda, de frente para +x.
  const cidade = {} as Record<Tema, Texture>;
  const [z0, z1, y0, y1] = [2.53, 0.68, 0.78, 2.1675];
  const geoCidade = new BufferGeometry();
  geoCidade.setAttribute('position', new BufferAttribute(new Float32Array([-0.25, y0, z0, -0.25, y0, z1, -0.25, y1, z1, -0.25, y1, z0]), 3));
  geoCidade.setAttribute('uv', new BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  geoCidade.setIndex([0, 1, 2, 0, 2, 3]);
  const matDia = new MeshBasicMaterial({ toneMapped: false });
  const matNoite = new MeshBasicMaterial({ toneMapped: false, transparent: true, opacity: 0 });
  const planoNoite = new Mesh(geoCidade, matNoite);
  planoNoite.position.x = 0.002;
  const planoDia = new Mesh(geoCidade, matDia);
  g.add(planoDia, planoNoite);

  const monitor = plano(TELA.l, TELA.a, o.tela.textura);
  monitor.position.set(...TELA.p);
  const celular = plano(0.0715, 0.156, o.celular);
  celular.rotation.set(-Math.PI / 2, 0, 0.2);
  celular.position.set(1.84, 0.7695, 0.6);

  // Foto do porta-retrato: mesma posição e inclinação da moldura (blender/resto.py, pr_), logo à frente da silhueta gravada.
  const retrato = plano(0.122, 0.165, o.retrato);
  retrato.rotation.set(-0.14, Math.PI / 2 - 0.25, 0, 'YXZ');
  retrato.position.set(0.2, 0.806, 2.22);
  retrato.translateZ(0.0056);

  // Relógio
  const ponteiro = (comp: number, larg: number, z: number) => {
    const m = new Mesh(new PlaneGeometry(larg, comp).translate(0, comp / 2 - 0.012, 0), new MeshBasicMaterial({ color: 0x24262b, toneMapped: false }));
    m.position.set(RELOGIO[0], RELOGIO[1], z);
    g.add(m);
    return m;
  };
  const maoHora = ponteiro(0.078, 0.01, 0.02);
  const maoMinuto = ponteiro(0.112, 0.007, 0.023);
  const rotuloMat = new SpriteMaterial({ map: o.rotulo.textura, transparent: true, depthWrite: false, depthTest: false, sizeAttenuation: false, toneMapped: false });
  const rotulo = new Sprite(rotuloMat);
  rotulo.scale.set(0.088, 0.022, 1);
  rotulo.position.set(RELOGIO[0], 2.14, 0.06);
  rotulo.visible = false;
  rotulo.renderOrder = 10;
  g.add(rotulo);
  const esferaRelogio = new Sphere(new Vector3(RELOGIO[0], RELOGIO[1], 0.03), 0.16);
  const ingles = document.documentElement.lang.startsWith('en');
  const atualizarRelogio = () => {
    const { h, m } = horaSaoPaulo(new Date());
    maoMinuto.rotation.z = (-m * 6 * Math.PI) / 180;
    maoHora.rotation.z = (-((h % 12) * 30 + m / 2) * Math.PI) / 180;
    o.rotulo.desenhar(rotuloHora(h, ingles));
    o.tela.hora(h, m);
  };
  atualizarRelogio();

  const vapor = Array.from({ length: 4 }, () => {
    const s = new Sprite(new SpriteMaterial({ map: o.fumaca, transparent: true, depthWrite: false, opacity: 0, toneMapped: false }));
    g.add(s);
    return s;
  });
  let forca = 1;
  const passoVapor = (s: number) =>
    vapor.forEach((v, i) => {
      const p = (s / 2.6 + i / vapor.length) % 1;
      v.position.set(VAPOR[0] + 0.015 * Math.sin(p * 6.3 + i * 1.7), VAPOR[1] + p * 0.22, VAPOR[2]);
      v.scale.setScalar(0.04 + 0.07 * p);
      v.material.opacity = forca * 0.4 * Math.sin(Math.PI * p);
    });
  passoVapor(0.8);

  return {
    grupo: g,
    monitor,
    celular,
    retrato,
    atualizarRelogio,
    definirCidade(tema: Tema, luz: Luz) {
      cidade[tema] = luz.cidade;
      const m = tema === 'dia' ? matDia : matNoite;
      m.map = luz.cidade;
      m.needsUpdate = true;
    },
    /** t: 0 = dia, 1 = noite. */
    aplicar(t: number) {
      planoDia.visible = t < 1;
      planoNoite.visible = t > 0;
      matNoite.opacity = t;
      for (const m of [maoHora, maoMinuto]) m.material.color.setHex(0x24262b).lerp(new Color(0x101116), t);
      retrato.material.color.setHex(0xe9e4dc).lerp(new Color(0x7a6f6c), t); // a luz do quarto naquele canto
      forca = 1 - 0.65 * t;
      for (const v of vapor) v.material.color.set(t >= 0.5 ? 0xc9b8a4 : 0xffffff);
      passoVapor(0.8);
    },
    animar(agora: number, mov: boolean) {
      if (mov) passoVapor(agora / 1000);
      return mov;
    },
    ponteiro(raio: Ray | null) {
      const sobre = !!raio && raio.intersectsSphere(esferaRelogio);
      const mudou = sobre !== rotulo.visible;
      rotulo.visible = sobre;
      return mudou;
    },
  };
}
