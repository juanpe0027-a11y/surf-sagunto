# Construye un personaje realista en Blender con MPFB y lo exporta a .glb (cuerpo con esqueleto «mixamo», como espera
# js/surfista/cuerpo.js), con fotos para revisarlo. Lo lanza herramientas/blender/hacer-personajes.mjs; a mano:
#   blender -b --python herramientas/blender/personaje.py -- <id> <fichas.json> <carpeta-salida> [--fotos]
# Necesita el complemento MPFB y el paquete «makehuman_system_assets» (ver herramientas/blender/LEEME.md).
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disenos import DISENOS
from bl_ext.blender_org.mpfb.services.humanservice import HumanService

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
args = sys.argv[sys.argv.index('--') + 1:]
PID, FICHAS, SALIDA, FOTOS = args[0], args[1], args[2], '--fotos' in args
F = json.load(open(FICHAS, encoding='utf-8'))[PID]
D = DISENOS[PID]
TEX = 1024                                         # textura del cuerpo (1024×1024)

def srgb(h):                                       # color de la ficha (0xRRGGBB) → [r, g, b] de 0 a 1 (sRGB)
    return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], dtype=np.float32) / 255
def sm(a, b, x):                                   # paso suave de 0 a 1 entre a y b
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------- 1. el humano de MPFB ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
info = HumanService._create_default_human_info_dict()
c = D['cuerpo']
info['phenotype'].update(gender=c['sexo'], age=c['edad'], muscle=c['musculo'], weight=c['peso'], height=c['altura'], proportions=0.6)
info['phenotype']['race'] = {'african': 0.9, 'caucasian': 0.08, 'asian': 0.02} if 'african' in D['piel'] else {'caucasian': 0.85, 'african': 0.1, 'asian': 0.05}
proxy_n = 'male1591' if c['sexo'] >= 0.5 else 'female1605'
info.update(rig='mixamo', proxy=f'{proxy_n}/{proxy_n}.proxy', eyes='low-poly/low-poly.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
            hair=f"{D['pelo']}/{D['pelo']}.mhclo" if D['pelo'] else '', skin_mhmat=D['piel'], skin_material_type='MAKESKIN')
st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 0; st['detailed_helpers'] = False
base = HumanService.deserialize_from_dict(info, st)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
por_fin = lambda s: next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(s)), None)
cuerpo, ojos, cejas = por_fin(proxy_n), por_fin('low-poly'), por_fin('eyebrow001')
pelo = por_fin(D['pelo']) if D['pelo'] else None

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
dg = bpy.context.evaluated_depsgraph_get()
def vertices(obj):
    me = obj.evaluated_get(dg).to_mesh(); M = obj.matrix_world
    return np.array([tuple(M @ v.co) for v in me.vertices], dtype=np.float32)
vo = vertices(ojos)
OJO_D, OJO_I = vo[vo[:, 0] < 0].mean(0), vo[vo[:, 0] > 0].mean(0)   # derecho (sale a la izquierda en una foto de frente) e izquierdo
E = (OJO_D + OJO_I) / 2; DE = float(np.linalg.norm(OJO_I - OJO_D))
vc = vertices(cuerpo)
cabeza = vc[(vc[:, 2] > E[2] - 0.25) & (np.abs(vc[:, 0]) < 0.12)]
TOPE, YC = float(cabeza[:, 2].max()), float(np.median(cabeza[:, 1]))   # lo más alto de la cabeza y su centro (fondo)
print('REF ojos', E, 'distancia', DE, 'tope', TOPE)

