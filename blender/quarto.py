"""Piloto do quarto realista: canto da mesa, de dia. Coordenadas de entrada iguais às da cena Three.js (x, y para cima, z para a frente).
Uso: blender -b --factory-startup -P quarto.py -- <pasta tex/hdri> <saida.png> <geral|mesa> <largura> <amostras>"""
import bpy, bmesh, math, random, sys, os
from mathutils import Matrix, Vector, Quaternion, noise

BASE, SAIDA, VISTA, LARG, AMOSTRAS = sys.argv[sys.argv.index('--') + 1:]
TEX = os.path.join(BASE, 'tex')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
cena = bpy.context.scene
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
PI = math.pi
LEVE = os.environ.get('LEVE') == '1'  # malha simplificada para o site (assar.py)
random.seed(7)


def v(p):
    return Vector((p[0], -p[2], p[1]))


def conj(m):
    return (C @ m @ C.transposed()).to_quaternion()


def rot(r):
    """Euler XYZ do Three.js -> quaternion do Blender."""
    return conj(Matrix.Rotation(r[0], 3, 'X') @ Matrix.Rotation(r[1], 3, 'Y') @ Matrix.Rotation(r[2], 3, 'Z'))


def lin(h):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(((h >> s) & 255) / 255) for s in (16, 8, 0)) + (1,)


# ---------- materiais ----------
def base_mat(nome):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    n = m.node_tree.nodes
    return m, n, m.node_tree.links, n['Principled BSDF']


