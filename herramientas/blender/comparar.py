# Hoja para revisar un personaje: su foto de la ficha, el modelo de cuerpo entero, el modelo de cerca y su foto de la cara.
#   python herramientas/blender/comparar.py <carpeta-con-las-fotos-de-blender> <id>   → <carpeta>/<id>-comparar.png
import sys, os
from PIL import Image
D, pid = sys.argv[1], sys.argv[2]
W = Image.new('RGB', (400 * 3 + 256, 560), 'white')
W.paste(Image.open(f'img/personajes/{pid}/foto.jpg').convert('RGB').resize((400, 500)), (0, 30))
W.paste(Image.open(os.path.join(D, pid + '-cuerpo.png')).convert('RGB'), (400, 0))
W.paste(Image.open(os.path.join(D, pid + '-cara.png')).convert('RGB'), (800, 0))
if os.path.exists(f'img/personajes/{pid}/cara.jpg'): W.paste(Image.open(f'img/personajes/{pid}/cara.jpg').convert('RGB'), (1200, 120))
W.save(os.path.join(D, pid + '-comparar.png'))
