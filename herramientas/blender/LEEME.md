# Personajes realistas en Blender (fase 7 del plan): cómo se hacen

**Para la próxima sesión, que empieza sin contexto: lee esto entero antes de tocar nada.** Para hacer o rehacer un personaje
hay una skill con los pasos: `.claude/skills/personaje-3d/SKILL.md`.

## Qué pidió el usuario

- (22-10-2026) Los personajes del juego parecen hechos de bolas. Hay que hacerlos realistas **y que cada uno se reconozca al
  compararlo con sus fotos** (`img/personajes/<id>/foto.jpg`), en **Blender**, y que el juego siga yendo bien **en el móvil**.
- **No aplicarlos al juego todavía.** Primero los validan él y Juanpe.
- La rama `personajes-realistas` está **solo en local**: no la subas ni la unas a `main` sin que el usuario lo pida.
- (23-10-2026) **Descartó la primera versión**: la foto pegada de frente en una cabeza genérica salía oscura, borrosa e
  irreconocible. Lo más importante para reconocer a alguien es **la cara y el pelo**. El proceso de abajo (la «v2») sí
  le gustó, probado con Bruno: «ahora sí, perfecto».

## Uso

```
python herramientas/blender/preparar.py                 # una vez: Python con MediaPipe + modelos de IA en .ia/ (~1 GB, no va a git)
python herramientas/blender/hacer_personaje.py bruno    # o varios ids, o «todos»; --abrir lo abre en Blender al acabar
```

Cada personaje tarda ~25 s y queda en `C:\Users\leodi\Documents\SurfSagunto-personajes\<id>\` (otra carpeta con `--salida=`):
`<id>.glb` (~2,5 MB, ~6.300 triángulos), `comparar.png` (la foto al lado del modelo desde varios ángulos), una foto por ángulo
y `foto/` con el análisis de la foto. Para mirarlo en Blender: `blender --python herramientas/blender/abrir.py -- <archivo.glb>`.

## Qué hay instalado en este ordenador

- **Blender 5.2.3 LTS**: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` (otra ruta: variable `BLENDER`).
- **MPFB** (MakeHuman para Blender, licencia libre) como extensión de Blender 5.2. Si faltara:
  `blender -b --online-mode -c extension sync` y `blender -b --online-mode -c extension install mpfb --enable`.