# ---------- 3. hornear posición, orientación y zonas del cuerpo en imágenes del tamaño de la textura ----------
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
piel_c, traje_c = srgb(F['skin']), srgb(F['suit'])
cols = [piel_c, srgb(F['forearm']) if 'forearm' in F else (traje_c if F.get('longSuit') and not F.get('sleeveless') else piel_c),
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

sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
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

# ---------- 4. pintar la textura: piel a su tono, neopreno, barba y la cara de la foto ----------
col = piel_img[:, :, :3].copy()
cara_zona = (P[:, :, 2] > E[2] - 0.2) & (np.abs(P[:, :, 0]) < 0.12)
media = col[cara_zona].mean(0)                                          # tono medio de la piel de la textura (en la cabeza)
col = np.clip(col * (piel_c / np.maximum(media, 0.05)), 0, 1)
T = sm(0.3, 0.7, T)                                                     # borde del neopreno nítido
if cubre[3]:                                                            # cuello del neopreno a una altura fija (el cuerpo ligero tiene pocos polígonos ahí)
    alto = P[:, :, 2] - E[2]; pecho = (alto > -0.45) & (alto < -0.1) & (np.abs(P[:, :, 0]) < 0.12)
    T[:, :, 0] = np.where(pecho, sm(-0.15, -0.17, alto), T[:, :, 0])
col = col * (1 - T) + Z * T                                             # neopreno por zonas
dx, dy, dz = P[:, :, 0] - E[0], P[:, :, 1] - E[1], P[:, :, 2] - E[2]
delante = P[:, :, 1] < YC                                               # mitad de delante de la cabeza
ruido = np.random.default_rng(1).random(col.shape[:2]).astype(np.float32)
if D['barba']:
    bc = srgb(F.get('beardColor', F['hair']))
    if D['barba'] == 'perilla':
        m = sm(0.034, 0.024, np.abs(dx)) * sm(-0.16, -0.14, dz) * sm(-0.045, -0.06, dz)
    else:
        m = sm(-0.15, -0.125, dz) * sm(-0.03, -0.065, dz) * sm(0.10, 0.08, np.abs(dx))
        m = np.maximum(m, sm(0.045, 0.065, np.abs(dx)) * sm(0.01, -0.015, dz) * sm(-0.15, -0.125, dz))   # patillas
        m *= 1 - 0.85 * sm(0.03, 0.018, np.abs(dx)) * sm(-0.094, -0.088, dz) * sm(-0.066, -0.072, dz)  # labios a la vista
    m *= delante * cara_zona
    fuerza = {'sombra': 0.45, 'perilla': 0.85, 'poblada': 0.9}[D['barba']]
    m = (m * fuerza * (0.75 + 0.25 * ruido))[:, :, None]
    col = col * (1 - m) + bc * m
if D['ojos_foto']:
    foto = np.asarray(bpy.data.images.load(os.path.join(RAIZ, 'img/personajes', PID, 'cara.jpg')).pixels[:], np.float32)
    foto = foto.reshape(320, 256, 4)[::-1, :, :3]                       # fila 0 = arriba de la foto
    (x1, y1), (x2, y2) = D['ojos_foto']
    k = math.hypot(x2 - x1, y2 - y1) / DE                               # píxeles de la foto por metro
    fx, fy = (x1 + x2) / 2 + dx * k, (y1 + y2) / 2 - dz * k
    dentro = (fx > 2) & (fx < 253) & (fy > 2) & (fy < 317)
    xi, yi = np.clip(fx, 0, 255).astype(int), np.clip(fy, 0, 319).astype(int)
    muestra = foto[yi, xi]
    # solo la cara de frente: de las cejas a la barbilla, y cuanto más de cara a la cámara, más foto
    mf = dentro * delante * sm(-0.2, -0.6, N[:, :, 1]) * sm(0.075, 0.045, np.abs(dx)) * sm(-0.16, -0.115, dz) * sm(0.06, 0.025, dz)
    centro = mf > 0.9
    if centro.any():                                                    # la piel de alrededor, al tono de la piel de la foto
        r = np.clip(muestra[centro].mean(0) / np.maximum(col[centro].mean(0), 0.05), 0.6, 1.6)
        col = col * (1 - T) * (0.3 + 0.7 * r) + col * T
    col = col * (1 - mf[:, :, None]) + muestra * mf[:, :, None]
tex = np.concatenate([col, np.ones(col.shape[:2] + (1,), np.float32)], 2)
tex_cuerpo = nueva_imagen(PID + '_cuerpo', tex)

# ---------- 5. materiales sencillos (los que entiende el .glb) ----------
def material(nombre, img, alfa=False, rugosidad=0.55):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']; ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img
    nt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = rugosidad
    if alfa:
        mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'GREATER_THAN'; mt.inputs[1].default_value = 0.5
        nt.links.new(ti.outputs['Alpha'], mt.inputs[0]); nt.links.new(mt.outputs[0], bsdf.inputs['Alpha'])
    return m
def poner(obj, m):
    obj.data.materials.clear(); obj.data.materials.append(m)
def tenir(arr, color):                             # tiñe una textura de pelo conservando sus luces y sombras
    lum = arr[:, :, :3].mean(2, keepdims=True); ref = max(float(lum[arr[:, :, 3] > 0.5].mean()), 0.05)
    out = arr.copy(); out[:, :, :3] = np.clip(color * (0.35 + 0.65 * lum / ref), 0, 1); return out
poner(cuerpo, material(PID + '_cuerpo', tex_cuerpo, rugosidad=0.5))
poner(ojos, material(PID + '_ojos', nueva_imagen(PID + '_ojos', pixeles(imagen_de(ojos), 128, 128)), rugosidad=0.2))
pelo_c = srgb(F['hair'])
poner(cejas, material(PID + '_cejas', nueva_imagen(PID + '_cejas', tenir(pixeles(imagen_de(cejas), 256, 256), pelo_c * 0.8), jpg=False), alfa=True))
if pelo: poner(pelo, material(PID + '_pelo', nueva_imagen(PID + '_pelo', tenir(pixeles(imagen_de(pelo), 512, 512), pelo_c), jpg=False), alfa=True, rugosidad=0.6))

# ---------- 6. accesorios: gafas, gorra y casco, enganchados al hueso de la cabeza ----------
def color_mat(nombre, rgb, rug=0.4, metal=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    return m
def a_la_cabeza(obj):
    w = obj.matrix_world.copy(); obj.parent = rig; obj.parent_type = 'BONE'; obj.parent_bone = 'mixamorig:Head'; obj.matrix_world = w
piezas = []
if F.get('glasses') or PID in ('bruno', 'jowi', 'krre', 'xitano', 'juanp'):     # los que llevan gafas de sol en sus fotos
    gm = color_mat('gafas', (0.05, 0.05, 0.06), 0.1, 0.3)
    for ojo in (OJO_D, OJO_I):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(ojo[0], ojo[1] - 0.012, ojo[2]))
        l = bpy.context.object; l.scale = (DE * 0.42, 0.006, DE * 0.27); l.data.materials.append(gm); piezas.append(l)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0025, depth=DE * 0.45, location=(E[0], E[1] - 0.013, E[2] + 0.004), rotation=(0, math.pi / 2, 0))
    piezas[-1:] += [bpy.context.object]; bpy.context.object.data.materials.append(gm)
