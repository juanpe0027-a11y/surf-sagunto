# Construye un personaje realista en Blender con MPFB y lo exporta a .glb (cuerpo con esqueleto «mixamo», como espera
# js/surfista/cuerpo.js). La cabeza sale de su foto, ya analizada por foto_cara.py: la forma de la cara, la foto sobre toda
# la cabeza, y el pelo, la piel y la barba de los colores de la foto donde la foto no llega. Lo lanza hacer_personaje.py; a mano:
#   blender -b --python herramientas/blender/personaje.py -- <id> <fichas.json> <carpeta-salida> --cara=<carpeta de foto_cara.py> [--fotos]
# Necesita MPFB, el paquete «makehuman_system_assets» y la carpeta .ia de preparar.py (ver herramientas/blender/LEEME.md).
import bpy, sys, os, json, math, subprocess, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from disenos import DISENOS
from bl_ext.blender_org.mpfb.services.humanservice import HumanService

args = sys.argv[sys.argv.index('--') + 1:]
PID, FICHAS, SALIDA, FOTOS = args[0], args[1], args[2], '--fotos' in args
opt = dict(a[2:].split('=', 1) for a in args if a.startswith('--') and '=' in a)
CARA = opt['cara']
PY = os.path.join(AQUI, '.ia', 'venv', 'Scripts', 'python.exe')     # el Python con MediaPipe (preparar.py)
F = json.load(open(FICHAS, encoding='utf-8'))[PID]
D = DISENOS[PID]
TEX = 2048                                         # textura del cuerpo: a 2048 la cara se ve nítida (pendiente: textura aparte para la cabeza)

def srgb(h):                                       # color de la ficha (0xRRGGBB) → [r, g, b] de 0 a 1 (sRGB)
    return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], dtype=np.float32) / 255
