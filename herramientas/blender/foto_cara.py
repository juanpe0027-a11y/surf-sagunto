# Analiza la foto de un personaje para su cabeza 3D. Corre con el Python de .ia/venv (MediaPipe y onnxruntime), no con el de Blender.
#   foto_cara.py foto <foto.jpg> <carpeta>     → cara.png (1024, la cara restaurada con GFPGAN y pegada en su sitio), zonas.png
#                                                (0 fondo, 1 pelo, 2 piel del cuerpo, 3 piel de la cara, 4 ropa, 5 otros: gafas…)
#                                                y puntos.json (los 478 puntos de la cara de MediaPipe: x, y, profundidad)
#   foto_cara.py puntos <imagen.png>           → imprime los 478 puntos de la cara en JSON (null si no ve una cara)
#   foto_cara.py comparar <id> <foto> <carpeta> → <carpeta>/comparar.png: la foto al lado del modelo desde varios ángulos
import sys, os, json, numpy as np, cv2

IA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.ia', 'modelos')

def detector():
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(IA, 'face_landmarker.task')), num_faces=1))
    def puntos(rgb):
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
        if not r.face_landmarks: return None
        h, w = rgb.shape[:2]
        return np.array([(l.x * w, l.y * h, l.z * w) for l in r.face_landmarks[0]])
    return puntos

def cinco(L):                                      # ojos, nariz y comisuras: los 5 puntos con los que GFPGAN espera la cara alineada
    return np.array([L[[33, 133]].mean(0)[:2], L[[362, 263]].mean(0)[:2], L[1][:2], L[61][:2], L[291][:2]])
FFHQ = np.array([[192.98, 239.95], [318.90, 240.19], [256.63, 314.02], [201.26, 371.41], [313.09, 371.15]])

def buscar(puntos, img):                           # MediaPipe busca caras grandes (de selfi): si no la ve, prueba por trozos ampliados
    L = puntos(img)
    if L is not None: return L
    H, W = img.shape[:2]
    for f in (0.6, 0.45, 0.33, 0.25):
        h, w = int(H * f), int(W * f)
        for y0 in range(0, H - h + 1, max(1, h // 3)):
            for x0 in range(0, W - w + 1, max(1, w // 3)):
                L = puntos(cv2.resize(img[y0:y0 + h, x0:x0 + w], (int(w / f), int(h / f)), interpolation=cv2.INTER_CUBIC))
                if L is not None:
                    L[:, :2] = L[:, :2] * f + [x0, y0]; L[:, 2] *= f
                    return L

def foto(ruta, sal):
    import mediapipe as mp, onnxruntime as ort
    from mediapipe.tasks.python import vision, BaseOptions
    puntos = detector()
    os.makedirs(sal, exist_ok=True)
    img = cv2.cvtColor(cv2.imread(ruta), cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, None, fx=1024 / max(img.shape[:2]) * 2, fy=1024 / max(img.shape[:2]) * 2, interpolation=cv2.INTER_CUBIC)
    L = buscar(puntos, img)
    if L is None: sys.exit(f'MediaPipe no encuentra una cara en {ruta}: hace falta una foto con la cara de frente')
    # La cara a 512 como la espera GFPGAN (con algo más de margen que FFHQ para que entren frente y orejas)...
    A, _ = cv2.estimateAffinePartial2D(cinco(L), (FFHQ - 256) * 0.8 + 256)
    cara = cv2.warpAffine(img, A, (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    s = ort.InferenceSession(os.path.join(IA, 'gfpgan_1.4.onnx'), providers=['CPUExecutionProvider'])
    y = s.run(None, {'input': ((cara.astype(np.float32) / 255 - 0.5) / 0.5).transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)
    rest = ((np.clip(y, -1, 1) + 1) / 2 * 255).astype(np.uint8)
    # ...y pegada en el centro de un recorte de 1024 que deja ver el pelo y los hombros (lo de fuera, sin restaurar).
    A2 = A.copy(); A2[:, 2] += 256
    ancho = cv2.warpAffine(img, A2, (1024, 1024), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros((512, 512), np.float32); m[24:-24, 24:-24] = 1; m = cv2.GaussianBlur(m, (0, 0), 12)[:, :, None]
    ancho[256:768, 256:768] = (rest * m + ancho[256:768, 256:768] * (1 - m)).astype(np.uint8)
    cv2.imwrite(os.path.join(sal, 'cara.png'), cv2.cvtColor(ancho, cv2.COLOR_RGB2BGR))
    # Qué es pelo, piel, ropa, fondo u otra cosa (gafas) en cada píxel.
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(IA, 'selfie_multiclass.tflite')), output_category_mask=True))
    z = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(ancho))).category_mask.numpy_view()
    cv2.imwrite(os.path.join(sal, 'zonas.png'), cv2.resize(z.astype(np.uint8), (1024, 1024), interpolation=cv2.INTER_NEAREST))
    P = puntos(ancho)
    if P is None: sys.exit('MediaPipe no encuentra la cara después de restaurarla')
    json.dump(P.round(2).tolist(), open(os.path.join(sal, 'puntos.json'), 'w'))
    print('pelo', int((z == 1).sum()), 'cara', int((z == 3).sum()), 'otros (gafas…)', int((z == 5).sum()))

def comparar(pid, ruta_foto, d):
    from PIL import Image, ImageDraw
    ims = [('Foto', Image.open(ruta_foto).convert('RGB').resize((400, 500)))]
    for t, n in [('Frente', 'cara'), ('Tres cuartos', 'tres-cuartos'), ('Lado', 'lado'), ('Desde abajo', 'barbilla'), ('Nuca', 'atras'), ('Cuerpo', 'cuerpo')]:
        f = os.path.join(d, f'{pid}-{n}.png')
        if os.path.exists(f): im = Image.open(f).convert('RGB'); ims.append((t, im.resize((int(im.width * 500 / im.height), 500))))
    c = Image.new('RGB', (sum(im.width for _, im in ims), 540), 'white'); dib = ImageDraw.Draw(c); x = 0
    for t, im in ims: c.paste(im, (x, 40)); dib.text((x + 10, 8), t, fill='black', font_size=26); x += im.width
    c.save(os.path.join(d, 'comparar.png'))

if __name__ == '__main__':
    if sys.argv[1] == 'puntos':
        L = detector()(cv2.cvtColor(cv2.imread(sys.argv[2]), cv2.COLOR_BGR2RGB))
        print(json.dumps(None if L is None else L.round(2).tolist()))
    elif sys.argv[1] == 'foto': foto(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'comparar': comparar(*sys.argv[2:5])
