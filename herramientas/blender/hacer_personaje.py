# Hace el personaje 3D de uno o varios surfistas a partir de su foto, de principio a fin (unos 2 minutos cada uno):
#   python herramientas/blender/hacer_personaje.py bruno [gallu …|todos] [--salida=<carpeta>] [--abrir]
# Por cada uno deja en <salida>/<id>/: <id>.glb, fotos del modelo desde varios ángulos y comparar.png (la foto al lado
# del modelo). --abrir lo abre después en Blender. Antes, una vez: python herramientas/blender/preparar.py
# Solo usa la biblioteca estándar de Python: lanza node (fichas), el Python de .ia (foto_cara.py) y Blender (personaje.py).
import sys, os, json, subprocess, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, '..', '..'))
PY = os.path.join(AQUI, '.ia', 'venv', 'Scripts', 'python.exe')
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
sys.path.insert(0, AQUI)
from disenos import DISENOS

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict((a[2:] + '=').split('=')[:2] for a in sys.argv[1:] if a.startswith('--'))
SALIDA = opt.get('salida') or os.path.join(os.path.expanduser('~'), 'Documents', 'SurfSagunto-personajes')
ids = list(DISENOS) if args == ['todos'] else args
if not ids or any(i not in DISENOS for i in ids):
    sys.exit(f'Uso: hacer_personaje.py <id> [<id> …] | todos   (ids: {", ".join(DISENOS)})')
if not os.path.exists(PY): sys.exit('Falta preparar las herramientas: python herramientas/blender/preparar.py')

os.makedirs(SALIDA, exist_ok=True)
fichas = os.path.join(SALIDA, 'fichas.json')
with open(fichas, 'w', encoding='utf-8') as f:
    f.write(subprocess.run(['node', os.path.join(AQUI, 'fichas.mjs')], capture_output=True, text=True, encoding='utf-8', check=True, cwd=RAIZ).stdout)

fallos = []
for pid in ids:
    d = os.path.join(SALIDA, pid); dfoto = os.path.join(d, 'foto')
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(dfoto)
    ruta_foto = os.path.join(RAIZ, 'img', 'personajes', pid, DISENOS[pid].get('foto', 'foto.jpg'))
    print(f'== {pid}: analizando {os.path.relpath(ruta_foto, RAIZ)}', flush=True)
    r = subprocess.run([PY, '-I', os.path.join(AQUI, 'foto_cara.py'), 'foto', ruta_foto, dfoto], capture_output=True, text=True)
    if r.returncode: fallos.append((pid, (r.stderr.strip().splitlines() or ['?'])[-1])); print('   FALLO:', fallos[-1][1]); continue
    print(f'== {pid}: montando el modelo en Blender', flush=True)
    r = subprocess.run([BLENDER, '-b', '--python', os.path.join(AQUI, 'personaje.py'), '--', pid, fichas, d, '--cara=' + dfoto, '--fotos'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    resumen = [l for l in r.stdout.splitlines() if l.startswith(('FOTO', 'CARA', 'PELO', 'GLB'))]
    print('   ' + '\n   '.join(resumen))
    glb = os.path.join(d, pid + '.glb')
    if r.returncode or not os.path.exists(glb):
        fallos.append((pid, ([l for l in (r.stdout + r.stderr).splitlines() if 'Error' in l or 'MediaPipe' in l] or ['Blender falló'])[-1]))
        print('   FALLO:', fallos[-1][1]); continue
    subprocess.run([PY, '-I', os.path.join(AQUI, 'foto_cara.py'), 'comparar', pid, ruta_foto, d], check=True)
    print(f'   listo: {os.path.join(d, "comparar.png")}')
    if '--abrir' in sys.argv:
        subprocess.Popen([BLENDER, '--python', os.path.join(AQUI, 'abrir.py'), '--', glb])

if fallos:
    print('\nNo han salido:'); [print(f'  {p}: {m}') for p, m in fallos]; sys.exit(1)
