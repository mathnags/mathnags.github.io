"""Leva o quarto do Blender ao site: malha leve + luz gravada em textura (dia e noite).

1) preparar: LEVE=1 blender -b --factory-startup -P assar.py -- preparar <local> x.png quarto 1920 1
   monta o quarto (quarto.py), descarta o que a câmera nunca vê, abre os UVs e grava <local>/assar.blend e <local>/saida/quarto.bin
2) assar:    blender -b <local>/assar.blend -P assar.py -- assar <local> <casca|objetos> <dia|noite> <lado px> <amostras>

Formato de quarto.bin (lido por src/cena/modelo.ts): u32 tamanho do cabeçalho, JSON (preenchido até múltiplo de 4), posições u16x3
quantizadas entre min e max, uv u16x2 e índices u32 relativos a cada grupo."""
import bpy, bmesh, sys, os, math, json, struct
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARG = sys.argv[sys.argv.index('--') + 1:]
AQUI = os.path.dirname(os.path.abspath(__file__))
MODO, LOCAL = ARG[0], ARG[1]
CASCA = {'parede', 'piso', 'laje', 'tapete', 'barra', 'portacreme', 'moldura'}
# clicáveis: caixa (coordenadas do site) que contém o centro da peça, e o peso da resolução na textura
GRUPOS = {
    'monitor': ((0.7, 0.763, 0.18), (1.5, 1.47, 0.42), 1.0), 'porta-retrato': ((0.1, 0.682, 2.08), (0.34, 0.97, 2.36), 2.2),
    'mural': ((2.4, 1.0, 0.0), (3.5, 1.9, 0.07), 1.2), 'caderno': ((0.02, 0.6815, 1.38), (0.48, 0.73, 1.9), 2.6),
    'caixa': ((2.95, 0.0, 0.03), (3.45, 0.6, 0.4), 1.5), 'estante': ((3.64, 0.0, 0.0), (4.56, 1.96, 0.36), 1.15),
    'lenco': ((4.9, 1.3, 0.045), (5.3, 1.83, 0.12), 1.3), 'envelope': ((1.77, 0.7605, 0.48), (1.91, 0.78, 0.72), 2.2),
}