def sm(a, b, x):                                   # paso suave de 0 a 1 entre a y b
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------- 0. la foto analizada (foto_cara.py) ----------
def cargar(ruta):                                  # PNG → array (alto, ancho, 4) en sRGB, fila 0 arriba
    im = bpy.data.images.load(ruta); a = np.asarray(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[::-1]
    return np.ascontiguousarray(a)
FOTO = cargar(os.path.join(CARA, 'cara.png'))[:, :, :3]
ZONAS = np.rint(cargar(os.path.join(CARA, 'zonas.png'))[:, :, 0] * 255).astype(int)   # 0 fondo 1 pelo 2 piel 3 cara 4 ropa 5 otros (gafas…)
LF = np.array(json.load(open(os.path.join(CARA, 'puntos.json'))))                    # 478 puntos de MediaPipe (x, y, profundidad) en píxeles
TAM = FOTO.shape[0]
def parches(idx, r=4, zona=None):                  # color mediano alrededor de unos puntos de la cara (solo de esa zona, si se pide)
    caja = lambda a, i: a[int(LF[i, 1]) - r:int(LF[i, 1]) + r, int(LF[i, 0]) - r:int(LF[i, 0]) + r]
    px = np.concatenate([caja(FOTO, i).reshape(-1, 3) for i in idx])
    if zona is not None:
        px = px[np.concatenate([caja(ZONAS, i).ravel() for i in idx]) == zona]
        if len(px) < 40: return None
    return np.median(px, 0)
# Piel: frente y mejillas, pero solo donde la foto es piel de la cara (no casco, gorra ni flequillo); si no, la cara entre ojos y nariz.
PIEL_F = parches([151, 108, 337, 50, 280, 117, 346], zona=3)
if PIEL_F is None:
    banda = np.zeros_like(ZONAS, bool); banda[int(LF[[33, 263], 1].mean()):int(LF[1, 1]), int(LF[[234, 454], 0].min()):int(LF[[234, 454], 0].max())] = True
    PIEL_F = np.median(FOTO[banda & (ZONAS == 3)], 0)
arriba = np.zeros_like(ZONAS, bool); arriba[:int(LF[[33, 263], 1].mean())] = True       # por encima de los ojos (la barba no cuenta)
PELO_F = np.median(FOTO[ZONAS == 1], 0) if (arriba & (ZONAS == 1)).sum() > 0.05 * (ZONAS == 3).sum() else None   # None = calvo (o gorra/casco)
BARBA_F = parches([152, 148, 176, 149, 150, 377, 400, 378, 379, 175])                # barbilla y mandíbula
lum = lambda c: float(np.dot(c, [0.3, 0.59, 0.11]))
CON_BARBA = lum(BARBA_F) < 0.75 * lum(PIEL_F)                                        # la mandíbula, más oscura que la piel
ys, xs = np.where(ZONAS == 5)                      # gafas: «otros» a la altura de los ojos
ojos_y, ojos_x = LF[[33, 263], 1].mean(), np.sort(LF[[33, 263], 0])
en_ojos = (np.abs(ys - ojos_y) < 0.25 * (ojos_x[1] - ojos_x[0])) & (xs > ojos_x[0] - 30) & (xs < ojos_x[1] + 30)
GAFAS = FOTO[ys[en_ojos], xs[en_ojos]] if en_ojos.sum() > 300 else None
print('FOTO piel', PIEL_F, 'pelo', PELO_F, 'barba', CON_BARBA and BARBA_F, 'gafas', GAFAS is not None)

# ---------- 1. el humano de MPFB (sin pelo ni cejas: salen de la foto) ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
info = HumanService._create_default_human_info_dict()
c = D['cuerpo']
info['phenotype'].update(gender=c['sexo'], age=c['edad'], muscle=c['musculo'], weight=c['peso'], height=c['altura'], proportions=0.6)
info['phenotype']['race'] = {'african': 0.9, 'caucasian': 0.08, 'asian': 0.02} if 'african' in D['piel'] else {'caucasian': 0.85, 'african': 0.1, 'asian': 0.05}
proxy_n = 'male1591' if c['sexo'] >= 0.5 else 'female1605'
info.update(rig='mixamo', proxy=f'{proxy_n}/{proxy_n}.proxy', eyes='low-poly/low-poly.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
            hair='', skin_mhmat=D['piel'], skin_material_type='MAKESKIN')
st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 0; st['detailed_helpers'] = False
base = HumanService.deserialize_from_dict(info, st)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
por_fin = lambda s: next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(s)), None)
cuerpo, ojos, cejas = por_fin(proxy_n), por_fin('low-poly'), por_fin('eyebrow001')

def imagen_de(obj):                                # la textura de color que MPFB ha puesto a una pieza
    for slot in obj.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and 'normal' not in n.image.name.lower(): return n.image
def pixeles(img, w=None, h=None):                  # imagen → array (alto, ancho, 4) en sRGB
    if w: img = img.copy(); img.scale(w, h)
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32); img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)
def nueva_imagen(nombre, arr, jpg=True):           # array (alto, ancho, 4) sRGB → imagen de Blender
    img = bpy.data.images.new(nombre, arr.shape[1], arr.shape[0], alpha=not jpg)
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    img.file_format = 'JPEG' if jpg else 'PNG'; img.pack(); return img
piel_img = pixeles(imagen_de(cuerpo), TEX, TEX)

