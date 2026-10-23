# Prepara (una vez) lo que necesita hacer_personaje.py: un Python aparte con MediaPipe y onnxruntime, y los modelos de IA,
# todo en herramientas/blender/.ia/ (no se sube a git: pesa ~1 GB). Comprueba también Blender y MPFB.
#   python herramientas/blender/preparar.py
# Todo es gratis y de licencia libre: MediaPipe (Google, Apache 2.0) y GFPGAN (Tencent ARC, Apache 2.0, en la copia ONNX de FaceFusion).
import sys, os, subprocess, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
IA = os.path.join(AQUI, '.ia'); MODELOS = os.path.join(IA, 'modelos'); VENV = os.path.join(IA, 'venv')
PY = os.path.join(VENV, 'Scripts', 'python.exe')
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
MPFB = os.path.join(os.environ.get('APPDATA', ''), 'Blender Foundation', 'Blender', '5.2', 'extensions', '.user', 'blender_org', 'mpfb')
PAQUETES = ['mediapipe==1.1.1', 'onnxruntime==1.31.0', 'numpy==2.5.4', 'pillow==13.0.0']   # las versiones con las que se probó (Python 3.13)
DESCARGAS = {
    'face_landmarker.task': 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task',
    'selfie_multiclass.tflite': 'https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite',
    'gfpgan_1.4.onnx': 'https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/gfpgan_1.4.onnx',
}

if not os.path.exists(PY):
    print('Creando el Python de .ia/venv...', flush=True)
    subprocess.run([sys.executable, '-m', 'venv', VENV], check=True)
print('Instalando MediaPipe y onnxruntime...', flush=True)
subprocess.run([PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check'] + PAQUETES, check=True)
os.makedirs(MODELOS, exist_ok=True)
for nombre, url in DESCARGAS.items():
    destino = os.path.join(MODELOS, nombre)
    if not os.path.exists(destino):
        print('Descargando', nombre, '...', flush=True)
        urllib.request.urlretrieve(url, destino + '.parte'); os.replace(destino + '.parte', destino)

avisos = []
if not os.path.exists(BLENDER): avisos.append(f'No está Blender en {BLENDER} (instala Blender 5.2 LTS o pon su ruta en la variable BLENDER)')
if not os.path.isdir(MPFB): avisos.append('Falta MPFB en Blender: blender -b --online-mode -c extension sync  y  blender -b --online-mode -c extension install mpfb --enable')
elif not os.path.isdir(os.path.join(MPFB, 'data', 'skins')): avisos.append('Falta el paquete makehuman_system_assets dentro de MPFB (ver LEEME.md)')
print('\n'.join(['Atención:'] + avisos) if avisos else 'Todo listo: python herramientas/blender/hacer_personaje.py bruno')
