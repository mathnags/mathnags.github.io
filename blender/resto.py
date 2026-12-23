"""Restante do quarto realista. Executado por quarto.py (usa os mesmos ajudantes: caixa, cil, grade, fio, M...). Posições de src/cena."""
ATLAS = 2048


def arte(nome, arq, rug=0.6, emite=0.0, verniz=0.0):
    """Material com imagem por UV."""
    m, n, l, b = base_mat(nome)
    i = n.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(TEX, arq))
    l.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rug; b.inputs['Coat Weight'].default_value = verniz
    if emite: l.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emite
    M[nome] = m


def recorte(o, x, y, l, a, lado=ATLAS):
    """Leva o UV 0-1 do objeto para o retângulo (em px, origem no canto de cima) do atlas."""
    for d in o.data.uv_layers.active.data:
        d.uv = ((x + d.uv[0] * l) / lado, 1 - (y + (1 - d.uv[1]) * a) / lado)
    return o


def cartaz(l, a, p, mat, r=(0, 0, 0), pai=None, px=None):
    """Plano com UV, de frente para +z."""
    o = grade(1, 1, lambda u, w: ((u - 0.5) * l, (w - 0.5) * a, 0), mat, pai)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = rot(r); o.location = v(p)
    return recorte(o, *px) if px else o