# ---------- 2. puntos de referencia de la cabeza (en reposo) ----------
def vertices(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh(); M = obj.matrix_world
    return np.array([tuple(M @ v.co) for v in me.vertices], dtype=np.float32)
def referencias():                                 # ojos, distancia entre ojos, lo más alto de la cabeza y su centro (fondo)
    global OJO_D, OJO_I, E, DE, TOPE, YC
    vo = vertices(ojos)
    OJO_D, OJO_I = vo[vo[:, 0] < 0].mean(0), vo[vo[:, 0] > 0].mean(0)
    E = (OJO_D + OJO_I) / 2; DE = float(np.linalg.norm(OJO_I - OJO_D))
    vc = vertices(cuerpo)
    cabeza = vc[(vc[:, 2] > E[2] - 0.25) & (np.abs(vc[:, 0]) < 0.12)]
    TOPE, YC = float(cabeza[:, 2].max()), float(np.median(cabeza[:, 1]))
referencias()

# ---------- 3. la forma de la cara de la foto ----------
# Más polígonos en la cabeza (el cuerpo ligero tiene pocos): de la barbilla para arriba, para que el borde quede en el cuello.
bm = bmesh.new(); bm.from_mesh(cuerpo.data)       # (el cuerpo de MPFB está en el origen: local = mundo)
aristas = {e for f in bm.faces if all(v.co.z > E[2] - 0.125 for v in f.verts) for e in f.edges}
bmesh.ops.subdivide_edges(bm, edges=list(aristas), cuts=1, use_grid_fill=True)
bm.to_mesh(cuerpo.data); bm.free(); cuerpo.data.update()

# Foto de frente del modelo, para que MediaPipe encuentre en él los mismos 478 puntos que en la foto.
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 1024
w0 = bpy.data.worlds.new('w0'); w0.use_nodes = True; w0.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.6, 0.6, 1); sc.world = w0
luz0 = bpy.data.objects.new('luz0', bpy.data.lights.new('luz0', 'SUN')); luz0.data.energy = 2.5
luz0.rotation_euler = (math.radians(90), 0, 0); sc.collection.objects.link(luz0)
S = 0.30                                           # ancho de la foto en metros
cam0 = bpy.data.objects.new('cam0', bpy.data.cameras.new('cam0')); cam0.data.type = 'ORTHO'; cam0.data.ortho_scale = S
cam0.location = (E[0], E[1] - 1, E[2]); cam0.rotation_euler = (math.radians(90), 0, 0); sc.collection.objects.link(cam0); sc.camera = cam0
base.hide_render = True
ruta0 = os.path.join(SALIDA, PID + '-mpfb-frente.png'); sc.render.filepath = ruta0; bpy.ops.render.render(write_still=True)
r = subprocess.run([PY, '-I', os.path.join(AQUI, 'foto_cara.py'), 'puntos', ruta0], capture_output=True, text=True)
LR = json.loads(r.stdout.strip().splitlines()[-1])
if LR is None: sys.exit('MediaPipe no encuentra la cara en ' + ruta0)
LR = np.array(LR)
for o in (luz0, cam0): bpy.data.objects.remove(o)

dg = bpy.context.evaluated_depsgraph_get()
arboles = [BVHTree.FromObject(o, dg) for o in (cuerpo, ojos)]
SRC, OK = [], []
for i, (px, py, _) in enumerate(LR[:468]):         # cada punto de la cara del modelo, en 3D (rayo desde la cámara)
    o = Vector((E[0] + (px / 1024 - 0.5) * S, E[1] - 1, E[2] - (py / 1024 - 0.5) * S))
    golpes = [h for h in (a.ray_cast(o, Vector((0, 1, 0))) for a in arboles) if h[0]]
    if golpes: SRC.append(tuple(min(golpes, key=lambda h: h[3])[0])); OK.append(i)
SRC = np.array(SRC)
Q3 = np.stack([LF[:, 0], LF[:, 2], -LF[:, 1]], 1)  # la foto en 3D (x, profundidad, arriba), en píxeles