- **Paquete de MakeHuman `makehuman_system_assets`** (CC0: pieles, ojos, cuerpos ligeros) descomprimido en
  `C:\Users\leodi\AppData\Roaming\Blender Foundation\Blender\5.2\extensions\.user\blender_org\mpfb\data\`. Si faltara:
  `curl -L -o makehuman_system_assets_cc0.zip https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip`
  y descomprimirlo en esa carpeta.
- **`herramientas/blender/.ia/`** (lo crea `preparar.py`): un Python aparte con MediaPipe y onnxruntime, y los modelos
  `face_landmarker.task` y `selfie_multiclass.tflite` (MediaPipe, Google, Apache 2.0) y `gfpgan_1.4.onnx` (GFPGAN, Apache 2.0).
  Todo gratis y en local: no se usa ningún servicio en línea.

## Archivos (en esta carpeta)

| Archivo | Qué hace |
|---|---|
| `hacer_personaje.py` | El lanzador: fichas → analizar la foto → Blender → hoja para comparar |
| `fichas.mjs` | Saca las fichas de `js/datos/personajes.js` (colores del neopreno…) como JSON |
| `disenos.py` | Lo que no está en la ficha ni sale de la foto: complexión, piel base de MakeHuman y, si hace falta, qué foto usar |
| `foto_cara.py` | Analiza la foto (con el Python de `.ia`): restaura la cara, saca sus 478 puntos y separa pelo/piel/ropa/gafas |
| `personaje.py` | Monta el personaje en Blender y lo exporta a `.glb` (y hace fotos con `--fotos`) |
| `abrir.py` | Abre un `.glb` en Blender listo para mirarlo |
| `preparar.py` | Prepara `.ia/` y comprueba Blender y MPFB |

## Cómo funciona

1. **`foto_cara.py foto`**:
   - Amplía la foto y busca la cara con **MediaPipe** (478 puntos con profundidad).
   - La alinea y la **restaura con GFPGAN**: de una cara de ~150 px sale una nítida de 512 que sigue siendo él.
   - La pega en un recorte de 1024 (`cara.png`) y vuelve a sacar los puntos (`puntos.json`).
   - **Segmenta** cada píxel en fondo, pelo, piel, cara, ropa u «otros», que suelen ser gafas (`zonas.png`).
2. **`personaje.py`**:
   1. **MPFB** crea el humano con la complexión de `disenos.py`, el **cuerpo ligero** `male1591`/`female1605` (el completo
      tiene 27.000 triángulos, demasiado para 12 surfistas en un móvil), ojos y el esqueleto **`mixamo`** (huesos
      `mixamorig:…`, como el cuerpo actual del juego). Sin pelo ni cejas de MakeHuman: salen de la foto.
   2. **Divide la cabeza** (de la barbilla para arriba) para tener más polígonos.
   3. **Forma de la cara:**
      - Fotografía el modelo de frente y MediaPipe encuentra en él los mismos 478 puntos.
      - Coloca la foto sobre el modelo (escala, giro y traslado: `umeyama`).
      - Mueve la cabeza suavemente para que cada punto quede donde está en la foto (`campo`).
   4. **Pelo:**
      - Donde la foto lo ve de frente, es el de la foto.
      - Donde no (coronilla, lados, nuca), se pinta con su color real (`pelo_oculto`, para **pelo corto**).
      - El cuero cabelludo se abulta hasta donde llega el pelo en la foto.
   5. **Hornea** (Cycles) en imágenes de 2048×2048, sobre el UV del cuerpo: posición, orientación y zona de cada punto.
   6. **Pinta la textura** con numpy:
      - La piel de MakeHuman, teñida al **tono de la piel de la foto**.
      - El neopreno por zonas con los colores de la ficha, con el cuello cortado a una altura fija.
      - Lo que la foto no ve: pelo y **barba** del color de la foto. La barba baja bajo la mandíbula y acaba en una línea
        natural de la barbilla a la oreja.
      - Encima, **la foto**, allí donde mira a la cámara de la foto: solo pelo, cara y gafas, nunca la ropa ni el fondo.
   7. **Gafas de sol:** si la foto las tiene, se quedan pintadas (las 3D quedaban como manchas) y los ojos 3D, que asoman,
      se tiñen del color de los cristales.
   8. **Exporta** a `.glb` el esqueleto, el cuerpo y los ojos, y hace las fotos para revisarlo.

## Estado (24-10-2026)

Generados los 15 (`hacer_personaje.py todos`); hoja con todos en `Documents\SurfSagunto-personajes\todos.png`.
El usuario los revisará y corregirá los que no hayan salido bien.

| | Personajes |
|---|---|
| **Bien** (se les reconoce) | Bruno (validado), Jowi, José NL, Gutty, Litos |
| **Aceptables, con defectos** | Blanco y Rubén: color raro de la foto (tono rosado/oscuro), pelo con manchas en los lados · Gallu: foto gritando y mirando arriba; la barba de relleno sale como un bloque negro · Krre y Xitano: el casco y la gorra solo existen pintados por delante (falta la pieza 3D) |
| **Mal** | Froskin: melena sin volumen y piel gris morada (su foto está a contraluz) · Raúl: foto de perfil con casco: la cara sale rota |
| **No salen** | Akeny (de espaldas), Alex (de perfil y lejos), JuanP (foto muy borrosa): **hace falta una foto con la cara de frente** |

Arreglos del 24-10: `foto_cara.py` busca la cara por trozos ampliados si sale pequeña (recuperó a Blanco, Gutty y Gallu); el tono
de piel sale solo de lo que la segmentación dice que es piel de la cara (antes salía rojo si un casco tapaba la frente); el pelo
solo cuenta si está por encima de los ojos (la barba de Gallu no lo convierte en melenudo); con gorra o casco no se rompe.

Lo que falta o puede fallar:
- **Melenas** (Froskin, Litos, Xitano, Alex): `pelo_oculto` está pensado para pelo corto; una melena necesita volumen de
  verdad. Idea: un peinado de MakeHuman (`long01`, `bob01`…, se ven con MPFB) teñido del color de la foto y con la foto
  proyectada por delante.
- **Gorra y casco** (Xitano: `cap`; Krre y Raúl: `helmet`): la v1 los ponía como piezas sencillas enganchadas al hueso
  de la cabeza (está en git, commit `f261f25`, `personaje.py` paso 6); aún no están en esta versión. En la foto, el
  casco puede salir como «pelo» u «otros».
- **Fotos que no sirven**: hace falta la cara de frente. MediaPipe no la encontrará en la de Raúl (casco) ni de perfil;
  Akeny y JuanP no tienen `cara.jpg` (se usa `foto.jpg`). Con una foto mejor de Juanpe (o la original más grande) sale mejor.
- **Peso**: 2,5 MB por la textura de 2048. Para el móvil: una textura aparte para la cabeza y una pequeña para el cuerpo.
- Detalles: de lado la cara se estira un poco (una sola foto de frente); la nuca queda lisa; el borde del neopreno en el
  cuello aún tiene algún diente; neoprenos con dibujo (`torso: 'bruno'`, `'juanp'`, `suitStripes` de Litos) aún lisos.

## Siguientes pasos

1. Melenas (Froskin), gorra y casco; luego **los 15** (`hacer_personaje.py todos`) y revisar cada `comparar.png`.
2. **Visor para validar** (lo que pidió el usuario): una página que cargue cada `.glb` con `THREE.GLTFLoader` (de
   `vendor.js`), con la luz del juego, girando y en postura de surf (`stance` de `js/surfista/posturas.js` + `poseHuman`
   de `js/surfista/cuerpo.js`), al lado de su foto, y que funcione en el móvil. Para que lo abran desde el móvil, lo más
   sencillo es publicarla en GitHub Pages bajo `herramientas/` (no toca el juego), **pero pregunta antes de subir nada**.
3. Solo cuando lo validen, **aplicarlo al juego**:
   - Cargar el `.glb` de cada personaje en `js/surfista/cuerpo.js` y `rig.js` (hoy hay un solo cuerpo para todos y se le
     pinta por zonas).
   - Dejar de esconder el hueso de la cabeza (`b.Head.scale.setScalar(0.001)`) y de dibujar la cabeza de esferas de
     `js/surfista/muneco.js`.
   - Quitar los colores por zonas de `colorHuman`.
   - Ajustar `HUMAN.legLen` y las posturas: manos en la tabla, pala del kayak, manillar de la moto.
   - Medir fps con 11 bots (`herramientas/pruebas/fps.js`) y el peso de descarga. Si un móvil no puede, dejar el muñeco
     actual en calidad baja.