def faixas_imagem(o, escolha, mats, n=384):
    """Malha leve: as faixas viram uma imagem por UV, com a cor de cada material (a malha não tem resolução para elas)."""
    CORF = {'amarelo': 0xE4B232, 'marrom': 0x6A4629, 'jaqueta': 0x1B1C20, 'canelado': 0x282A30, 'laranja': 0xD9692B}
    base = o.data.materials[0].name; pal = [lin(CORF[k]) for k in (base, *mats)]
    m, nn_, ll_, bb_ = base_mat(base + '_faixas'); im = bpy.data.images.new(m.name, n, n, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels = [k for j in range(n) for i in range(n) for k in pal[escolha((i + 0.5) / n, (j + 0.5) / n)]]; im.pack()
    t = nn_.new('ShaderNodeTexImage'); t.image = im; ll_.new(t.outputs[0], bb_.inputs['Base Color']); bb_.inputs['Roughness'].default_value = 0.6
    o.data.materials[0] = m
    return o


def faixas(o, escolha, mats):
    """Materiais extras por face: escolha(u, v) -> índice."""
    if LEVE: return faixas_imagem(o, escolha, mats)
    for k in mats: o.data.materials.append(M[k])
    uv = o.data.uv_layers.active.data
    for f in o.data.polygons:
        c = [uv[i].uv for i in f.loop_indices]
        f.material_index = escolha(sum(q[0] for q in c) / len(c), sum(q[1] for q in c) / len(c))
    return o


def suave(a, c, x):
    x = min(1, max(0, (x - a) / (c - a))); return x * x * (3 - 2 * x)


def ruido(x, y, z=0.0): return noise.noise(Vector((x, y, z)))


arte('atlas', 'atlas.png', 0.55); arte('atlas_led', 'atlas.png', 0.2, 0.7); arte('gravura', 'kanagawa.jpg', 0.7); arte('lombada', 'atlas.png', 0.35, verniz=0.3)
M.update(
    portacreme=liso('portacreme', 0xEDE4D2, 0.42, grao=0.06, escala=140),
    porta=foto('porta', 'oak_veneer_01', 1.3, relevo=0.2, rug=0.42, val=0.62, sat=1.05),
    chumbo=trama('chumbo', 0x3A424A, 0x4B555E, 0.0022, felpa=0.1), petroleo=trama('petroleo', 0x1D434C, 0x2B5963, 0.0022, felpa=0.1),
    fita=trama('fita', 0x17181B, 0x26282C, 0.0015, felpa=0.1),
    jaqueta=liso('jaqueta', 0x1B1C20, 0.5, grao=0.25, escala=1400), canelado=trama('canelado', 0x202227, 0x33363D, 0.002, felpa=0.3),
    laranja=liso('laranja', 0xD9692B, 0.5, grao=0.2, escala=1400),
    amarelo=trama('amarelo', 0xDDA722, 0xEBBE42, 0.0016, felpa=0.3), marrom=trama('marrom', 0x5E3D25, 0x764F33, 0.0016, felpa=0.3),
    terracota=liso('terracota', 0x9C5F48, 0.85, grao=0.3, escala=180), terra=trama('terra', 0x2A1D13, 0x4A3524, 0.012, felpa=0),
    haste=liso('haste', 0x56793A, 0.5), azulmetal=liso('azulmetal', 0x2F629F, 0.3, 0.75), latao=liso('latao', 0xD2A24A, 0.28, 1.0),
    paginas=liso('paginas', 0xEFE7D6, 0.95, grao=0.4, escala=60), caixote=trama('caixote', 0xB98F5C, 0xCBA473, 0.004, felpa=0),
    pele=liso('pele', 0xE6DFD2, 0.45), tecidoverde=trama('tecidoverde', 0x5F8077, 0x7A9A91, 0.002),
    lampada=luzcor('lampada', 0xFFE3B0, 1.2),
)
# cortiça: grãos claros e escuros
M['cortica'], kn, kl, kb = base_mat('cortica')
tc = kn.new('ShaderNodeTexCoord'); vo = kn.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 170
rp = kn.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = lin(0x9A6B3C); rp.color_ramp.elements[1].color = lin(0xD9AE78); rp.color_ramp.elements[0].position = 0.1; rp.color_ramp.elements[1].position = 0.75
kl.new(tc.outputs['Object'], vo.inputs['Vector']); kl.new(vo.outputs['Color'], rp.inputs[0]); kl.new(rp.outputs[0], kb.inputs['Base Color']); kb.inputs['Roughness'].default_value = 0.95
bu = kn.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.5; bu.inputs['Distance'].default_value = 0.002; kl.new(vo.outputs['Distance'], bu.inputs['Height']); kl.new(bu.outputs[0], kb.inputs['Normal'])
# folhas: verde com variação e um pouco de luz atravessando
for nome, c1, c2 in (('folha', 0x2F5F27, 0x477F35), ('folhaclara', 0x4C8234, 0x6B9E48)):
    M[nome] = trama(nome, c1, c2, 0.06, rug=0.38, felpa=0)
    fb = M[nome].node_tree.nodes['Principled BSDF']; fb.inputs['Subsurface Weight'].default_value = 0.12; fb.inputs['Subsurface Radius'].default_value = (0.02, 0.04, 0.01)

# ---------- estante ----------
for x in (3.665, 4.535): caixa((0.03, 1.95, 0.34), (x, 0.975, 0.17), 'nogueira', raio=0.002)
PR = [0.42, 0.8, 1.18, 1.56]; CH = [0.05, 0.4325, 0.8125, 1.1925, 1.5725]; DIV = [4.2, 3.957, 4.285, 3.957, None]
for y in (0.035, 1.935): caixa((0.84, 0.03, 0.34), (4.1, y, 0.17), 'nogueira', raio=0.002)
for y in PR: caixa((0.84, 0.025, 0.325), (4.1, y, 0.17), 'nogueira', raio=0.002)
for f_, x in enumerate(DIV):
    if x:
        topo = PR[f_] - 0.0125; caixa((0.02, topo - CH[f_], 0.32), (x, (topo + CH[f_]) / 2, 0.17), 'nogueira', raio=0.002)
caixa((0.86, 1.93, 0.008), (4.1, 0.975, 0.006), 'nogueira', raio=0)
CORES = [0x5F7F77, 0x2D4470, 0xE4DDCC, 0xB98F5C, 0xA6332B, 0xC96A4E, 0x2B2E35, 0x7C5536, 0xD8B25A]
for i, c in enumerate(CORES): M[f'l{i}'] = trama(f'l{i}', c, c, 0.001, rug=0.7, felpa=0.1)


def livro(x, y, l, h, p, rz=0.0, deitado=False):
    """Capa dura: duas capas, lombada curva para +z, miolo recuado e faixas na lombada."""
    k = random.randrange(len(CORES)); g_ = vazio((x, y, 0.03 + p / 2 + random.uniform(0, 0.02)))
    g_.rotation_quaternion = rot((0, random.uniform(-0.12, 0.12), PI / 2)) if deitado else rot((0, 0, rz))
    y0 = 0 if deitado else h / 2
    for s in (-1, 1): caixa((0.0028, h, p), (s * (l / 2 - 0.0014), y0, 0), f'l{k}', raio=0.0009, pai=g_, seg=2)
    grade(10, 1, lambda a, c: ((a - 0.5) * l, y0 + (c - 0.5) * h, p / 2 + 0.004 * math.sin(a * PI)), f'l{k}', g_, esp=0.002)
    caixa((l - 0.005, h - 0.01, p - 0.008), (0, y0, -0.001), 'paginas', raio=0, pai=g_)
    if random.random() < 0.65:
        m_ = 'latao' if k in (0, 1, 4, 6) else 'grafite'
        for d in (0.36, 0.3): grade(10, 1, lambda a, c, d=d: ((a - 0.5) * (l + 0.0006), y0 + d * h + (c - 0.5) * 0.004, p / 2 + 0.0016 + 0.004 * math.sin(a * PI)), m_, g_)


def fila(xa, xb, y, inclina=False):
    x = xa
    while True:
        l = random.uniform(0.022, 0.045)
        if x + l > xb: break
        livro(x + l / 2, y, l, random.uniform(0.2, 0.285), random.uniform(0.17, 0.22)); x += l + 0.0015
    if inclina: livro(x + 0.045, y + 0.003, 0.026, 0.235, 0.18, rz=math.radians(12))


def pilha(x, y, n, larg):
    for k in range(n): livro(x, y + 0.013 + k * 0.027, 0.026, larg - k * 0.015, 0.16, deitado=True)


M.update(tom=liso('tom', 0xDDB48C, 0.5), caqui=trama('caqui', 0xB79C6B, 0xC7AE80, 0.0012, felpa=0.1), marinho=trama('marinho', 0x24304A, 0x303E5C, 0.0012, felpa=0.1), cabelo=liso('cabelo', 0x4A3022, 0.6, grao=0.3, escala=300))


def boneco(x, y, camisa, short, meia, tenis, maos, escala=1.35):
    """Boneco de vinil genérico (não é personagem): cabeça grande, olhos e sorriso. maos: pontos da mão esquerda e direita."""
    g = vazio((x, y, 0.2)); g.scale = (escala,) * 3
    cil(0.036, 0.038, 0.006, (0, 0.003, 0), 'nogueira', pai=g, raio=0.002)
    for d in (-1, 1):
        haste((d * 0.0135, 0.09, 0), (d * 0.015, 0.05, 0.001), 0.0088, 'tom', g); haste((d * 0.015, 0.047, 0.001), (d * 0.0155, 0.016, 0), 0.0096, meia, g)
        haste((d * 0.0125, 0.096, 0), (d * 0.0145, 0.07, 0), 0.0128, short, g); esf(0.0125, (d * 0.016, 0.0135, 0.005), tenis, (0.9, 0.65, 1.45), g)
        o_ = (d * 0.029, 0.143, 0); m_ = maos[0 if d < 0 else 1]; c_ = ((o_[0] + m_[0]) / 2 + d * 0.012, (o_[1] + m_[1]) / 2 - 0.004, m_[2] * 0.4)
        k = tuple(o_[i] + (c_[i] - o_[i]) * 0.75 for i in range(3)); haste(o_, k, 0.0098, camisa, g); esf(0.0098, o_, camisa, pai=g)
        fio([k, c_, m_], 0.0068, 'tom', g); esf(0.0092, m_, 'tom', pai=g)
    t_ = vazio((0, 0.122, 0), pai=g); almofada(0.06, 0.066, 0.04, lambda a, b_, c: (a * (1 - 1.4 * c), -c, b_), camisa, t_, pot=3.4)
    cil(0.009, 0.01, 0.014, (0, 0.158, 0), 'tom', pai=g); esf(0.034, (0, 0.192, 0), 'tom', (1, 1, 0.97), g)
    for d in (-1, 1): esf(0.0036, (d * 0.0125, 0.194, 0.0302), 'borracha', (1, 1.25, 0.6), g); esf(0.006, (d * 0.0335, 0.19, 0), 'tom', (0.6, 1, 0.8), g)
    fio([(-0.0085, 0.182, 0.0308), (0, 0.1785, 0.0318), (0.0085, 0.182, 0.0308)], 0.0011, 'borracha', g)
    esf(0.0352, (0, 0.199, -0.0055), 'cabelo', (1, 0.97, 1), g)
    return g


def jogador(x, y):
    """Vôlei: camisa azul com faixa, joelheiras, faixa na cabeça, bola no braço e a outra mão acenando."""
    g = boneco(x, y, 'azulmetal', 'marinho', 'branco', 'branco', ((-0.052, 0.112, 0.022), (0.058, 0.196, 0.012)))
    for d in (-1, 1): haste((d * 0.0148, 0.062, 0.001), (d * 0.015, 0.05, 0.001), 0.0112, 'borracha', g)
    caixa((0.05, 0.007, 0.002), (0, 0.127, 0.0205), 'amarelo', raio=0.0009, pai=g); caixa((0.05, 0.003, 0.002), (0, 0.119, 0.0208), 'branco', raio=0.0009, pai=g)
    toro(0.0352, 0.0027, (0, 0.208, -0.005), 'amarelo', (PI / 2 - 0.12, 0, 0), g)
    b = recorte(grade(48, 24, lambda a, c: (0.023 * math.sin((1 - c) * PI) * math.cos(a * 2 * PI), 0.023 * math.cos((1 - c) * PI), 0.023 * math.sin((1 - c) * PI) * math.sin(a * 2 * PI)), 'atlas', g), 801, 1, 510, 254)
    b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = rot((0.5, 0.7, 0.2)); b.location = v((-0.056, 0.133, 0.03))


def escoteiro(x, y):
    """Escotismo: camisa cáqui, lenço amarelo e marrom, chapéu de aba, mochila e bastão."""
    g = boneco(x, y, 'caqui', 'marinho', 'caqui', 'marrom', ((-0.05, 0.1, 0.012), (0.056, 0.128, 0.026)))
    haste((0.058, 0.007, 0.03), (0.056, 0.225, 0.028), 0.0032, 'nogueira', g)
    toro(0.0155, 0.0052, (0, 0.152, 0.002), 'amarelo', (PI / 2 + 0.25, 0, 0), g)
    for d in (-1, 1): fio([(d * 0.013, 0.153, 0.014), (d * 0.005, 0.142, 0.022), (d * 0.004, 0.133, 0.0245), (d * 0.011, 0.116, 0.0235)], 0.0042, 'amarelo', g); esf(0.0044, (d * 0.0112, 0.1155, 0.0235), 'marrom', pai=g)
    toro(0.0058, 0.0026, (0, 0.137, 0.0235), 'marrom', (PI / 2, 0, 0), g)
    cil(0.054, 0.055, 0.0032, (0, 0.214, -0.003), 'marrom', pai=g, raio=0.0014); cil(0.02, 0.0335, 0.03, (0, 0.23, -0.003), 'marrom', pai=g, raio=0.006); cil(0.0325, 0.034, 0.006, (0, 0.2185, -0.003), 'fita', pai=g, raio=0.001)
    caixa((0.05, 0.056, 0.026), (0, 0.125, -0.033), 'petroleo', raio=0.009, pai=g)
    for d in (-1, 1): fio([(d * 0.02, 0.152, -0.02), (d * 0.021, 0.157, 0.004), (d * 0.0215, 0.14, 0.0205), (d * 0.022, 0.105, 0.0195)], 0.0024, 'petroleo', g)


def tubo_diploma(x, y, cor, tampa):
    cil(0.023, 0.023, 0.3, (x, y + 0.15, 0.17), cor)
    for d in (0.0125, 0.2875): cil(0.026, 0.026, 0.028, (x, y + d, 0.17), tampa, raio=0.003)


caixa((0.3, 0.115, 0.22), (3.84, CH[0] + 0.0575, 0.18), 'caixote', raio=0.004); caixa((0.306, 0.035, 0.226), (3.84, CH[0] + 0.115, 0.18), 'caixote', raio=0.004)
caixa((0.24, 0.07, 0.19), (3.845, CH[0] + 0.168, 0.18), 'branco', raio=0.006); caixa((0.05, 0.022, 0.002), (3.84, CH[0] + 0.06, 0.2915), 'papel', raio=0)
pilha(4.09, CH[0], 3, 0.17)
torno([(0, 0), (0.04, 0), (0.062, 0.05), (0.06, 0.11), (0.032, 0.18), (0.028, 0.215), (0.036, 0.235), (0.031, 0.233), (0.024, 0.21), (0, 0.19)], 'terracota', vazio((4.36, CH[0], 0.17)))
fila(3.69, 3.93, CH[1]); fila(3.975, 4.28, CH[1]); pilha(4.41, CH[1], 3, 0.18)
fila(3.69, 4.0, CH[2], True); escoteiro(4.18, CH[2]); tubo_diploma(4.36, CH[2], 'caixote', 'l4'); tubo_diploma(4.44, CH[2], 'papel', 'marrom')
jogador(3.82, CH[3]); fila(3.975, 4.24, CH[3], True); pilha(4.42, CH[3], 3, 0.17)
fila(3.69, 4.1, CH[4], True)
for x, gi in ((4.27, 0.2), (4.43, -0.2)):
    q = vazio((x, CH[4] + 0.068, 0.12 + (0.05 if gi < 0 else 0)), gi, -0.16)
    caixa((0.165, 0.13, 0.014), (0, 0, 0), 'nogueira', raio=0.003, pai=q); cartaz(0.142, 0.107, (0, 0, 0.0075), 'atlas', pai=q, px=(0, 1700, 360, 270))

# ---------- mural de cortiça e crachás ----------
caixa((1.0, 0.78, 0.02), (2.95, 1.45, 0.012), 'cortica', raio=0)
for y in (1.855, 1.045): caixa((1.06, 0.032, 0.034), (2.95, y, 0.017), 'porta', raio=0.004)
for x in (2.435, 3.465): caixa((0.032, 0.842, 0.034), (x, 1.45, 0.017), 'porta', raio=0.004)
for i, gi in enumerate((-3, 2, -2)):
    q = vazio((2.95 + (i - 1) * 0.3, 1.77, 0.026)); q.rotation_quaternion = rot((0, 0, math.radians(gi)))
    esf(0.009, (0, 0, 0.007), 'latao', (1, 1, 0.8), q)
    fita = ('l1', 'l4', 'tecidoverde')[i]
    for s in (-1, 1): grade(12, 2, lambda a, c, s=s: (s * (0.004 + 0.03 * math.sin(a * PI * 0.62)) + (c - 0.5) * 0.009, -a * 0.128, 0.004 + 0.006 * math.sin(a * PI)), fita, q, esp=0.0012)
    caixa((0.026, 0.02, 0.007), (0.012, -0.13, 0.005), 'alum', raio=0.003, pai=q); caixa((0.012, 0.022, 0.004), (0.004, -0.146, 0.005), 'alum', raio=0.0015, pai=q)
    caixa((0.2, 0.3, 0.004), (0, -0.305, 0.004), 'branco', raio=0.0019, pai=q); cartaz(0.192, 0.288, (0, -0.305, 0.0064), 'atlas', pai=q, px=(i * 256, 0, 256, 384))

# ---------- porta ----------
caixa((0.85, 2.04, 0.04), (5.1, 1.025, 0.012), 'portacreme', raio=0.003)
for yc, h in ((1.45, 0.98), (0.5, 0.62)):
    for s in (-1, 1):
        caixa((0.6, 0.022, 0.012), (5.1, yc + s * h / 2, 0.036), 'portacreme', raio=0.005); caixa((0.022, h + 0.022, 0.012), (5.1 + s * 0.3, yc, 0.036), 'portacreme', raio=0.005)
for x in (4.638, 5.562): caixa((0.075, 2.12, 0.034), (x, 1.06, 0.017), 'moldura', raio=0.005)
caixa((1.0, 0.075, 0.034), (5.1, 2.095, 0.017), 'moldura', raio=0.005)
cil(0.026, 0.026, 0.008, (4.745, 1.0, 0.036), 'alum', r=(PI / 2, 0, 0)); fio([(4.745, 1.0, 0.036), (4.745, 1.0, 0.085), (4.76, 1.0, 0.09), (4.865, 1.0, 0.088)], 0.0085, 'alum')
cil(0.018, 0.018, 0.006, (4.745, 0.9, 0.035), 'alum', r=(PI / 2, 0, 0)); caixa((0.004, 0.014, 0.002), (4.745, 0.9, 0.0385), 'borracha', raio=0)
for y in (0.35, 1.7): cil(0.008, 0.008, 0.09, (5.525, y, 0.036), 'alum')

# ---------- lenço escoteiro amarelo com duas faixas marrons, em pano com caimento ----------
cil(0.007, 0.007, 0.05, (5.1, 1.8, 0.055), 'alum', r=(PI / 2, 0, 0)); esf(0.012, (5.1, 1.8, 0.082), 'alum')
LG, LA = 0.18, 0.47


def pano(a, c):
    t = 1 - c; x = (a - 0.5) * 2 * (LG * (1 - t) + 0.004); lado = abs(a - 0.5) * 2
    return (5.1 + x, 1.795 - t * LA - 0.02 * lado ** 2 * (1 - t), 0.052 + 0.011 * math.sin(x * 62 + 0.6) * (1 - 0.5 * t) + 0.006 * math.sin(x * 121 + 2) * (1 - t) + 0.01 * (1 - lado))


def faixa_lenco(u, w):
    d = min(LG * w * (1 - abs(u - 0.5) * 2) * 0.93, LA * (1 - w))  # distância até a borda mais próxima
    return 1 if d < 0.008 or 0.018 < d < 0.028 else 0


faixas(grade(150, 190, pano, 'amarelo', esp=0.0025), faixa_lenco, ['marrom'])
toro(0.021, 0.0075, (5.1, 1.61, 0.072), 'nogueira', (1.3, 0, 0))

# ---------- mochila ----------
mo = vazio((3.2, 0.005, 0.19), 0.1, -0.12)


def corpo_mochila(x, y, z):
    h = 0.235 - z; am = 1 - 0.16 * suave(0.3, 0.47, h)
    return (x * am + 0.003 * ruido(h * 14, y * 20), h, y * (1 - 0.25 * suave(0.28, 0.47, h)) + 0.004 * ruido(x * 11, h * 11, 3))


almofada(0.32, 0.47, 0.19, corpo_mochila, 'chumbo', mo, pot=5)
almofada(0.262, 0.23, 0.085, lambda x, y, z: (x, 0.15 - z + 0.002 * ruido(x * 20, z * 20), 0.098 + y + 0.004 * ruido(x * 14, z * 14, 5)), 'petroleo', mo, pot=5)
almofada(0.335, 0.215, 0.055, lambda x, y, z: (x, 0.03 + y, z), 'petroleo', mo, pot=6)
fio([(-0.108, 0.232, 0.138), (-0.06, 0.247, 0.142), (0.06, 0.247, 0.142), (0.108, 0.232, 0.138)], 0.0028, 'alum', mo); caixa((0.009, 0.032, 0.003), (0.085, 0.225, 0.146), 'fita', raio=0.001, pai=mo)
fio([(-0.135, 0.3, 0.075), (-0.13, 0.41, 0.07), (-0.07, 0.444, 0.062), (0.07, 0.444, 0.062), (0.13, 0.41, 0.07), (0.135, 0.3, 0.075)], 0.003, 'alum', mo); caixa((0.009, 0.036, 0.003), (-0.128, 0.37, 0.083), 'fita', raio=0.001, r=(0, 0, 0.1), pai=mo)
caixa((0.265, 0.13, 0.012), (0, 0.455, -0.03), 'alum', raio=0.005, pai=mo)
grade(24, 3, lambda a, c: (0.055 * math.cos(PI * a), 0.455 + 0.045 * math.sin(PI * a), -0.055 + (c - 0.5) * 0.022), 'fita', mo, esp=0.004)
for s in (-1, 1): grade(30, 4, lambda a, c, s=s: (s * (0.12 + 0.052 * math.sin(a * PI)), 0.43 - 0.36 * a, -0.085 - 0.012 * math.sin(a * PI) + (c - 0.5) * 0.045), 'fita', mo, esp=0.008)
for i in range(3): cartaz(0.09, 0.0225, (-0.05 + (0.05 if i == 1 else 0), 0.19 - i * 0.036, 0.1448 - 0.0008 * i), 'atlas', pai=mo, px=(0, 400 + i * 70, 256, 64))

# ---------- jaqueta no cabide ----------
JX = 1.75
cil(0.008, 0.008, 0.03, (JX, 2.24, 0.015), 'aco', r=(PI / 2, 0, 0)); fio([(JX, 2.12, 0.05), (JX, 2.19, 0.05), (JX + 0.012, 2.235, 0.045), (JX, 2.255, 0.04), (JX - 0.012, 2.24, 0.035)], 0.0022, 'alum')
fio([(JX - 0.13, 2.0, 0.05), (JX - 0.06, 2.055, 0.05), (JX, 2.1, 0.05), (JX + 0.06, 2.055, 0.05), (JX + 0.13, 2.0, 0.05)], 0.009, 'nogueira')


def tronco(a, c):
    t = a * 2 * PI; y = 1.5 + 0.565 * c + 0.035 * suave(0.88, 1, c)
    larg = 0.178 + 0.012 * math.sin(c * PI) - 0.118 * suave(0.9, 1.0, c) - 0.012 * (1 - suave(0, 0.09, c)); prof = 0.042 + 0.012 * math.sin(c * PI) - 0.012 * suave(0.88, 1, c)
    dob = (0.007 * math.sin(t * 9 + 2.5 * c) * (1 - c * 0.6) + 0.014 * ruido(math.cos(t) * 2.5, c * 5, math.sin(t) * 2)) * suave(0.03, 0.14, c)
    can = 0.0016 * math.sin(t * 90) * (1 - suave(0.075, 0.095, c))
    return (JX + (larg + dob + can) * math.cos(t), y, 0.058 + (prof + dob + can) * math.sin(t))


faixas(grade(360, 90, tronco, 'jaqueta', esp=0.003), lambda u, w: 1 if w < 0.085 else 0, ['canelado'])


def manga(s):
    def f(a, c):
        t = a * 2 * PI; q = 1 - c  # q: 0 no ombro, 1 no punho
        cx = JX + s * (0.135 + 0.13 * q ** 0.75); cy = 2.035 - 0.53 * q; r_ = 0.064 - 0.02 * q - 0.012 * suave(0.88, 0.93, q)
        dob = (0.006 * math.sin(q * 34 + 2 * math.sin(t)) + 0.012 * ruido(math.cos(t) * 2, q * 7, s * 4)) * (1 - suave(0.8, 0.9, q)) * suave(0, 0.12, q)
        can = 0.0014 * math.sin(t * 26) * suave(0.89, 0.92, q)
        return (cx + (r_ + dob + can) * math.cos(t), cy + 0.25 * (r_ + dob) * math.cos(t) * -s, 0.056 + (r_ * 0.78 + dob + can) * math.sin(t))
    faixas(grade(110, 150, f, 'jaqueta', esp=0.003), lambda u, w: 2 if 1 - w > 0.9 else (1 if 0.52 < 1 - w < 0.565 or 0.6 < 1 - w < 0.645 else 0), ['laranja', 'canelado'])


for s in (-1, 1): manga(s)
grade(80, 12, lambda a, c: (JX + (0.062 + 0.008 * c + 0.0012 * math.sin(a * 80 * PI)) * math.cos(a * 2 * PI), 2.075 + 0.055 * c - 0.012 * math.sin(a * 2 * PI), 0.056 + (0.036 + 0.006 * c + 0.0012 * math.sin(a * 80 * PI)) * math.sin(a * 2 * PI)), 'canelado', esp=0.004)
fio([(JX, 1.52, 0.102), (JX, 1.62, 0.117), (JX, 1.78, 0.121), (JX, 1.95, 0.116), (JX, 2.07, 0.099)], 0.0032, 'alum'); caixa((0.007, 0.028, 0.003), (JX, 2.035, 0.111), 'alum', raio=0.001)

# ---------- monstera ----------
VX, VZ = 0.55, 2.72; antes = set(bpy.data.objects)
torno([(0, 0), (0.105, 0), (0.112, 0.008), (0.14, 0.27), (0.152, 0.272), (0.155, 0.32), (0.143, 0.322), (0.14, 0.285), (0, 0.285)], 'terracota', vazio((VX, 0, VZ)))
grade(40, 12, lambda a, c: (VX + 0.139 * c * math.cos(-a * 2 * PI), 0.296 + 0.012 * ruido(c * 5 * math.cos(a * 2 * PI), c * 5 * math.sin(a * 2 * PI)), VZ + 0.139 * c * math.sin(-a * 2 * PI)), 'terra')


def folha(base, az, elev, tam, mat, seme):
    """Monstera: coração com cortes entre as nervuras, nervura central e queda na ponta."""
    dy = Vector((math.cos(az) * math.cos(elev), math.sin(elev), math.sin(az) * math.cos(elev))); dx = dy.cross(Vector((0, 1, 0))).normalized(); dn = dx.cross(dy)

    def ponto(u, w):
        s = (u - 0.5) * 2; m_ = abs(s)
        larg = 0.56 * math.sin(PI * min(1, w * 1.02) ** 0.62) ** 0.75 if 0 < w < 0.98 else 0
        fase = (w * 5.2 + 0.15 + seme * 0.1) % 1
        larg *= 1 - 0.55 * (1 - suave(0.05, 0.13, abs(fase - 0.5))) * suave(0.12, 0.25, w) * (1 - suave(0.78, 0.9, w))
        x = s * larg; y = w + 0.30 * m_ * larg - 0.42 * m_ ** 1.5 * (1 - suave(0, 0.32, w)) - 0.05
        z = 0.20 * m_ * larg - 0.34 * w * w + 0.02 * math.sin(m_ * 5 + w * 26) * m_
        return tuple(Vector(base) + (dx * x + dy * y + dn * z) * tam)
    grade(26, 170, ponto, mat, esp=0.0012)
    fio([tuple(Vector(ponto(0.5, w)) + dn * 0.0012) for w in (0.03, 0.2, 0.4, 0.6, 0.8, 0.95)], 0.0018, 'haste')


FOL = [((0.30, 0.70, 3.18), 2.9, 0.15, 0.34, 0), ((0.44, 0.60, 3.47), 1.9, -0.05, 0.31, 1), ((0.80, 0.68, 3.36), 0.55, 0.1, 0.34, 0), ((0.66, 0.88, 3.08), -0.6, 0.3, 0.31, 1),
       ((0.48, 1.0, 3.22), 1.9, 0.45, 0.33, 0), ((0.72, 0.52, 3.12), -0.9, 0.0, 0.26, 1), ((0.60, 0.8, 3.44), 1.2, 0.2, 0.3, 0), ((0.38, 0.88, 3.02), -2.2, 0.35, 0.28, 1)]
for i, (b_, az, el_, tam, clara) in enumerate(FOL):
    b_ = (b_[0], b_[1], b_[2] - 0.53)  # FOL foi desenhada com o vaso em z 3,25
    meio = (VX + (b_[0] - VX) * 0.35, 0.3 + (b_[1] - 0.3) * 0.72, VZ + (b_[2] - VZ) * 0.35)
    fio([(VX + 0.03 * math.cos(i * 2.4), 0.28, VZ + 0.03 * math.sin(i * 2.4)), meio, b_], 0.0048, 'haste'); folha(b_, az, el_, tam, 'folhaclara' if clara else 'folha', i)

# menor e mais para dentro, para não tampar o porta-retrato na cômoda (capítulo 1)
vs_ = vazio((0.42, 0, 2.74)); vs_.scale = (0.7, 0.7, 0.7)
for o_ in set(bpy.data.objects) - antes - {vs_}:
    if not o_.parent: o_.parent = vs_; o_.matrix_parent_inverse = Matrix.Translation(-v((VX, 0, VZ)))

# ---------- vôlei: bola, joelheiras; garrafa térmica ----------
bo = recorte(grade(96, 48, lambda a, c: (0.105 * math.sin((1 - c) * PI) * math.cos(a * 2 * PI), 0.105 * math.cos((1 - c) * PI), 0.105 * math.sin((1 - c) * PI) * math.sin(a * 2 * PI)), 'atlas'), 801, 1, 510, 254)
bo.rotation_mode = 'QUATERNION'; bo.rotation_quaternion = rot((0.5, 0.7, 0.2)); bo.location = v((3.98, 0.12, 1.95))
for x_, z, gi in ((4.27, 2.2, 0.35), (4.52, 2.22, -0.25)):
    q = vazio((x_, 0.014, z), gi)

    def tubo(a, c):
        t = a * 2 * PI; b_ = abs(c - 0.5) * 2; r_ = 0.054 + 0.004 * math.sin(c * 60) * suave(0.7, 0.8, b_) + 0.004 * ruido(math.cos(t) * 2, c * 6, z)
        return ((c - 0.5) * 0.19, 0.047 + r_ * 0.82 * math.sin(t), r_ * 1.08 * math.cos(t))
    grade(64, 60, tubo, 'canelado', q, esp=0.004)
    almofada(0.115, 0.088, 0.026, lambda x, y, z_: (x, 0.095 + y - 4.2 * z_ * z_, z_), 'jaqueta', q)
gt = vazio((4.9, 0.014, 2.02), 0.6)
torno([(0, 0), (0.030, 0), (0.0325, 0.004), (0.0325, 0.19), (0.030, 0.203), (0.028, 0.206), (0, 0.206)], 'azulmetal', gt); cil(0.029, 0.03, 0.045, (0, 0.23, 0), 'plast', pai=gt, raio=0.004)
recorte(grade(8, 1, lambda a, c: (0.0304 * math.cos((0.5 - a) * 1.1), 0.222 + 0.017 * c, 0.0304 * math.sin((0.5 - a) * 1.1)), 'atlas_led', gt), 800, 270, 128, 64)

# ---------- sobre a cômoda (tampo y 0,68): porta-retrato e caderno ----------
pr_ = vazio((0.2, 0.806, 2.22)); pr_.rotation_quaternion = conj(Matrix.Rotation(PI / 2 - 0.25, 3, 'Y') @ Matrix.Rotation(-0.14, 3, 'X'))
for s in (-1, 1): caixa((0.022, 0.25, 0.018), (s * 0.089, 0, 0), 'nogueira', raio=0.003, pai=pr_); caixa((0.157, 0.022, 0.018), (0, s * 0.114, 0), 'nogueira', raio=0.003, pai=pr_)
caixa((0.16, 0.21, 0.004), (0, 0, 0), 'papel', raio=0, pai=pr_); caixa((0.122, 0.165, 0.002), (0, 0, 0.0025), 'tecidoverde', raio=0, pai=pr_)
cil(0.026, 0.026, 0.0012, (0, 0.026, 0.0042), 'grafite', r=(PI / 2, 0, 0), pai=pr_, raio=0)
grade(24, 1, lambda a, c: (0.052 * math.cos(a * PI) * c, -0.08 + 0.07 * math.sin(a * PI) * c, 0.0042), 'grafite', pr_)
caixa((0.03, 0.2, 0.004), (0, -0.015, -0.045), 'nogueira', raio=0.001, r=(0.35, 0, 0), pai=pr_)
cn_ = vazio((0.25, 0.681, 1.64), PI / 2 - 0.15)
caixa((0.41, 0.004, 0.285), (0, 0.002, 0), 'couro', raio=0.0018, pai=cn_)


def alt(t): return 0.004 + 0.017 * math.sin(min(1, t * 2.4) * PI / 2) * (1 - 0.72 * t)


for s in (-1, 1):
    for z in (-0.135, 0.135): grade(24, 1, lambda a, c, z=z: (s * 0.196 * a, 0.004 + (alt(a) - 0.004) * c, z), 'paginas', cn_)
    grade(1, 1, lambda a, c: (s * 0.196, 0.004 + (alt(1) - 0.004) * c, (a - 0.5) * 0.27), 'paginas', cn_)
    recorte(grade(24, 2, lambda a, c: ((a if s > 0 else a - 1) * 0.196, alt(a if s > 0 else 1 - a), (0.5 - c) * 0.27), 'atlas', cn_), 0 if s < 0 else 512, 1000, 512, 640)
fio([(0.05, 0.026, 0.05), (0.15, 0.021, -0.02)], 0.0042, 'azulmetal', cn_, tipo='POLY')

# ---------- cantinho: tapete redondo e pufe baixo (até 0,6 m para não tampar a estante) ----------
M['pufe'] = trama('pufe', 0x5F7A72, 0x7A9389, 0.004)
for raio_, y_, mat_ in ((0.78, 0.006, 'barra'), (0.69, 0.0095, 'tapete')):
    tr_ = grade(*((64, 3) if LEVE else (120, 40)), lambda a, c, R=raio_, y=y_: (4.4 + R * c * math.cos(-a * 2 * PI), y + 0.0022 * noise.noise(Vector((R * c * math.cos(a * 2 * PI) * 90, R * c * math.sin(a * 2 * PI) * 90, 2))), 1.75 + R * c * math.sin(-a * 2 * PI)), mat_)
    tr_.modifiers.new('w', 'WELD').merge_threshold = 0.0005; q = tr_.modifiers.new('s', 'SOLIDIFY'); q.thickness = 0.008; q.offset = 0
pf = vazio((4.55, 0.012, 1.55))
po = torno([(0, 0), (0.24, 0), (0.275, 0.02), (0.295, 0.09), (0.3, 0.19), (0.295, 0.29), (0.272, 0.35), (0.2, 0.378), (0.1, 0.374), (0, 0.366)], 'pufe', pf)
q = po.modifiers.new('u', 'SUBSURF'); q.levels = q.render_levels = 0 if LEVE else 2
for y_, r_ in ((0.335, 0.281), (0.045, 0.284)): toro(r_, 0.005, (0, y_, 0), 'pufe', (PI / 2, 0, 0), pf)
cil(0.016, 0.018, 0.012, (0, 0.371, 0), 'pufe', pai=pf, raio=0.004)

# ---------- lombadas com nome nos estojos da prateleira ----------
for i in range(8): cartaz(0.0135, 0.183, (0.183, 1.657, 0.285 + i * 0.0165), 'lombada', r=(0, PI / 2, 0), px=(1201 + i * 50, 1000, 40, 543))

# ---------- quadro A Grande Onda (domínio público) ----------
QH = 0.7 * 350 / 512; QX, QY = 0.93, 1.91  # acima dos monitores
for s in (-1, 1):
    caixa((0.84, 0.024, 0.026), (QX, QY + s * (QH / 2 + 0.058), 0.013), 'nogueira', raio=0.004); caixa((0.024, QH + 0.14, 0.026), (QX + s * 0.408, QY, 0.013), 'nogueira', raio=0.004)
caixa((0.82, QH + 0.12, 0.008), (QX, QY, 0.006), 'papel', raio=0); cartaz(0.7, QH, (QX, QY, 0.0112), 'gravura')

# ---------- relógio (hora fixa no render; no site segue São Paulo) ----------
rl = vazio((5.1, 2.4, 0.0)); RR = [0.15, 0.152, 0.148, 0.139, 0.136, 0.136]; RZ = [0, 0.02, 0.034, 0.036, 0.03, 0.012]
grade(72, 5, lambda a, c: (RR[round(c * 5)] * math.cos(a * 2 * PI), RR[round(c * 5)] * math.sin(a * 2 * PI), RZ[round(c * 5)]), 'aco', rl)
fc = grade(48, 1, lambda a, c: (0.137 * c * math.cos(a * 2 * PI), 0.137 * c * math.sin(a * 2 * PI), 0.014), 'atlas', rl)
for lp, d in zip(fc.data.loops, fc.data.uv_layers.active.data):
    q = fc.data.vertices[lp.vertex_index].co; d.uv = ((1400 + q.x / 0.137 * 228) / ATLAS, 1 - (1800 - q.z / 0.137 * 228) / ATLAS)
for ang, comp, larg in ((-305, 0.07, 0.009), (-60, 0.105, 0.006)):
    t = math.radians(ang); caixa((larg, comp, 0.002), (-math.sin(t) * comp * 0.4, math.cos(t) * comp * 0.4, 0.02 + 0.003 * (larg < 0.008)), 'grafite', raio=0.0009, r=(0, 0, t), pai=rl)
cil(0.008, 0.008, 0.006, (0, 0, 0.024), 'laranja', r=(PI / 2, 0, 0), pai=rl)


# ---------- LED reto no alto da parede: perfil de alumínio com difusor ----------
M['led'] = luzcor('led', 0xFFE6BC, 9)
caixa((5.4, 0.022, 0.016), (2.8, 2.715, 0.008), 'alum', raio=0.002); caixa((5.38, 0.014, 0.008), (2.8, 2.715, 0.018), 'led', raio=0.003)

# ---------- nome na parede (no site é texto de verdade; aqui só para a imagem) ----------
M['nome'], nn, nl, nb = base_mat('nome'); ni = nn.new('ShaderNodeTexImage'); ni.image = bpy.data.images.load(os.path.join(TEX, 'atlas.png'), check_existing=False); ni.image.colorspace_settings.name = 'Non-Color'
nl.new(ni.outputs[0], nb.inputs['Alpha']); nb.inputs['Base Color'].default_value = lin(0x1B1D22); nb.inputs['Roughness'].default_value = 0.6
cartaz(2.0, 2.0 * 200 / 1380, (1.4, 2.42, 0.006), 'nome', px=(0, 650, 1380, 200))
# tela do celular
cartaz(0.0715, 0.156, (0, 0.0092, 0), 'atlas_led', r=(-PI / 2, 0, 0), pai=ce, px=(1400, 0, 288, 628))