def umeyama(A, B):                                 # escala, giro y traslado que mejor lleva A sobre B: B ≈ s·R·A + t
    ma, mb = A.mean(0), B.mean(0); a, b = A - ma, B - mb
    U, Sv, Vt = np.linalg.svd(b.T @ a / len(A)); Dm = np.eye(3); Dm[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ Dm @ Vt; s = float(np.trace(np.diag(Sv) @ Dm) / (a ** 2).sum(1).mean())
    return s, R, mb - s * R @ ma
s_f, R_f, t_f = umeyama(Q3[OK], SRC)               # la foto colocada sobre el modelo (también corrige si la cara está algo girada)
DESP = (s_f * Q3[OK] @ R_f.T + t_f) - SRC          # cuánto hay que mover cada punto del modelo para que sea la cara de la foto
print('CARA puntos', len(OK), 'desplazamiento medio (mm)', round(1000 * float(np.linalg.norm(DESP, axis=1).mean()), 1))

def campo(V, sig=0.012, alc=0.025):                # desplazamiento suave: cada vértice se mueve como sus puntos de la cara cercanos
    d2 = ((V[:, None, :] - SRC[None]) ** 2).sum(2); dmin = d2.min(1)
    w = np.exp(-(d2 - dmin[:, None]) / (2 * sig * sig))
    return (w @ DESP) / w.sum(1)[:, None] * np.exp(-np.maximum(np.sqrt(dmin) - 0.004, 0) ** 2 / (2 * alc * alc))[:, None]
for obj in (cuerpo, ojos, cejas):
    V = np.array([tuple(v.co) for v in obj.data.vertices], np.float32)
    cerca = V[:, 2] > E[2] - 0.25
    V[cerca] += campo(V[cerca])
    obj.data.vertices.foreach_set('co', V.ravel()); obj.data.update()
referencias()

def a_foto(Pw):                                    # punto del modelo → píxel de la foto (x, y)
    q = ((Pw - t_f) @ R_f) / s_f; return q[..., 0], -q[..., 2]
def mirando(Nw):                                   # cuánto mira hacia la cámara de la foto (1 = de frente)
    return -(Nw @ R_f)[..., 1]
def muestrear(arr, x, y):
    return arr[np.clip(y, 0, TAM - 1).astype(int), np.clip(x, 0, TAM - 1).astype(int)]

# ---------- 4. el pelo: dónde hay (aunque la foto no lo vea) y su volumen ----------
vc = vertices(cuerpo)
banda = vc[(vc[:, 2] > E[2] - 0.06) & (vc[:, 2] < E[2] + 0.03)]
OREJA = banda[np.argsort(-np.abs(banda[:, 0]))[:12]].mean(0)       # lo más ancho a la altura de los ojos: las orejas
def pelo_oculto(P):                                # pelo en coronilla, lados y nuca (pelo corto); las orejas no
    dz, ax, atras = P[..., 2] - E[2], np.abs(P[..., 0] - E[0]), P[..., 1] - YC
    h = np.maximum.reduce([sm(0.03, 0.05, dz), sm(0.005, 0.025, dz) * sm(-0.05, -0.02, atras), sm(-0.01, 0.02, atras) * sm(-0.095, -0.075, dz)])
    oreja = sm(0.012, 0.004, np.abs(ax - abs(OREJA[0])) - 0.01) * sm(0.035, 0.02, np.abs(P[..., 1] - OREJA[1])) * sm(0.045, 0.03, np.abs(P[..., 2] - OREJA[2]))
    return h * (1 - oreja)

if PELO_F is not None:                             # se empuja el cuero cabelludo hacia fuera hasta donde llega el pelo en la foto
    filas = np.where((ZONAS[:, TAM // 2 - 40:TAM // 2 + 40] == 1).any(1))[0]
    if len(filas):
        tope_z = float((s_f * R_f @ np.array([LF[10, 0], LF[10, 2], -filas.min()]) + t_f)[2])
        grosor = float(np.clip(tope_z - TOPE, 0.003, 0.04))
    else: grosor = 0.003                           # gorra o casco: no se ve hasta dónde llega el pelo
    me = cuerpo.data
    V = np.array([tuple(v.co) for v in me.vertices], np.float32); Nn = np.array([tuple(v.normal) for v in me.vertices], np.float32)
    x, y = a_foto(V); vis = (mirando(Nn) > 0.35) & (x > 0) & (x < TAM) & (y > 0) & (y < TAM)
    hp = np.where(vis, (muestrear(ZONAS, x, y) == 1).astype(np.float32), pelo_oculto(V)) * (V[:, 2] > E[2] - 0.12)
    vecinos = [[] for _ in V]
    for e in me.edges: a, b = e.vertices; vecinos[a].append(b); vecinos[b].append(a)
    for _ in range(2): hp = np.array([(hp[i] + sum(hp[j] for j in vs)) / (1 + len(vs)) if vs else hp[i] for i, vs in enumerate(vecinos)])
    V += Nn * (grosor * hp * (0.45 + 0.55 * sm(-0.04, 0.05, V[:, 2] - E[2])))[:, None]
    me.vertices.foreach_set('co', V.ravel()); me.update()
    print('PELO grosor (mm)', round(grosor * 1000, 1))
referencias()

# ---------- 5. hornear posición, orientación y zonas del cuerpo en imágenes del tamaño de la textura ----------
# zonas como en js/surfista/cuerpo.js: 0 piel, 1 antebrazo, 2 brazo, 3 tronco, 4 bañador/muslos, 5 espinillas, 6 pies
def zona(n):
    n = n.replace('mixamorig:', '')
    import re
    if re.search('Hand|Thumb|Index|Middle|Ring|Pinky|Head|Neck|Eye', n): return 0
    if 'ForeArm' in n: return 1
    if 'Arm' in n: return 2
    if re.search('Hips|UpLeg', n): return 4
    if 'Leg' in n: return 5
    if re.search('Foot|Toe', n): return 6
    return 3
piel_c, traje_c = PIEL_F.astype(np.float32), srgb(F['suit'])                     # la piel, del tono de la foto
iguala = lambda h: piel_c if np.allclose(srgb(h), srgb(F['skin'])) else srgb(h)
cols = [piel_c, iguala(F['forearm']) if 'forearm' in F else (traje_c if F.get('longSuit') and not F.get('sleeveless') else piel_c),
        srgb(F['upperArm']) if 'upperArm' in F else traje_c, traje_c, srgb(F['shorts']) if 'shorts' in F else traje_c,
        (srgb(F['legs']) if 'legs' in F else traje_c) if F.get('longSuit') else piel_c, np.array([0.12, 0.16, 0.13]) if F.get('bodyboard') else piel_c]
cubre = [0 if np.allclose(col, piel_c) else 1 for col in cols]          # zonas tapadas por el neopreno
me = cuerpo.data
gzona = {g.index: zona(g.name) for g in cuerpo.vertex_groups if g.name.startswith('mixamorig')}
zc, tr = np.zeros((len(me.vertices), 4), np.float32), np.zeros((len(me.vertices), 4), np.float32)
for v in me.vertices:
    peso = np.zeros(7)                             # cada punto toma el color de su zona principal (sin mezclar colores)
    for g in v.groups:
        if g.group in gzona: peso[gzona[g.group]] += g.weight
    if peso.sum(): z = int(peso.argmax()); zc[v.index, :3] = cols[z]; tr[v.index, :3] = cubre[z]
    zc[v.index, 3] = tr[v.index, 3] = 1
for nombre, datos in (('zona', zc), ('traje', tr)):
    at = me.color_attributes.new(nombre, 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', datos.ravel())

sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
def hornear(que):                                  # que: 'pos', 'nor', 'zona', 'traje' → array (TEX, TEX, 3) en lineal
    img = bpy.data.images.new('h_' + que, TEX, TEX, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    m = bpy.data.materials.new('h_' + que); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em, out, ti = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeTexImage')
    ti.image = img; nt.nodes.active = ti; nt.links.new(em.outputs[0], out.inputs[0])
    if que in ('pos', 'nor'):
        tc, mad = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeVectorMath'); mad.operation = 'MULTIPLY_ADD'
        nt.links.new(tc.outputs['Position' if que == 'pos' else 'Normal'], mad.inputs[0])
        mad.inputs[1].default_value = (0.25, 0.25, 0.25) if que == 'pos' else (0.5, 0.5, 0.5); mad.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(mad.outputs[0], em.inputs[0])
    else:
        at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = que; nt.links.new(at.outputs[0], em.inputs[0])
    guardados = [s.material for s in cuerpo.material_slots]
    for s in cuerpo.material_slots: s.material = m
    bpy.ops.object.select_all(action='DESELECT'); cuerpo.select_set(True); bpy.context.view_layer.objects.active = cuerpo
    bpy.ops.object.bake(type='EMIT', margin=8, use_clear=True)
    for s, g in zip(cuerpo.material_slots, guardados): s.material = g
    a = pixeles(img)[:, :, :3]
    if que == 'pos': a = (a - 0.5) / 0.25
    if que == 'nor': a = (a - 0.5) / 0.5
    return a
P, N, Z, T = hornear('pos'), hornear('nor'), hornear('zona'), hornear('traje')[:, :, :1]
lineal_a_srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
Z = lineal_a_srgb(Z)

# ---------- 6. pintar la textura ----------
col = piel_img[:, :, :3].copy()                    # piel de MakeHuman teñida al tono de la foto
cara_zona = (P[:, :, 2] > E[2] - 0.2) & (np.abs(P[:, :, 0]) < 0.12)
col = np.clip(col * (piel_c / np.maximum(col[cara_zona].mean(0), 0.05)), 0, 1)
T = sm(0.3, 0.7, T)                                # borde del neopreno nítido
if cubre[3]:                                       # cuello del neopreno a una altura fija, en todo el cuello
    alto = P[:, :, 2] - E[2]; radio = np.hypot(P[:, :, 0] - E[0], P[:, :, 1] - YC)
    cuello = (alto > -0.32) & (alto < -0.1) & (radio < 0.1)
    T[:, :, 0] = np.where(cuello, sm(-0.15, -0.17, alto) * sm(0.1, 0.08, radio) + T[:, :, 0] * sm(0.08, 0.1, radio), T[:, :, 0])
    es_piel = np.abs(Z - piel_c).sum(2) < 0.05                       # el cuello es «piel» en las zonas: ahí va el color del traje
    Z = np.where((cuello & es_piel)[:, :, None], traje_c, Z)
col = col * (1 - T) + Z * T                        # neopreno por zonas
ruido = np.random.default_rng(1).random(col.shape[:2]).astype(np.float32)
dz, ax = P[:, :, 2] - E[2], np.abs(P[:, :, 0] - E[0])
cabeza = sm(-0.2, -0.17, dz) * sm(0.16, 0.13, ax)
relleno = col.copy()                               # lo que la foto no ve: pelo y barba de sus colores
if PELO_F is not None:
    H = (pelo_oculto(P) * cabeza)[:, :, None]
    mechones = np.real(np.fft.ifft2(np.fft.fft2(ruido - 0.5) * np.exp(-((np.fft.fftfreq(TEX)[:, None] * 300) ** 2 + (np.fft.fftfreq(TEX)[None] * 60) ** 2))))
    mechones /= np.abs(mechones).max() + 1e-6
    relleno = relleno * (1 - H) + np.clip(PELO_F * (0.9 + 0.35 * mechones[:, :, None] + 0.25 * (ruido[:, :, None] - 0.5)), 0, 1) * H
MENTON = s_f * R_f @ Q3[152] + t_f                 # la barbilla de la foto, sobre el modelo
if CON_BARBA:                                      # barba bajo la mandíbula hasta el cuello; acaba en una línea de la barbilla a la oreja
    u = np.clip((P[:, :, 1] - MENTON[1]) / (OREJA[1] - MENTON[1]), 0, 1)
    linea = (MENTON[2] - 0.035) * (1 - u) + (OREJA[2] - 0.05) * u
    B = sm(linea - 0.018, linea + 0.01, P[:, :, 2]) * sm(OREJA[1] + 0.012, OREJA[1] - 0.004, P[:, :, 1]) \
        * sm(-0.02, -0.04, dz) * sm(0.095, 0.08, ax) * cabeza
    B = B * np.where(B < 0.95, 0.75 + 0.25 * ruido, 1)               # borde ralo, como una barba de verdad
    relleno = relleno * (1 - B[:, :, None]) + np.clip(BARBA_F * (0.85 + 0.3 * ruido[:, :, None]), 0, 1) * B[:, :, None]
fx, fy = a_foto(P)                                 # la foto, donde la ve de frente: pelo, cara y gafas (la ropa y el fondo no)
dentro = (fx > 1) & (fx < TAM - 2) & (fy > 1) & (fy < TAM - 2)
vale = np.isin(muestrear(ZONAS, fx, fy), [1, 3, 5]) * sm(MENTON[2] - E[2] + 0.002, MENTON[2] - E[2] + 0.014, dz)   # bajo la barbilla, la sombra de la foto no
wv = (sm(0.12, 0.45, mirando(N)) * dentro * vale * cabeza)[:, :, None]
col = relleno * (1 - wv) + muestrear(FOTO, fx, fy) * wv
tex_cuerpo = nueva_imagen(PID + '_cuerpo', np.concatenate([col, np.ones(col.shape[:2] + (1,), np.float32)], 2))

# ---------- 7. materiales sencillos (los que entiende el .glb) ----------
def material(nombre, img, rugosidad=0.55):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']; ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img
    nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = rugosidad
    return m
def color_mat(nombre, rgb, rugosidad=0.15):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[float(c) ** 2.2 for c in rgb], 1); b.inputs['Roughness'].default_value = rugosidad
    return m
def poner(obj, m):
    obj.data.materials.clear(); obj.data.materials.append(m)
poner(cuerpo, material(PID + '_cuerpo', tex_cuerpo, rugosidad=0.6))
if GAFAS is not None:                              # las gafas ya están en la foto; los ojos 3D, que asoman, del color de los cristales
    poner(ojos, color_mat(PID + '_cristal', np.median(GAFAS, 0)))
else:
    poner(ojos, material(PID + '_ojos', nueva_imagen(PID + '_ojos', pixeles(imagen_de(ojos), 128, 128)), rugosidad=0.2))

# ---------- 8. exportar: esqueleto, cuerpo y ojos (las cejas, el pelo y la barba van en la textura) ----------
exportar = [rig, cuerpo, ojos]
bpy.ops.object.select_all(action='DESELECT')
for o in exportar: o.select_set(True)
glb = os.path.join(SALIDA, PID + '.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_apply=True, export_animations=False,
                          export_morph=False, export_image_format='AUTO', export_jpeg_quality=85)
print('GLB', glb, os.path.getsize(glb), 'triangulos', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in exportar if o.type == 'MESH'))

# ---------- 9. fotos para revisarlo ----------
if FOTOS:
    for o in bpy.data.objects:
        if o.type == 'MESH' and o not in exportar: o.hide_render = True
    sc.render.engine = 'BLENDER_EEVEE'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.7, 1); sc.world = w
    sol = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN')); sol.data.energy = 3.5; sol.rotation_euler = (math.radians(55), 0, math.radians(25)); sc.collection.objects.link(sol)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cerca = lambda ang: (ang, E[2], 0.75, E[2] - 0.02, 500, 500)
    vistas = {'cuerpo': (25, 0.95, 4.0, 0.92, 400, 560), 'cara': cerca(0), 'tres-cuartos': cerca(35), 'lado': cerca(80), 'atras': cerca(160),
              'barbilla': (40, E[2] - 0.3, 0.6, E[2] - 0.1, 500, 500)}
    for nombre, (ang, alto, dist, mira, rx, ry) in vistas.items():
        sc.render.resolution_x, sc.render.resolution_y = rx, ry
        a = math.radians(ang); cam.location = (dist * math.sin(a), -dist * math.cos(a), alto)
        d = Vector((0, 0, mira)) - cam.location
        cam.rotation_euler = (math.atan2(math.hypot(d.x, d.y), -d.z), 0, math.atan2(d.y, d.x) - math.pi / 2)
        sc.render.filepath = os.path.join(SALIDA, f'{PID}-{nombre}.png'); bpy.ops.render.render(write_still=True)
