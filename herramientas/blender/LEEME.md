# Personajes realistas en Blender (fase 7 del plan) — dónde está y cómo seguir

**Para la próxima sesión, que empieza sin contexto: lee esto entero antes de tocar nada.**

## Qué pidió el usuario (22-10-2026)

- Los personajes del juego parecen hechos de bolas. Hay que hacerlos realistas **y que cada uno se reconozca al compararlo con sus fotos** (`img/personajes/<id>/foto.jpg` y `cara.jpg`).
- Hacerlos en **Blender**, teniendo en cuenta que el juego tiene que ir bien **en el navegador del móvil**.
- **No aplicarlos al juego todavía.** Cuando estén, decirle al usuario **cómo verlos** para validarlos (él y Juanpe) antes de aplicarlos.
- Al cerrar esta sesión pidió dejarlo **todo en local**: la rama `personajes-realistas` **no está subida a GitHub**. No la subas ni la unas a `main` sin que el usuario lo pida.

## Qué hay instalado en este ordenador

- **Blender 5.2.3 LTS**: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` (el que se usa). También quedó instalado Blender 4.5 LTS; no se usa.
- **MPFB** (MakeHuman para Blender, licencia libre) como extensión de Blender 5.2. Si faltara: `blender -b --online-mode -c extension sync` y `blender -b --online-mode -c extension install mpfb --enable`.
- **Paquete de MakeHuman `makehuman_system_assets`** (CC0: pieles, ojos, cejas, peinados, cuerpos ligeros) descomprimido en
  `C:\Users\leodi\AppData\Roaming\Blender Foundation\Blender\5.2\extensions\.user\blender_org\mpfb\data\`
  (carpetas `skins`, `hair`, `eyes`, `eyebrows`, `proxymeshes`…). Si faltara, descargarlo del espejo rápido (el `files2` va a 45 KB/s):
  `curl -L -o makehuman_system_assets_cc0.zip https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip` y descomprimirlo en esa carpeta.

## Archivos (en esta carpeta)

| Archivo | Qué hace |
|---|---|
| `fichas.mjs` | Saca las fichas de `js/datos/personajes.js` (colores de piel, pelo, neopreno…) como JSON |
| `disenos.py` | Lo que no está en la ficha y sale de mirar las fotos: complexión, piel base, peinado, barba, y dónde están los ojos en `cara.jpg` (si está de frente) |
| `personaje.py` | Monta un personaje y lo exporta a `.glb` (y hace fotos con `--fotos`) |
| `comparar.py` | Junta en una imagen la foto real y las fotos del modelo, para revisar |

Uso (desde la raíz del repo):

```
node herramientas/blender/fichas.mjs > <carpeta>/fichas.json
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --python herramientas/blender/personaje.py -- bruno <carpeta>/fichas.json <carpeta> --fotos
python herramientas/blender/comparar.py <carpeta> bruno        → <carpeta>/bruno-comparar.png
```

Cada personaje tarda ~17 s. Salen `<id>.glb` (~1–1,7 MB, 3.500–7.600 triángulos), `<id>-cuerpo.png` y `<id>-cara.png`.

## Cómo funciona `personaje.py`

1. **MPFB** crea el humano con la complexión de `disenos.py`, el **cuerpo ligero** `male1591` / `female1605` (~3.000 triángulos; el completo tiene 27.000, demasiado para 12 surfistas en un móvil), ojos, cejas, peinado del paquete y el esqueleto **`mixamo`**: sus huesos se llaman `mixamorig:Hips`… igual que el cuerpo actual, así que `js/surfista/cuerpo.js` (que orienta cada hueso hacia los puntos de la postura) debería servir casi tal cual.
2. **Hornea** (Cycles) en imágenes de 1024×1024, sobre el UV del cuerpo: la posición y la orientación de cada punto, y la zona del cuerpo (como `boneCat` de `cuerpo.js`: piel, antebrazo, brazo, tronco, bañador, espinillas, pies).
3. **Pinta la textura** con numpy: la piel de MakeHuman teñida al tono de la ficha, el neopreno por zonas con los colores de la ficha, la barba pintada (`sombra`, `perilla`, `poblada`) según la posición respecto a los ojos y, si `ojos_foto` está, **la cara de `cara.jpg` proyectada de frente** (alineando sus ojos con los del modelo).
4. Materiales sencillos (los que entiende glTF), pelo y cejas teñidos del color de la ficha, y **accesorios** enganchados al hueso de la cabeza: gafas de sol (a quien las lleva en sus fotos: bruno, jowi, krre, xitano, juanp), gorra (`cap`) y casco (`helmet`).
5. Exporta a `.glb` solo el esqueleto, el cuerpo ligero, ojos, cejas, pelo y accesorios.

## Estado

- Probado con **Bruno** (cara de la foto, gafas, barba poblada, neopreno negro con hombros azules), **Gallu** (calvo, barba, licra amarilla, bañador, aletas) y **Froskin** (rubia, melena, neopreno entero). Bruno se reconoce bien gracias a la foto; los demás, por complexión, pelo, barba y colores.
- **Todavía no** se ha generado el resto ni se ha mirado ninguno dentro de three.js (solo en fotos de Blender).

Defectos conocidos para pulir:
- El borde del neopreno en el cuello aún sale algo borroso; el bajo del bañador de Gallu, dentado (el cuerpo ligero tiene pocos polígonos: quizá trazar esos bordes por altura, como ya se hace con el cuello, o usar un cuerpo algo más denso).
- La barba pintada de Bruno, bajo la foto, hace un bloque oscuro bajo la barbilla.
- La foto de la cara y la piel de alrededor no casan del todo de tono (se ve el corte en la frente y en los lados).
- Todos los cuerpos salen bastante parecidos (delgados); revisar `musculo`/`peso` de `disenos.py` comparando con `foto.jpg`.
- Neoprenos con dibujo (`torso: 'bruno'`, `'juanp'`, `suitStripes` de Litos) aún no se pintan: solo colores lisos.
- Elección dudosa: Litos con `long01` (melena muy larga); JuanP y Rubén con `afro01`.

## Siguientes pasos

1. Pulir los defectos de arriba con Bruno, Gallu y Froskin, y generar **los 15** (falta un lanzador, p. ej. `hacer-personajes.mjs`, que recorra todos los ids).
2. **Visor para validar** (lo que pidió el usuario): una página que cargue cada `.glb` con `THREE.GLTFLoader` (de `vendor.js`), con la luz del juego, girando y en postura de surf (`stance` de `js/surfista/posturas.js` + `poseHuman` de `js/surfista/cuerpo.js`), al lado de su foto, y que funcione en el móvil. Para que el usuario y Juanpe la abran desde el móvil, lo más sencillo es publicarla en GitHub Pages bajo `herramientas/` (no toca el juego), **pero pregunta antes de subir nada**.
3. Solo cuando lo validen, **aplicarlo al juego**: cargar el `.glb` de cada personaje en `js/surfista/cuerpo.js` y `rig.js` (hoy hay un solo cuerpo para todos y se le pinta por zonas); dejar de esconder el hueso de la cabeza (`b.Head.scale.setScalar(0.001)`) y de dibujar la cabeza de esferas de `js/surfista/muneco.js`; quitar los colores por zonas de `colorHuman`; ajustar `HUMAN.legLen` y las posturas (manos en la tabla, pala del kayak, manillar de la moto); medir fps con 11 bots (`herramientas/pruebas/fps.js`) y peso de descarga. Si un móvil no puede, dejar el muñeco actual en calidad baja.
