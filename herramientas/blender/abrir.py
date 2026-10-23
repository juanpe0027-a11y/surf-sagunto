# Abre un .glb en Blender listo para mirarlo: escena vacía, vista con texturas, de frente y centrado.
#   blender --python herramientas/blender/abrir.py -- <archivo.glb>
import bpy, sys
ruta = sys.argv[sys.argv.index('--') + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=ruta)
def ajustar():                                     # cuando ya está la ventana: vista con materiales, sin huesos, encuadrado
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces[0]; sp.shading.type = 'MATERIAL'; sp.overlay.show_bones = False
                region = next(r for r in area.regions if r.type == 'WINDOW')
                with bpy.context.temp_override(window=win, area=area, region=region):
                    bpy.ops.view3d.view_axis(type='FRONT'); bpy.ops.view3d.view_all()
bpy.app.timers.register(ajustar, first_interval=1.0)