def preparar():
    src = open(os.path.join(AQUI, 'quarto.py'), encoding='utf-8').read().split('# ---------- câmera e render ----------')
    sys.argv = ['x', '--'] + ARG[1:]
    g = {'__file__': os.path.join(AQUI, 'quarto.py'), '__name__': 'quarto'}
    exec(compile(src[0], 'quarto.py', 'exec'), g)
    exec(compile(src[1].replace('bpy.ops.render.render(write_still=True)', '').replace("if VISTA == 'quarto':", 'if False:'), 'camera', 'exec'), g)
    cena = bpy.context.scene; v = g['v']; bpy.context.view_layer.update()
    # peças desenhadas ao vivo no site
    for o in list(cena.objects):
        if o.type in ('MESH', 'CURVE') and o.data.materials and o.data.materials[0].name in ('nome', 'cidade'): bpy.data.objects.remove(o)
    ob = lambda o: [o.matrix_world @ Vector(c) for c in o.bound_box]
    for o in list(cena.objects):  # ponteiros do relógio
        if o.type != 'MESH' or not o.visible_camera: continue
        q = ob(o); x, y, z = (min(p.x for p in q), min(p.z for p in q), min(-p.y for p in q)); m = o.data.materials[0].name
        if x > 4.95 and y > 2.2 and 0.015 < z < 0.06 and m in ('grafite', 'laranja'): bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    pecas = [o for o in cena.objects if o.type in ('MESH', 'CURVE') and o.visible_camera]
    bpy.ops.object.select_all(action='DESELECT')
    for o in pecas: o.select_set(True)
    bpy.context.view_layer.objects.active = pecas[0]
    bpy.ops.object.convert(target='MESH')
    listas = {'casca': [], 'objetos': [], 'vidro': [], 'rede': [], 'telas': []}
    ids = ['fundo', *GRUPOS]
    for o in [o for o in cena.objects if o.type == 'MESH' and o.visible_camera]:
        nome = o.data.materials[0].name; me = o.data
        q = ob(o); c = [(min(k) + max(k)) / 2 for k in zip(*[(p.x, p.z, -p.y) for p in q])]
        gid = next((k for k, (a, b, _) in GRUPOS.items() if all(a[i] <= c[i] <= b[i] for i in range(3))), 'fundo')
        if nome in CASCA: gid = 'fundo'
        lista = 'vidro' if nome == 'vidro' else 'rede' if nome == 'rede' else 'telas' if nome == 'tela' or (nome == 'atlas_led' and gid == 'envelope') else 'casca' if nome in CASCA else 'objetos'
        if me.uv_layers: me.uv_layers[0].name = 'arte'
        else: me.uv_layers.new(name='arte')
        at = me.attributes.new('grupo', 'INT', 'FACE'); at.data.foreach_set('value', np.full(len(me.polygons), ids.index(gid), np.int32))
        listas[lista].append(o)
    final = {}
    for k, lista in listas.items():
        bpy.ops.object.select_all(action='DESELECT')
        for o in lista: o.select_set(True)
        bpy.context.view_layer.objects.active = lista[0]
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
        if len(lista) > 1: bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active; o.name = k
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); final[k] = o

    # ---- faces que alguma câmera do site enxerga (as outras não ganham textura nem vão para o arquivo)
    cams = []
    def cam(alvo, az, el, d):
        a, e = math.radians(az), math.radians(el)
        cams.append(v((alvo[0] + d * math.sin(a) * math.cos(e), alvo[1] + d * math.sin(e), alvo[2] + d * math.cos(a) * math.cos(e))))
    for az in (6, 20, 32, 44): [cam((2.75, 1, 1.2), az, el, d) for el in (12, 20, 38) for d in (7, 11)]
    for alvo, az, el in (((1.1, 1.2, 0.3), 0, 0), ((0.2, 0.84, 2.2), 60, 14), ((2.95, 1.45, 0), 0, 0), ((0.25, 0.7, 1.64), 60, 45), ((3.2, 0.27, 0.18), 12, 20), ((4.1, 0.98, 0.3), 0, 0), ((5.1, 1.58, 0.06), -22, 6), ((1.84, 0.77, 0.6), 0, 55)):
        for d in (0.7, 1.4, 2.6, 4.2): cam(alvo, az, el, d)
    vs, fs, des = [], [], 0
    for k in ('casca', 'objetos'):
        me = final[k].data; vs += [w.co.copy() for w in me.vertices]; fs += [[i + des for i in p.vertices] for p in me.polygons]; des += len(me.vertices)
    bvh = BVHTree.FromPolygons(vs, fs); base = 0; visiveis = {}
    for k in ('casca', 'objetos'):
        me = final[k].data; ok = np.zeros(len(me.polygons), bool); virar = []
        for p in me.polygons:
            n, c = p.normal, p.center
            pts = [c] + ([c.lerp(me.vertices[i].co, 0.85) for i in p.vertices] if p.area > 2e-5 else [])
            for ca in cams:
                lado = 1 if n.dot(ca - c) > 0 else -1  # folha modelada ao contrário: vale o lado que a câmera vê (dentro de um sólido o raio bate na parede oposta)
                for q in pts:
                    dv = ca - q; di = dv.length; dv /= di
                    if bvh.ray_cast(q + dv * 0.0006 + n * 0.0002 * lado, dv, di)[0] is None: ok[p.index] = True; break
                if ok[p.index]:
                    if lado < 0: virar.append(p.index)
                    break
        # folga de uma face em volta do que é visível, para não abrir frestas
        viz = np.zeros(len(me.vertices), bool)
        for p in me.polygons:
            if ok[p.index]: viz[list(p.vertices)] = True
        nrm = np.array([any(p.normal.dot(ca - p.center) > 0 for ca in cams) for p in me.polygons])
        ok |= nrm & np.array([p.area < 0.004 and sum(viz[i] for i in p.vertices) >= 2 for p in me.polygons])
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in virar]); bm.to_mesh(me); bm.free()
        visiveis[k] = ok; print(k, 'faces', len(ok), 'viradas', len(virar), 'visiveis', int(ok.sum()), flush=True)

    # ---- UV da gravação: ilhas em escala real, com peso por grupo, e empacotadas
    for k in ('casca', 'objetos'):
        o = final[k]; me = o.data; ok = visiveis[k]
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        uv = me.uv_layers.new(name='assar'); me.uv_layers.active = uv; me.uv_layers['arte'].active_render = True
        me.polygons.foreach_set('select', ok); me.update()
        bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, scale_to_bounds=False, correct_aspect=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
        uv = me.uv_layers['assar']; n = len(me.loops); a = np.empty(n * 2, np.float32); uv.data.foreach_get('uv', a); a = a.reshape(-1, 2)
        gr = np.empty(len(me.polygons), np.int32); me.attributes['grupo'].data.foreach_get('value', gr)
        tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
        peso = np.array([1.0] + [q[2] for q in GRUPOS.values()], np.float32)
        pf = peso[gr]; ce = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', ce); ce = ce.reshape(-1, 3)
        pf[ce[:, 2] > 2.7] = 0.25 if k == 'objetos' else 1  # LED
        if k == 'objetos': pf[(ce[:, 0] < 0.13) & (ce[:, 2] > 1.35) & (ce[:, 1] < -1.15)] = 0.5  # persiana
        a *= np.repeat(pf, tot)[:, None]; a[~np.repeat(ok, tot)] = 0
        uv.data.foreach_set('uv', a.ravel())
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=0.0009, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
        uv = me.uv_layers['assar']; uv.data.foreach_get('uv', b := np.empty(n * 2, np.float32)); b = b.reshape(-1, 2); b[~np.repeat(ok, tot)] = 0; uv.data.foreach_set('uv', b.ravel())
        me.uv_layers.active = uv; me.uv_layers['arte'].active_render = True
        areas = sum(p.area for p in me.polygons if ok[p.index]); me.calc_loop_triangles()
        ocup = 0.0
        for t in me.loop_triangles:
            if ok[t.polygon_index]: p0, p1, p2 = (b[i] for i in t.loops); ocup += abs((p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])) / 2
        print(k, f'area {areas:.1f} m2, ocupacao {ocup:.2f}, px/m em 4096: {4096 * math.sqrt(ocup / areas):.0f}', flush=True)

    # ---- arquivo do site
    partes = []
    for k, o in final.items():
        if k == 'telas': continue
        me = o.data; me.calc_loop_triangles(); ok = visiveis.get(k, np.ones(len(me.polygons), bool))
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1)
        uvs = np.zeros(len(me.loops) * 2, np.float32)
        (me.uv_layers['assar'] if k in visiveis else me.uv_layers['arte']).data.foreach_get('uv', uvs); uvs = uvs.reshape(-1, 2)
        gr = np.empty(len(me.polygons), np.int32); me.attributes['grupo'].data.foreach_get('value', gr)
        T = len(me.loop_triangles); tl = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tp = np.empty(T, np.int32); me.loop_triangles.foreach_get('polygon_index', tp)
        lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv); tl = tl.reshape(-1, 3)
        for gi, gid in enumerate(ids if k in visiveis else ['fundo']):
            sel = tl[ok[tp] & (gr[tp] == gi)] if k in visiveis else tl
            if len(sel): l = sel.ravel(); partes.append((k, gid, co[lv[l]], np.clip(uvs[l], 0, 1)))
    mn = np.min([p[2].min(0) for p in partes], 0); mx = np.max([p[2].max(0) for p in partes], 0)
    cab, P, U, I = [], [], [], []
    for k, gid, co, uvs in partes:
        q = np.concatenate([np.round((co - mn) / (mx - mn) * 65535), np.round(uvs * 65535)], 1).astype(np.uint16)
        u, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel().astype(np.uint32)
        # renumera na ordem de uso: índices vizinhos comprimem melhor e aproveitam o cache da GPU
        ordem = np.full(len(u), -1, np.int64); prim, pos = np.unique(inv, return_index=True); ordem[prim[np.argsort(pos)]] = np.arange(len(u))
        nu = np.empty_like(u); nu[ordem] = u
        cab.append({'atlas': k, 'id': gid, 'v': len(u), 'i': len(inv)}); P.append(nu[:, :3]); U.append(nu[:, 3:]); I.append(ordem[inv].astype(np.uint32))
    h = json.dumps({'min': [round(float(x), 6) for x in mn], 'max': [round(float(x), 6) for x in mx], 'partes': cab}, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    P = np.concatenate(P).tobytes(); P += b'\0' * (-len(P) % 4)
    with open(os.path.join(LOCAL, 'saida', 'quarto.bin'), 'wb') as f: f.write(struct.pack('<I', len(h)) + h + P + np.concatenate(U).tobytes() + np.concatenate(I).tobytes())
    print('triangulos', sum(c['i'] for c in cab) // 3, 'vertices', sum(c['v'] for c in cab), flush=True)
    for c in cab: print('  ', c)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(LOCAL, 'assar.blend'))


def noite():
    """Luar fraco pela janela, LED da parede, luminária e telas acesas."""
    L, W = bpy.data.lights, bpy.data.worlds['w'].node_tree
    L['sol'].energy = 1.2; L['sol'].color = (0.55, 0.68, 1)
    L['ceu'].energy = 7; L['ceu'].color = (0.35, 0.5, 1)
    L['frente'].energy = 17; L['frente'].color = (0.55, 0.62, 1)
    W.nodes['Background'].inputs[0].default_value = (0.35, 0.42, 0.75, 1); W.nodes['Background'].inputs[1].default_value = 0.05
    f = lambda m, x: setattr(bpy.data.materials[m].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', x)
    f('led', 48); f('bulbo', 25); f('tela', 0.35); f('codigo', 1.6)
    # luminária: foco quente da cabeça para o tampo
    p, alvo = Vector((1.9, -0.2, 1.36)), Vector((1.3, -0.5, 0.76)); d = (alvo - p).normalized()
    s = L.new('luminaria', 'SPOT'); s.energy = 16; s.color = (1, 0.72, 0.42); s.spot_size = 1.75; s.spot_blend = 0.5; s.shadow_soft_size = 0.03
    o = bpy.data.objects.new('luminaria', s); bpy.context.scene.collection.objects.link(o); o.location = p + d * 0.1; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('-Z', 'Y')


def gpu():
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    bpy.context.scene.cycles.device = 'GPU'


def assar():
    alvo, hora, lado, amostras = ARG[2], ARG[3], int(ARG[4]), int(ARG[5])
    cena = bpy.context.scene; gpu()
    if hora == 'noite': noite()
    if alvo == 'ver':  # prévia da câmera do site
        r = cena.render; r.resolution_x = lado; r.resolution_y = lado * 9 // 16; r.filepath = os.path.join(LOCAL, 'saida', f'ver-{hora}.png'); cena.cycles.samples = amostras; bpy.ops.render.render(write_still=True); return
    o = bpy.data.objects[alvo]; im = bpy.data.images.new('assado', lado, lado, float_buffer=True, alpha=True)
    for m in o.data.materials:
        n = m.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = im
        for q in n: q.select = False
        t.select = True; n.active = t
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    c = cena.cycles; c.samples = amostras; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
    b = cena.render.bake; b.view_from = 'ACTIVE_CAMERA'; b.margin = 4; b.margin_type = 'EXTEND'
    bpy.ops.object.bake(type='COMBINED', use_clear=True)
    s = cena.render.image_settings; s.file_format = 'PNG'; s.color_mode = 'RGB'; s.color_depth = '8'
    im.save_render(os.path.join(LOCAL, 'saida', f'{alvo}-{hora}.png'), scene=cena); print('OK', alvo, hora)


def cidade():
    """Vista da janela com a mesma curva de cor do render. assar.py -- cidade <local>"""
    cena = bpy.context.scene; s = cena.render.image_settings; s.file_format = 'PNG'; s.color_mode = 'RGB'
    for hora, arq, forca in (('dia', 'saopaulo.png', 1.5), ('noite', 'saopaulo-noite.png', 0.9)):
        im = bpy.data.images.load(os.path.join(LOCAL, 'tex', arq)); w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
        c = a[:, :3]; a[:, :3] = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * forca
        f = bpy.data.images.new(hora, w, h, float_buffer=True); f.pixels.foreach_set(a.ravel()); f.save_render(os.path.join(LOCAL, 'saida', f'cidade-{hora}.png'), scene=cena)


{'preparar': preparar, 'assar': assar, 'cidade': cidade}[MODO]()