if F.get('cap') or F.get('helmet'):
    casco = bool(F.get('helmet'))
    r = (TOPE - E[2]) * (1.25 if casco else 1.12)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(0, YC + 0.005, E[2] + 0.005))
    g = bpy.context.object; g.scale = (r * 0.92, r * 1.05, r)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(g.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < (-0.05 if casco else 0.02)], context='VERTS'); bm.to_mesh(g.data); bm.free()
    rgb = srgb(F.get('helmetColor', 0xf1f1ef)) if casco else np.array([0.08, 0.13, 0.24])
    g.data.materials.append(color_mat('gorro', rgb, 0.35 if casco else 0.8)); piezas.append(g)
    if not casco:                                  # visera
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r * 0.75, depth=0.006, location=(0, YC - r * 0.95, E[2] + 0.03))
        v = bpy.context.object; v.scale = (1, 0.7, 1); v.rotation_euler = (math.radians(-8), 0, 0)
        v.data.materials.append(g.data.materials[0]); piezas.append(v)
for p in piezas:
    bpy.ops.object.select_all(action='DESELECT'); p.select_set(True); bpy.context.view_layer.objects.active = p
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); a_la_cabeza(p)

# ---------- 7. exportar: esqueleto, cuerpo, ojos, cejas, pelo y accesorios (el cuerpo base de MPFB no) ----------
exportar = [rig, cuerpo, ojos, cejas] + ([pelo] if pelo else []) + piezas
bpy.ops.object.select_all(action='DESELECT')
for o in exportar: o.select_set(True)
glb = os.path.join(SALIDA, PID + '.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_apply=True, export_animations=False,
                          export_morph=False, export_image_format='AUTO', export_jpeg_quality=85)
print('GLB', glb, os.path.getsize(glb), 'triangulos', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in exportar if o.type == 'MESH'))

# ---------- 8. fotos para revisarlo ----------
if FOTOS:
    base.hide_render = True
    for o in bpy.data.objects:
        if o.type == 'MESH' and o not in exportar: o.hide_render = True
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 400, 560
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.7, 1); sc.world = w
    sol = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN')); sol.data.energy = 3.5; sol.rotation_euler = (math.radians(50), 0, math.radians(25)); sc.collection.objects.link(sol)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    for nombre, (ang, alto, dist, mira) in {'cuerpo': (25, 0.95, 4.0, 0.92), 'cara': (15, E[2], 0.75, E[2] - 0.03)}.items():
        a = math.radians(ang); cam.location = (dist * math.sin(a), -dist * math.cos(a), alto)
        d = Vector((0, 0, mira)) - cam.location
        cam.rotation_euler = (math.atan2(math.hypot(d.x, d.y), -d.z), 0, math.atan2(d.y, d.x) - math.pi / 2)
        sc.render.filepath = os.path.join(SALIDA, f'{PID}-{nombre}.png'); bpy.ops.render.render(write_still=True)
