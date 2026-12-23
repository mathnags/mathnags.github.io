// Gera public/og.png (1200 × 630, ≤ 150 KB): o quarto 3D ao lado do nome e de "Aberto a oportunidades".
// Uso: com `npm run dev` no ar, node scripts/gerar-og.mjs [caminho do Chrome]
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';

const CHROME = process.argv[2] ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PORTA = 9333;
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const perfil = mkdtempSync(join(tmpdir(), 'og-'));
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORTA}`, `--user-data-dir=${perfil}`, '--no-first-run', '--hide-scrollbars', '--window-size=1200,630', 'about:blank'], { stdio: 'ignore' });

try {
  let alvo;
  for (let i = 0; i < 40 && !alvo; i++) {
    await espera(250);
    alvo = await fetch(`http://127.0.0.1:${PORTA}/json`).then((r) => r.json()).then((l) => l.find((a) => a.type === 'page')).catch(() => undefined);
  }
  const ws = new WebSocket(alvo.webSocketDebuggerUrl);
  await new Promise((ok, erro) => ((ws.onopen = ok), (ws.onerror = erro)));
  let n = 0;
  const cdp = (method, params = {}) =>
    new Promise((ok, erro) => {
      const id = ++n;
      const ler = ({ data }) => {
        const m = JSON.parse(data);
        if (m.id !== id) return;
        ws.removeEventListener('message', ler);
        if (m.error) erro(new Error(m.error.message));
        else ok(m.result);
      };
      ws.addEventListener('message', ler);
      ws.send(JSON.stringify({ id, method, params }));
    });
  const js = async (expression) => (await cdp('Runtime.evaluate', { expression, returnByValue: true })).result.value;

  await cdp('Emulation.setDeviceMetricsOverride', { width: 1200, height: 630, deviceScaleFactor: 2, mobile: false });
  await cdp('Page.enable');
  await cdp('Page.addScriptToEvaluateOnNewDocument', { source: "localStorage.setItem('tema','light');localStorage.setItem('modo','quarto');localStorage.setItem('quarto-intro-vista','1')" });
  await cdp('Page.navigate', { url: 'http://localhost:4321/?calibrar=og' });
  for (let i = 0; (await js("document.documentElement.dataset.cena")) !== 'pronta'; i++) {
    if (i > 60) throw new Error('a cena não ficou pronta em 30 s');
    await espera(500);
  }
  await js(`(() => {
    const s = document.createElement('style');
    s.textContent = \`astro-dev-toolbar, .cena-css3d, .postit-contato, .anot, .anotacoes, .objetos, .topo, .tour, .hud, [class*="dica"] { display: none !important }
      html, body, .palco { background: #f5f2eb !important }
      .palco::before, .palco::after { display: none !important }
      .cena { transform: translate(238px, 0) }
      #og { position: fixed; left: 56px; top: 206px; z-index: 10000; color: #15171c; font: 700 62px/1.12 var(--font-pixel) }
      #og small { display: block; margin-top: 22px; color: #b8400f; font: 700 33px/1.2 var(--font-text) }\`;
    document.head.append(s);
    const d = document.createElement('div');
    d.id = 'og';
    d.innerHTML = 'Matheus<br>Maki Nagano<small>Aberto a oportunidades</small>';
    document.body.append(d);
  })()`);
  await espera(5000); // fim do voo de chegada da câmera
  const { data } = await cdp('Page.captureScreenshot', { format: 'png' });
  const info = await sharp(Buffer.from(data, 'base64')).resize(1200, 630).png({ palette: true, quality: 90, effort: 10, colours: 200 }).toFile('public/og.png');
  console.log(`public/og.png ${info.width}×${info.height}, ${(info.size / 1024).toFixed(0)} KB`);
  await cdp('Browser.close').catch(() => {});
} finally {
  chrome.kill();
  await espera(800);
  rmSync(perfil, { recursive: true, force: true, maxRetries: 5 });
}