def liso(nome, cor, rug=0.5, metal=0.0, grao=0.0, escala=400, verniz=0.0):
    m, n, l, b = base_mat(nome)
    b.inputs['Base Color'].default_value = lin(cor)
    b.inputs['Roughness'].default_value = rug
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = verniz
    if grao:
        tc = n.new('ShaderNodeTexCoord'); no = n.new('ShaderNodeTexNoise'); bu = n.new('ShaderNodeBump')
        no.inputs['Scale'].default_value = escala
        bu.inputs['Strength'].default_value = grao
        bu.inputs['Distance'].default_value = 0.001
        l.new(tc.outputs['Object'], no.inputs['Vector']); l.new(no.outputs[0], bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal'])
    return m


def foto(nome, arq, metros, giro=(0, 0, 0), tinta=None, forca=0.0, relevo=0.25, rug=None, sat=1.0, val=1.0):
    """Textura fotográfica por projeção em caixa, em metros de mundo."""
    m, n, l, b = base_mat(nome)
    geo = n.new('ShaderNodeNewGeometry'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / metros,) * 3
    mp.inputs['Rotation'].default_value = giro
    l.new(geo.outputs['Position'], mp.inputs['Vector'])

    def img(k, cor):
        i = n.new('ShaderNodeTexImage')
        i.image = bpy.data.images.load(os.path.join(TEX, f'{arq}_{k}_2k.jpg'))
        i.projection = 'BOX'; i.projection_blend = 0.1
        if not cor:
            i.image.colorspace_settings.name = 'Non-Color'
        l.new(mp.outputs[0], i.inputs['Vector'])
        return i
    r = img('rough', False)
    if os.path.exists(os.path.join(TEX, f'{arq}_diff_2k.jpg')):
        hs = n.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
        d = img('diff', True)
        l.new(d.outputs[0], hs.inputs['Color'])
        saida, altura = hs.outputs[0], d.outputs[0]
        if tinta is not None:
            mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'
            mx.inputs[0].default_value = forca
            l.new(saida, mx.inputs[6]); mx.inputs[7].default_value = lin(tinta)
            saida = mx.outputs[2]
        l.new(saida, b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = lin(tinta); altura = r.outputs[0]
    if rug is None:
        l.new(r.outputs[0], b.inputs['Roughness'])
    else:
        b.inputs['Roughness'].default_value = rug
    bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = relevo; bu.inputs['Distance'].default_value = 0.002
    l.new(altura, bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal'])
    return m


def trama(nome, cor, cor2, passo, rug=0.95, felpa=0.4):
    """Tecido: ruído fino em duas cores, relevo e felpa."""
    m, n, l, b = base_mat(nome)
    tc = n.new('ShaderNodeTexCoord'); no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1 / passo; no.inputs['Detail'].default_value = 6
    rp = n.new('ShaderNodeMix'); rp.data_type = 'RGBA'; rp.inputs[6].default_value = lin(cor); rp.inputs[7].default_value = lin(cor2)
    l.new(tc.outputs['Object'], no.inputs['Vector']); l.new(no.outputs[0], rp.inputs[0]); l.new(rp.outputs[2], b.inputs['Base Color'])
    bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.6; bu.inputs['Distance'].default_value = 0.002
    l.new(no.outputs[0], bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rug; b.inputs['Sheen Weight'].default_value = felpa
    return m


def tela(nome, arq, forca):
    m, n, l, b = base_mat(nome)
    i = n.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(TEX, arq))
    l.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = forca
    b.inputs['Base Color'].default_value = (0.01, 0.01, 0.01, 1); b.inputs['Roughness'].default_value = 0.25
    return m


def luzcor(nome, cor, forca):
    m, n, l, b = base_mat(nome)
    b.inputs['Emission Color'].default_value = lin(cor); b.inputs['Emission Strength'].default_value = forca
    b.inputs['Base Color'].default_value = lin(cor)
    return m


M = dict(
    parede=foto('parede', 'white_plaster_02', 1.6, tinta=0xE6DCC9, forca=0.75, relevo=0.35, rug=0.92),
    piso=foto('piso', 'laminate_floor_02', 1.9, relevo=0.3, val=1.25, sat=0.95, rug=0.42),
    laje=foto('laje', 'walnut_veneer', 1.2, relevo=0.1, val=0.5),
    tampo=foto('tampo', 'oak_veneer_01', 1.1, giro=(0, 0, PI / 2), relevo=0.25, rug=0.36, sat=0.98, val=1.0),
    nogueira=foto('nogueira', 'walnut_veneer', 0.9, relevo=0.2, rug=0.45),
    carvalho=foto('carvalho', 'white_oak_veneer', 1.0, giro=(PI / 2, 0, 0), relevo=0.2, rug=0.5, val=1.1),
    branco=liso('branco', 0xEDEBE6, 0.38, grao=0.03),
    moldura=liso('moldura', 0xE9E6DF, 0.45, grao=0.05, escala=120),
    aco=liso('aco', 0x17181B, 0.42, 0.6, grao=0.12, escala=900),
    plast=liso('plast', 0x1C1D20, 0.5, grao=0.12, escala=1500),
    plastcl=liso('plastcl', 0xD9D7D1, 0.5, grao=0.08, escala=1500),
    cromo=liso('cromo', 0xC9CCD0, 0.2, 1.0),
    alum=liso('alum', 0x9A9EA5, 0.35, 1.0),
    borracha=liso('borracha', 0x101113, 0.7),
    ceramica=liso('ceramica', 0xEFEBE2, 0.22, verniz=0.6),
    cafe=liso('cafe', 0x2A1408, 0.1),
    vidro_preto=liso('vidro_preto', 0x08090A, 0.08),
    couro=foto('couro', 'brown_leather', 0.35, tinta=0x18191B, forca=0.93, relevo=0.6, rug=0.55),
    malha=trama('malha', 0x202226, 0x33363B, 0.0025, felpa=0.15),
    cortina=trama('cortina', 0x5F7A72, 0x7A9389, 0.003),
    tapete=foto('tapete', 'dirty_carpet', 0.5, tinta=0xE0D6C4, forca=0.72, relevo=1.0, rug=0.98),
    barra=foto('barra', 'dirty_carpet', 0.5, tinta=0x55756B, forca=0.75, relevo=1.0, rug=0.98),
    feltro=trama('feltro', 0x96281F, 0xB0382C, 0.003, felpa=0),
    papel=liso('papel', 0xF4F0E6, 0.9),
    grafite=liso('grafite', 0x33363C, 0.45, grao=0.1, escala=1500),
    tela=tela('tela', 'tela.png', 1.0), codigo=tela('codigo', 'codigo.png', 1.3),
)
M['vidro'], _, _, vb = base_mat('vidro')
vb.inputs['Base Color'].default_value = (0.9, 0.97, 1, 1); vb.inputs['Alpha'].default_value = 0.14; vb.inputs['Roughness'].default_value = 0.03


# ---------- geometria ----------
def por(o, p, r=(0, 0, 0), mat=None, pai=None, suave=False):
    cena.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = rot(r); o.location = v(p)
    if mat: o.data.materials.append(M[mat])
    if pai: o.parent = pai
    if suave:
        for f in o.data.polygons: f.use_smooth = True
    return o


def de_bm(bm):
    me = bpy.data.meshes.new('m'); bm.to_mesh(me); bm.free()
    return bpy.data.objects.new('m', me)


def caixa(d, p, mat, r=(0, 0, 0), raio=0.003, pai=None, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(d[0], d[2], d[1]), verts=bm.verts)
    o = por(de_bm(bm), p, r, mat, pai, raio > 0)
    if raio:
        q = o.modifiers.new('b', 'BEVEL'); q.width = min(raio, min(d) * 0.49); q.segments = 1 if LEVE else seg; q.limit_method = 'NONE'
        q.harden_normals = True
    return o


def cil(r1, r2, h, p, mat, r=(0, 0, 0), pai=None, seg=48, raio=0.0015):
    """r1 no topo, r2 na base (como CylinderGeometry)."""
    if LEVE: seg = 12 if max(r1, r2) < 0.02 else 24
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r2, radius2=r1, depth=h)
    o = por(de_bm(bm), p, r, mat, pai, True)
    q = o.modifiers.new('b', 'BEVEL'); q.width = max(raio, 0.0002); q.segments = 1 if LEVE else 3; q.angle_limit = 0.9; q.harden_normals = True
    return o


def esf(r, p, mat, e=(1, 1, 1), pai=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40 if not LEVE else 12 if r < 0.015 else 24, v_segments=24 if not LEVE else 8 if r < 0.015 else 14, radius=r)
    bmesh.ops.scale(bm, vec=(e[0], e[2], e[1]), verts=bm.verts)
    return por(de_bm(bm), p, (0, 0, 0), mat, pai, True)


def fio(pts, raio, mat, pai=None, tipo='NURBS', ciclico=False):
    cu = bpy.data.curves.new('fio', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = raio; cu.bevel_resolution = 6 if not LEVE else 1 if raio < 0.008 else 2; cu.resolution_u = 16 if not LEVE else 2 if len(pts) > 12 else 5; cu.use_fill_caps = True
    s = cu.splines.new(tipo); s.points.add(len(pts) - 1)
    for q, p in zip(s.points, pts): q.co = (*v(p), 1)
    s.use_cyclic_u = ciclico
    if tipo == 'NURBS': s.order_u = min(4, len(pts)); s.use_endpoint_u = not ciclico
    o = bpy.data.objects.new('fio', cu); cena.collection.objects.link(o); cu.materials.append(M[mat])
    if pai: o.parent = pai
    return o


def haste(a, c, raio, mat, pai=None):
    return fio([a, c], raio, mat, pai, tipo='POLY')


def toro(R, r, p, mat, rr=(0, 0, 0), pai=None):
    """Toro no plano XY (como no Three.js)."""
    o = fio([(R * math.cos(i * PI / 16), R * math.sin(i * PI / 16), 0) for i in range(32)], r, mat, pai, ciclico=True)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = rot(rr); o.location = v(p)
    return o


def grade(nu, nv, f, mat, pai=None, esp=0.0):
    """Superfície f(u, v) -> ponto Three.js, com UV."""
    if LEVE: nu, nv = (n if n <= 24 else max(24, min(64, n // 3)) for n in (nu, nv))
    bm = bmesh.new(); vs = [[bm.verts.new(v(f(i / nu, j / nv))) for j in range(nv + 1)] for i in range(nu + 1)]
    uv = bm.loops.layers.uv.new()
    for i in range(nu):
        for j in range(nv):
            fc = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
            for lp, (a, c) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[uv].uv = (a / nu, c / nv)
    o = de_bm(bm); cena.collection.objects.link(o); o.data.materials.append(M[mat])
    for q in o.data.polygons: q.use_smooth = True
    if pai: o.parent = pai
    if esp: q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = esp; q.offset = 0
    return o


def torno(perfil, mat, pai, esp=0.0):
    k = len(perfil) - 1
    return grade(64, k, lambda a, c: (perfil[round(c * k)][0] * math.cos(-a * 2 * PI), perfil[round(c * k)][1], perfil[round(c * k)][0] * math.sin(-a * 2 * PI)), mat, pai, esp)


def vazio(p, ry=0.0, rx=0.0, pai=None):
    o = bpy.data.objects.new('g', None); cena.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = rot((rx, ry, 0)); o.location = v(p)
    if pai: o.parent = pai
    return o


def almofada(l, p, alt, f0, mat, pai, pot=4):
    """Almofada macia: planta em superelipse, bordas arredondadas; f0 deforma (x, y, z)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=(15 if not LEVE else 9 if max(l, p) > 0.2 else 5), use_grid_fill=True)
    for w in bm.verts:
        x, z, y = w.co.x * 2, -w.co.y * 2, w.co.z * 2
        k = (abs(x) ** pot + abs(z) ** pot) ** (1 / pot); mx = max(abs(x), abs(z))
        if k > 1e-6: x, z = x * mx / k, z * mx / k
        bo = max(0.0, 1 - mx ** 6) ** 0.5
        w.co = v(f0(x * l / 2, y * alt / 2 * (0.35 + 0.65 * bo), z * p / 2))
    o = de_bm(bm); cena.collection.objects.link(o); o.data.materials.append(M[mat]); o.parent = pai
    for q in o.data.polygons: q.use_smooth = True
    if not LEVE: q = o.modifiers.new('u', 'SUBSURF'); q.levels = q.render_levels = 1
    return o


# ---------- casca ----------
PROF = 3.0  # profundidade do chão
caixa((5.72, 0.12, PROF + 0.12), (2.74, -0.066, PROF / 2 - 0.06), 'laje', raio=0.004)
caixa((5.6, 0.012, PROF), (2.8, -0.005, PROF / 2), 'piso', raio=0)
caixa((5.72, 2.8, 0.12), (2.74, 1.4, -0.06), 'parede', raio=0)
for d, p in [((0.12, 1.0, PROF), (-0.06, 0.5, PROF / 2)), ((0.12, 0.7, PROF), (-0.06, 2.45, PROF / 2)), ((0.12, 1.1, 1.35), (-0.06, 1.55, 0.675)), ((0.12, 1.1, PROF - 2.45), (-0.06, 1.55, (PROF + 2.45) / 2))]:
    caixa(d, p, 'parede', raio=0)
caixa((4.6, 0.1, 0.016), (2.3, 0.05, 0.008), 'moldura', raio=0.005)
caixa((0.016, 0.1, PROF), (0.008, 0.05, PROF / 2), 'moldura', raio=0.005)

# ---------- janela: batente, duas folhas, puxador, peitoril, guarnição ----------
for d, p in [((0.14, 0.05, 1.2), (-0.055, 2.105, 1.9)), ((0.14, 0.05, 1.2), (-0.055, 0.995, 1.9)), ((0.14, 1.16, 0.05), (-0.055, 1.55, 1.345)), ((0.14, 1.16, 0.05), (-0.055, 1.55, 2.455))]:
    caixa(d, p, 'moldura', raio=0.004)
for zc in (1.635, 2.165):
    for d, p in [((0.045, 0.055, 0.53), (0, 0.5025, 0)), ((0.045, 0.055, 0.53), (0, -0.5025, 0)), ((0.045, 1.06, 0.055), (0, 0, 0.2375)), ((0.045, 1.06, 0.055), (0, 0, -0.2375))]:
        caixa(d, (-0.06 + p[0], 1.55 + p[1], zc + p[2]), 'moldura', raio=0.006)
caixa((0.012, 0.09, 0.024), (-0.032, 1.5, 1.93), 'alum', raio=0.004)
caixa((0.014, 0.018, 0.1), (-0.014, 1.52, 1.965), 'alum', raio=0.006)
caixa((0.2, 0.032, 1.3), (0.045, 0.975, 1.9), 'moldura', raio=0.008)
for d, p in [((0.018, 0.07, 1.3), (0.009, 2.155, 1.9)), ((0.018, 1.2, 0.07), (0.009, 1.58, 1.285)), ((0.018, 1.2, 0.07), (0.009, 1.58, 2.515))]:
    caixa(d, p, 'moldura', raio=0.005)

# vista de São Paulo pela janela (foto CC0, Wikimedia Commons: "Vista de São Paulo - azul"), só para a câmera
M['cidade'], cn, cl, _ = base_mat('cidade')
cn.clear()
ft = cn.new('ShaderNodeTexImage'); ft.image = bpy.data.images.load(os.path.join(TEX, 'saopaulo.png'))
em = cn.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.5; so = cn.new('ShaderNodeOutputMaterial')
cl.new(ft.outputs[0], em.inputs[0]); cl.new(em.outputs[0], so.inputs[0])
ci = grade(1, 1, lambda a, c: (-0.25, 0.78 + 1.3875 * c, 2.53 - 1.85 * a), 'cidade')
ci.visible_shadow = ci.visible_diffuse = ci.visible_glossy = False


# persiana horizontal de madeira, meio recolhida: deixa a vista aberta e o sol entrar
PX, PT, PB = 0.052, 2.235, 1.70
caixa((0.062, 0.05, 1.36), (PX, PT, 1.9), 'carvalho', raio=0.004)
NL = 12
for i in range(NL): caixa((0.05, 0.003, 1.33), (PX, PT - 0.05 - i * (PT - 0.05 - PB) / NL, 1.9), 'carvalho', r=(0, 0, -0.42), raio=0.0013, seg=2)
for i in range(9): caixa((0.05, 0.003, 1.33), (PX, PB - i * 0.0045, 1.9), 'carvalho', raio=0.0013, seg=2)
caixa((0.052, 0.018, 1.33), (PX, PB - 0.05, 1.9), 'carvalho', raio=0.004)
for z in (1.42, 1.9, 2.38):
    for x in (-0.027, 0.027): haste((PX + x, PT - 0.02, z), (PX + x, PB - 0.05, z), 0.0012, 'papel')
haste((PX + 0.035, PT - 0.02, 1.3), (PX + 0.035, 1.42, 1.3), 0.0014, 'papel'); cil(0.004, 0.007, 0.035, (PX + 0.035, 1.405, 1.3), 'carvalho')

# ---------- prateleira com estojos e controle ----------
for y in (1.55, 1.7925): caixa((0.22, 0.022, 0.6), (0.11, y, 0.55), 'nogueira', raio=0.002)
for z in (0.26, 0.84): caixa((0.22, 0.2205, 0.02), (0.11, 1.67125, z), 'nogueira', raio=0.002)
for i, cor in enumerate([0x7A2A26, 0x24324A, 0x4A4F45, 0x1D1E21, 0x8A2A22, 0x2C4A6B, 0x3B3B40, 0x6B5A3C]):
    M[f'e{i}'] = liso(f'e{i}', cor, 0.35, verniz=0.3)
    caixa((0.135, 0.19, 0.0145), (0.115, 1.657, 0.285 + i * 0.0165), f'e{i}', raio=0.002)
cg = vazio((0.11, 1.575, 0.68), 0.25)
caixa((0.065, 0.026, 0.12), (0, 0.004, 0), 'grafite', raio=0.012, pai=cg)
for s in (-1, 1):
    esf(0.026, (0.03, 0.002, s * 0.055), 'grafite', (1.5, 0.75, 0.85), cg)
    cil(0.009, 0.007, 0.014, (0.015, 0.022, s * 0.024), 'borracha', pai=cg)
    cil(0.004, 0.004, 0.004, (-0.012, 0.018, s * 0.042), 'alum', pai=cg)

# ---------- mesa ----------
caixa((2.1, 0.045, 0.76), (1.2, 0.7375, 0.42), 'tampo', raio=0.005)
for x in (0.21, 2.19):
    for z in (0.09, 0.75):
        caixa((0.045, 0.7, 0.045), (x, 0.362, z), 'aco', raio=0.003); cil(0.02, 0.022, 0.012, (x, 0.006, z), 'borracha')
    for y in (0.035, 0.692): caixa((0.045, 0.045, 0.62), (x, y, 0.42), 'aco', raio=0.003)
for z in (0.09, 0.75): caixa((1.94, 0.045, 0.025), (1.2, 0.692, z), 'aco', raio=0.003)


# ---------- monitores ----------
def monitor(l, a, mat, p, ry, base, pe_z=-0.09):
    gm = vazio(p, ry)
    y0 = 0.762 - p[1]
    caixa((l, a, 0.014), (0, 0, 0), 'plast', raio=0.004, pai=gm)
    caixa((l * 0.62, a * 0.6, 0.035), (0, -0.01, -0.022), 'plast', raio=0.014, pai=gm)
    caixa((l - 0.004, a - 0.004, 0.002), (0, 0, 0.0075), 'vidro_preto', raio=0.001, pai=gm)
    grade(1, 1, lambda u, w: ((u - 0.5) * (l - 0.016), (w - 0.5) * (a - 0.022) + 0.003, 0.0092), mat, gm)
    caixa((0.05, 0.02 - y0, 0.016), (0, y0 / 2 + 0.01, pe_z), 'alum', raio=0.006, pai=gm)
    caixa((0.09, 0.09, 0.05), (0, 0, -0.06), 'plast', raio=0.006, pai=gm)
    caixa((base, 0.009, 0.19), (0, y0 + 0.0045, pe_z + 0.05), 'alum', raio=0.004, pai=gm)


monitor(0.78, 0.455, 'tela', (1.1, 1.22, 0.3), 0, 0.27)
monitor(0.455, 0.78, 'codigo', (0.465, 1.2, 0.32), 0.12, 0.27)  # mesmo painel, na vertical
fio([(1.1, 1.0, 0.2), (1.1, 0.85, 0.1), (1.08, 0.77, 0.07), (1.0, 0.74, 0.02), (0.93, 0.5, 0.05), (0.72, 0.42, 0.12)], 0.0035, 'borracha')
fio([(0.46, 0.95, 0.2), (0.44, 0.82, 0.1), (0.4, 0.765, 0.05), (0.42, 0.7, 0.02), (0.5, 0.5, 0.1)], 0.0035, 'borracha')

# ---------- teclado, mousepad, mouse ----------
kt = vazio((1.05, 0.766, 0.62), 0.02, 0.03)
caixa((0.44, 0.014, 0.14), (0, 0.006, 0), 'plastcl', raio=0.005, pai=kt)
linhas = [[1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.75] + [1] * 11 + [2.25], [2.25] + [1] * 10 + [2.75], [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25]]
for li, linha in enumerate(linhas):
    x = -0.212; u = 0.424 / 15
    for t in linha:
        caixa((t * u - 0.0026, 0.009, 0.0225), (x + t * u / 2, 0.0175, -0.052 + li * 0.026), 'grafite' if 1.5 <= t < 3 else 'branco', raio=0.002, pai=kt, seg=2); x += t * u
caixa((0.32, 0.004, 0.25), (1.46, 0.762, 0.57), 'feltro', raio=0.0015, r=(0, 0.03, 0))
esf(0.032, (1.48, 0.775, 0.57), 'plast', (1, 0.62, 1.75))
cil(0.006, 0.006, 0.006, (1.48, 0.792, 0.545), 'alum', r=(0, 0, PI / 2))

# ---------- caneca ----------
ca = vazio((1.62, 0.76, 0.26), -0.5)
torno([(0.0, 0.003), (0.034, 0.003), (0.04, 0.009), (0.041, 0.05), (0.041, 0.094), (0.0395, 0.096), (0.0375, 0.094), (0.0372, 0.012), (0.0, 0.01)], 'ceramica', ca)
cil(0.0373, 0.0373, 0.002, (0, 0.08, 0), 'cafe', pai=ca, raio=0)
fio([(0.039, 0.078, 0), (0.062, 0.082, 0), (0.073, 0.055, 0), (0.06, 0.024, 0), (0.039, 0.024, 0)], 0.0052, 'ceramica', ca)

# ---------- celular ----------
ce = vazio((1.84, 0.76, 0.6), 0.2)
caixa((0.078, 0.008, 0.162), (0, 0.004, 0), 'alum', raio=0.004, pai=ce); caixa((0.075, 0.001, 0.159), (0, 0.0083, 0), 'vidro_preto', raio=0.0004, pai=ce)

# ---------- luminária articulada ----------
cil(0.075, 0.08, 0.018, (2.1, 0.769, 0.14), 'aco', raio=0.004)
PA, PB, PL = (2.1, 0.78, 0.14), (2.2, 1.16, 0.12), (1.9, 1.36, 0.2)
for dz in (-0.012, 0.012):
    for a, c in ((PA, PB), (PB, PL)): haste((a[0], a[1], a[2] + dz), (c[0], c[1], c[2] + dz), 0.0045, 'aco')
for q in (PA, PB, PL): cil(0.014, 0.014, 0.04, q, 'alum', r=(PI / 2, 0, 0))
dl = (Vector((1.3, 0.76, 0.5)) - Vector(PL)).normalized()
cp = vazio(PL); cp.rotation_quaternion = conj(Vector((0, -1, 0)).rotation_difference(dl).to_matrix())
torno([(0.0, 0.035), (0.022, 0.034), (0.026, 0.0), (0.045, -0.03), (0.07, -0.075), (0.078, -0.115)], 'aco', cp, esp=0.002)
M['bulbo'] = luzcor('bulbo', 0xFFE3B0, 0)
esf(0.026, (0, -0.06, 0), 'bulbo', (1, 1.2, 1), cp)

# ---------- headset no suporte ----------
HX, HZ = 2.03, 0.42
cil(0.06, 0.062, 0.01, (HX, 0.765, HZ), 'aco', raio=0.003); haste((HX, 0.77, HZ), (HX, 0.995, HZ), 0.006, 'aco'); caixa((0.075, 0.014, 0.045), (HX, 1.0, HZ), 'aco', raio=0.006)
for dz in (-0.009, 0, 0.009): fio([(HX + 0.09 * math.cos(i * PI / 12), 0.92 + 0.105 * math.sin(i * PI / 12), HZ + dz) for i in range(13)], 0.0075, 'branco')
for s in (-1, 1):
    cil(0.043, 0.047, 0.026, (HX + s * 0.098, 0.885, HZ), 'branco', r=(0, 0, -s * PI / 2), raio=0.008)
    toro(0.034, 0.013, (HX + s * 0.076, 0.885, HZ), 'couro', (0, PI / 2, 0)); cil(0.03, 0.03, 0.004, (HX + s * 0.112, 0.885, HZ), 'alum', r=(0, 0, PI / 2))
fio([(HX - 0.1, 0.86, HZ + 0.02), (HX - 0.105, 0.83, HZ + 0.06), (HX - 0.09, 0.82, HZ + 0.1)], 0.003, 'borracha')

# ---------- gabinete ----------
gx, gz, gW, gH, gD, gy = 0.55, 0.42, 0.3, 0.45, 0.44, 0.025
for d, p in [((gW, 0.012, gD), (gx, gy + 0.006, gz)), ((gW, 0.012, gD), (gx, gy + gH, gz)), ((gW, gH, 0.008), (gx, gy + gH / 2, gz - gD / 2)), ((0.008, gH, gD), (gx - gW / 2, gy + gH / 2, gz)),
             ((0.014, gH, 0.014), (gx + gW / 2 - 0.007, gy + gH / 2, gz - gD / 2 + 0.007)), ((0.014, gH, 0.014), (gx - gW / 2 + 0.007, gy + gH / 2, gz + gD / 2 - 0.007))]: caixa(d, p, 'branco', raio=0.003)
caixa((gW - 0.02, 0.1, gD - 0.03), (gx, gy + 0.062, gz), 'branco', raio=0.003)
caixa((0.006, 0.3, 0.3), (gx - gW / 2 + 0.03, gy + 0.28, gz - 0.02), 'plast', raio=0.001)
caixa((0.12, 0.045, 0.27), (gx - 0.05, gy + 0.21, gz - 0.02), 'grafite', raio=0.004)
caixa((0.05, 0.08, 0.08), (gx - 0.08, gy + 0.33, gz - 0.06), 'alum', raio=0.004)
for k in (0, 1): caixa((0.035, 0.12, 0.006), (gx - 0.08, gy + 0.33, gz + 0.04 + k * 0.016), 'grafite', raio=0.001)
for i, c in enumerate([0x5B7CFF, 0x9A5BFF, 0x41C8FF]): M[f'rgb{i}'] = luzcor(f'rgb{i}', c, 4)


def ventoinha(p, i):
    gv = vazio(p)
    toro(0.06, 0.004, (0, 0, 0), f'rgb{i}', pai=gv); cil(0.02, 0.02, 0.016, (0, 0, 0), 'plast', r=(PI / 2, 0, 0), pai=gv)
    for k in range(9):
        t = k * 2 * PI / 9
        grade(6, 3, lambda a, c, t=t: ((0.018 + 0.038 * a) * math.cos(t + 0.5 * a + 0.45 * c), (0.018 + 0.038 * a) * math.sin(t + 0.5 * a + 0.45 * c), -0.008 + 0.016 * c), 'grafite', gv)
    for s in (-1, 1):
        caixa((0.14, 0.008, 0.022), (0, s * 0.066, 0), 'branco', raio=0.002, pai=gv); caixa((0.008, 0.14, 0.022), (s * 0.066, 0, 0), 'branco', raio=0.002, pai=gv)


for i, y in enumerate((0.19, 0.34)): ventoinha((gx, gy + y, gz + gD / 2 - 0.03), i)
ventoinha((gx + 0.03, gy + 0.33, gz - gD / 2 + 0.03), 2)
caixa((gW - 0.004, gH - 0.02, 0.004), (gx, gy + gH / 2, gz + gD / 2 - 0.002), 'vidro', raio=0); caixa((0.004, gH - 0.02, gD - 0.004), (gx + gW / 2 - 0.002, gy + gH / 2, gz), 'vidro', raio=0)
for x in (-1, 1):
    for z in (-1, 1): cil(0.014, 0.016, 0.025, (gx + x * (gW / 2 - 0.03), 0.0125, gz + z * (gD / 2 - 0.03)), 'alum')


# ---------- tapete com ondulação e barra ----------
def tap(l, p, y, mat):
    def f(a, c):
        x, z = 1.75 + (a - 0.5) * l, 1.65 - (c - 0.5) * p
        return (x, y + 0.0022 * noise.noise(Vector((x * 90, z * 90, 1))) + 0.0015 * noise.noise(Vector((x * 5, z * 5, 0))), z)
    grade(*((12, 8) if LEVE else (420, 280)), f, mat, esp=0.008)


tap(2.0, 1.3, 0.007, 'barra'); tap(1.8, 1.1, 0.0105, 'tapete')

# ---------- cadeira ergonômica ----------
cd = vazio((2.15, 0, 1.3), -0.6)
almofada(0.51, 0.49, 0.075, lambda x, y, z: (x, 0.475 + y + 0.35 * x * x - (0.55 * (z + 0.12) ** 2 if z < -0.12 else 0), z), 'malha', cd)
almofada(0.47, 0.44, 0.035, lambda x, y, z: (x, 0.432 + y, z), 'plast', cd)
caixa((0.2, 0.045, 0.22), (0, 0.395, 0.02), 'plast', raio=0.012, pai=cd)
cil(0.024, 0.024, 0.16, (0, 0.31, 0), 'cromo', pai=cd); cil(0.032, 0.036, 0.16, (0, 0.17, 0), 'plast', pai=cd, raio=0.003); cil(0.05, 0.055, 0.05, (0, 0.095, 0), 'cromo', pai=cd, raio=0.008)
haste((0.1, 0.4, 0.0), (0.27, 0.385, -0.02), 0.005, 'plast', cd)
for i in range(5):
    t = i * 2 * PI / 5 + 0.3; cx, sx = math.cos(t), -math.sin(t)

    def perna(a, c, cx=cx, sx=sx):
        r_ = 0.03 + 0.27 * a; la = 0.026 - 0.011 * a; h_ = 0.017 - 0.007 * a; g_ = c * 2 * PI
        return (cx * r_ - sx * la * math.cos(g_), 0.1 - 0.028 * a * a + h_ * math.sin(g_), sx * r_ + cx * la * math.cos(g_))
    grade(10, 20, perna, 'cromo', cd)
    rx, rz = cx * 0.29, sx * 0.29
    haste((rx, 0.09, rz), (rx, 0.045, rz), 0.006, 'cromo', cd); gr = vazio((rx, 0.012, rz), t * 1.7 + i, pai=cd)
    for s in (-1, 1): cil(0.027, 0.027, 0.018, (s * 0.013, 0.028, 0.012), 'borracha', r=(0, 0, PI / 2), pai=gr, raio=0.004)
    caixa((0.02, 0.03, 0.045), (0, 0.045, 0.01), 'plast', raio=0.008, pai=gr)
en = vazio((0, 0.49, 0.23), 0, 0.12, cd)


def dorso(x, y):
    """Profundidade do encosto: côncavo na horizontal, curva lombar na vertical."""
    return -0.9 * x * x + 0.027 * math.cos((y - 0.2) / 0.62 * 2 * PI)


def meia(y):
    return 0.17 + 0.075 * math.sin(min(1, max(0, (y - 0.03) / 0.66)) * PI) ** 0.6


def pt(x, y):
    return (x, y, dorso(x, y))


ys = [0.06 + 0.61 * i / 14 for i in range(15)]
fio([pt(meia(y), y) for y in ys] + [pt(0.1, 0.705), pt(0, 0.712), pt(-0.1, 0.705)] + [pt(-meia(y), y) for y in reversed(ys)] + [pt(-0.09, 0.03), pt(0, 0.025), pt(0.09, 0.03)], 0.014, 'plast', en, ciclico=True)
M['rede'], mn, ml, mb = base_mat('rede')
mb.inputs['Base Color'].default_value = lin(0x24262A); mb.inputs['Roughness'].default_value = 0.8
uvn = mn.new('ShaderNodeTexCoord'); mpp = mn.new('ShaderNodeMapping'); mpp.inputs['Scale'].default_value = (110, 150, 1); vo = mn.new('ShaderNodeTexVoronoi'); vo.inputs['Randomness'].default_value = 0
mt = mn.new('ShaderNodeMath'); mt.operation = 'GREATER_THAN'; mt.inputs[1].default_value = 0.33
ml.new(uvn.outputs['UV'], mpp.inputs[0]); ml.new(mpp.outputs[0], vo.inputs['Vector']); ml.new(vo.outputs['Distance'], mt.inputs[0]); ml.new(mt.outputs[0], mb.inputs['Alpha'])
grade(30, 40, lambda a, c: pt((a - 0.5) * 2 * meia(0.03 + 0.67 * c) * (1 if c < 0.93 else 1 - (c - 0.93) * 3), 0.03 + 0.67 * c), 'rede', en)
almofada(0.3, 0.1, 0.03, lambda x, y, z: (x, 0.2 - z, dorso(x, 0.2) + 0.03 + y), 'plast', en)
fio([(0, -0.09, -0.12), (0, -0.07, 0.03), (0, 0.1, 0.075), (0, 0.35, 0.05), (0, 0.6, 0.035), (0, 0.75, 0.04)], 0.018, 'plast', en)
almofada(0.27, 0.13, 0.055, lambda x, y, z: (x, 0.83 - z, 0.01 - 1.3 * x * x + y), 'couro', en)
haste((0, 0.7, 0.04), (0, 0.8, 0.035), 0.012, 'plast', en)
for s in (-1, 1):
    fio([(s * 0.17, 0.42, 0.06), (s * 0.27, 0.41, 0.07), (s * 0.295, 0.45, 0.07), (s * 0.295, 0.58, 0.07)], 0.014, 'plast', cd)
    caixa((0.03, 0.14, 0.045), (s * 0.295, 0.6, 0.07), 'plast', raio=0.008, pai=cd)
    almofada(0.085, 0.27, 0.032, lambda x, y, z, s=s: (s * 0.29 + x, 0.685 + y, z + 0.03), 'borracha', cd)

# ---------- cômoda (volume simples no piloto) ----------
caixa((0.445, 0.55, 1.18), (0.2275, 0.375, 1.9), 'carvalho', raio=0.003); caixa((0.47, 0.03, 1.22), (0.235, 0.665, 1.9), 'carvalho', raio=0.004)
for zc in (1.605, 2.195):
    for r_ in range(4):
        y = 0.175 + r_ * 0.1335; caixa((0.018, 0.127, 0.575), (0.456, y, zc), 'carvalho', raio=0.0025); caixa((0.016, 0.008, 0.11), (0.474, y + 0.03, zc), 'aco', raio=0.003)
for z in (1.38, 2.42):
    for x in (0.06, 0.4): cil(0.02, 0.013, 0.1, (x, 0.05, z), 'carvalho')

exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resto.py'), encoding='utf-8').read(), 'resto.py', 'exec'))

# ---------- luz do dia ----------
s = bpy.data.lights.new('sol', 'SUN'); s.energy = 13; s.angle = 0.012; s.color = (1, 0.9, 0.76)
so = bpy.data.objects.new('sol', s); cena.collection.objects.link(so); so.rotation_mode = 'QUATERNION'
so.rotation_quaternion = (v((1.3, 0, 1.9)) - v((-3.6, 4.4, 2.6))).to_track_quat('-Z', 'Y')
# teto invisível para a câmera: o sol só entra pela janela
te = caixa((5.72, 0.02, PROF + 0.12), (2.74, 2.85, PROF / 2 - 0.06), 'moldura', raio=0); te.visible_camera = False
for d, p in (((0.02, 9, 5.6), (-1.2, 3.0, 5.55)),): caixa(d, p, 'moldura', raio=0).visible_camera = False


def area(nome, p, alvo, lx, ly, w, cor):
    a = bpy.data.lights.new(nome, 'AREA'); a.shape = 'RECTANGLE'; a.size = lx; a.size_y = ly; a.energy = w; a.color = cor
    o = bpy.data.objects.new(nome, a); cena.collection.objects.link(o); o.location = v(p); o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (v(alvo) - v(p)).to_track_quat('-Z', 'Y'); o.visible_camera = False; o.visible_glossy = False


area('ceu', (-0.02, 1.55, 1.9), (2, 0.8, 1.7), 1.0, 1.0, 42, (0.82, 0.91, 1))
area('frente', (4.2, 2.6, 4.6), (1.4, 0.8, 0.6), 3.0, 2.0, 42, (1, 0.965, 0.92))
w = bpy.data.worlds.new('w'); cena.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.93, 0.92, 0.9, 1); bg.inputs[1].default_value = 0.36
wn, wl = w.node_tree.nodes, w.node_tree.links
lpth = wn.new('ShaderNodeLightPath'); fundo = wn.new('ShaderNodeBackground'); fundo.inputs[0].default_value = lin(0xF4F1EA); fundo.inputs[1].default_value = 1.6; mixw = wn.new('ShaderNodeMixShader')
wl.new(lpth.outputs['Is Camera Ray'], mixw.inputs[0]); wl.new(bg.outputs[0], mixw.inputs[1]); wl.new(fundo.outputs[0], mixw.inputs[2]); wl.new(mixw.outputs[0], wn['World Output'].inputs[0])

# ---------- câmera e render ----------
vistas = {'quarto': ((2.75, 1.02, 1.25), 32, 16, 10.2), 'bonecos': ((4.0, 1.2, 0.19), 10, 6, 1.7), 'cantinho': ((4.35, 0.4, 1.6), 30, 22, 3.8), 'direita': ((4.1, 1.15, 0.2), 14, 12, 4.9), 'esquerda': ((0.3, 0.95, 2.45), 62, 16, 4.6), 'mural': ((2.6, 1.35, 0.1), 12, 10, 3.9), 'chao': ((0.6, 0.45, 2.55), 50, 24, 2.7), 'geral': ((1.32, 1.12, 0.75), 32, 20, 5.6), 'mesa': ((1.18, 0.98, 0.42), 22, 17, 2.75)}
alvo, az, el, dist = vistas[VISTA]
a, e = math.radians(az), math.radians(el)
pos = tuple(alvo[i] + dist * k for i, k in enumerate((math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e))))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); cena.collection.objects.link(co); cena.camera = co
co.location = v(pos); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (v(alvo) - v(pos)).to_track_quat('-Z', 'Y')
cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(30)
r = cena.render; r.engine = 'CYCLES'; r.resolution_x = int(LARG); r.resolution_y = int(LARG) * 9 // 16; r.resolution_percentage = 100; r.filepath = SAIDA; r.film_transparent = False
r.image_settings.file_format = 'PNG'
cy = cena.cycles; cy.samples = int(AMOSTRAS); cy.use_denoising = True; cy.sample_clamp_indirect = 6; cy.max_bounces = 8
pr = bpy.context.preferences.addons['cycles'].preferences
for tipo in ('OPTIX', 'CUDA'):
    pr.compute_device_type = tipo; pr.get_devices()
    if any(d.type == tipo for d in pr.devices):
        for d in pr.devices: d.use = d.type == tipo
        cy.device = 'GPU'; print('GPU', tipo); break
cena.view_settings.view_transform = 'AgX'; cena.view_settings.exposure = 0.7
cena.view_settings.look = 'AgX - Medium High Contrast'
if VISTA == 'quarto': bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE, 'quarto-piloto.blend'))
bpy.ops.render.render(write_still=True)
print('OK', len(cena.objects), 'objetos')
