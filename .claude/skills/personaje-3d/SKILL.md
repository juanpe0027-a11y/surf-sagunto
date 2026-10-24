---
name: personaje-3d
description: Hacer o rehacer el modelo 3D realista (.glb) de un surfista de Surf Sagunto a partir de su foto, con Blender + MPFB + MediaPipe + GFPGAN (fase 7 del plan). Úsala cuando pidan el personaje 3D, el modelo realista o el muñeco nuevo de alguien («haz a Gallu en 3D», «rehaz a Bruno con esta foto», «genera los 15», «que se le reconozca la cara / el pelo / la barba»), o cuando haya que revisar o arreglar uno de esos modelos.
---

# Personaje 3D a partir de su foto

El proceso validado (23-10-2026, con Bruno) está en `herramientas/blender/`; **lee primero `herramientas/blender/LEEME.md`**:
ahí está qué hace cada paso, qué hay instalado y qué falta. Lo importante para reconocer a alguien es **la cara y el pelo**:
la cara sale de su foto (restaurada con IA y con la forma 3D de sus rasgos) y el pelo, la piel y la barba toman los colores
de la foto. Esta skill son los pasos para hacerlo y revisarlo.

## Reglas

- **Todavía no se aplica al juego.** Los `.glb` se quedan fuera del repo (en Documentos) hasta que el usuario y Juanpe los
  validen. No toques `js/` por esto sin que lo pidan.
- La rama `personajes-realistas` es local: commits sí, **subir o unir a `main` solo si el usuario lo pide**.
- Todo gratis y en local (`CLAUDE.md`): nada de servicios de pago ni demos en línea con cupo. Las demos de Hugging Face
  (TRELLIS.2, CodeFormer) se quedan sin cupo gratis enseguida, y Hunyuan3D tiene una licencia que excluye la UE.
- No subas a git `herramientas/blender/.ia/` (pesa ~1 GB) ni los `.glb` o fotos de prueba.
- Explícale los resultados en español sencillo y enséñale siempre `comparar.png` (y abre el modelo si lo quiere ver).

## Pasos

1. **Preparado:** si no existe `herramientas/blender/.ia/venv`, ejecuta `python herramientas/blender/preparar.py`. Tiene que
   acabar con «Todo listo»; si avisa de Blender o MPFB, sigue `LEEME.md`.
2. **Generar:** `python herramientas/blender/hacer_personaje.py <id>` (varios ids o `todos`). Tarda unos 25 s cada uno.
   Imprime, por personaje:
   - `FOTO`: piel, pelo, barba y si tiene gafas, según la foto.
   - `CARA`: puntos encontrados y cuánto se ha movido la cara.
   - `PELO`: grosor del pelo.
   - `GLB`: tamaño y número de triángulos.
3. **Revisar tú primero:** mira `Documents\SurfSagunto-personajes\<id>\comparar.png` con la herramienta de leer imágenes.
   Compara con la foto:
   - ¿Se le reconoce de frente y de tres cuartos?
   - ¿El pelo y la barba siguen por los lados, la nuca y bajo la barbilla?
   - ¿Hay manchas de la ropa o del fondo de la foto en la cabeza?
   - ¿El cuello del neopreno sale limpio?
   Si algo falla, arréglalo (ver abajo) y repite antes de enseñárselo.
4. **Enseñárselo:** abre `comparar.png` (`Start-Process` en PowerShell) y, si quiere verlo en 3D:
   `blender --python herramientas/blender/abrir.py -- <ruta del .glb>`, o `hacer_personaje.py <id> --abrir`. Dile cómo
   moverse en Blender:
   - rueda pulsada para girar;
   - rueda para acercar;
   - tecla Inicio para encuadrar;
   - el borde naranja es solo la selección.
5. **Guardar:** si has cambiado el proceso, haz un commit en español en la rama y actualiza `LEEME.md` (estado y defectos)
   y la fase 7 de `docs/PLAN.md`.

## Si algo sale mal

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| «MediaPipe no encuentra una cara» | La foto no tiene la cara de frente (de espaldas, de perfil, borrosa). Las caras pequeñas ya se buscan por trozos (`buscar` en `foto_cara.py`) | `cara.jpg` es un recorte de `foto.jpg` y no ayuda: pide una foto de frente a Juanpe (le vale la original del móvil, sin recortar) y ponla en `img/personajes/<id>/` o indícala con `foto:` en `disenos.py` |
| La cara sale rota aunque la «encuentra» | Foto de perfil o tapada (Raúl, con casco) | Igual: hace falta otra foto |
| Piel de un color raro | Foto con dominante de color o a contraluz (Froskin, Blanco, Rubén); `PIEL_F` sale de la piel de la cara de la foto | Mejor foto; o corregir el color de la foto antes de analizarla |
| Cara deformada o desplazada | Pocos puntos encontrados en el modelo (`CARA puntos` muy por debajo de 468) o foto muy girada | Mira `<id>-mpfb-frente.png`; con una foto más de frente se arregla |
| Pelo de la ropa o del fondo en la cabeza | La segmentación se ha equivocado | Mira `foto/zonas.png` (1 = pelo, 3 = cara, 5 = gafas); en `personaje.py`, la foto solo se usa en las zonas `[1, 3, 5]` (`vale`) |
| Calvo pintado de pelo, o pelo cortado | `pelo_oculto` (zonas de coronilla, lados y nuca) | Ajusta sus alturas (`dz`) en `personaje.py`; si `PELO_F` es `None`, la foto no tiene pelo y se trata como calvo |
| Melena (Froskin, Litos, Xitano, Alex) | Aún no hay volumen para pelo largo | Pendiente: peinado de MakeHuman teñido + foto delante (`LEEME.md`) |
| Barba cortada o raya bajo la barbilla | Línea de la barba (`linea`, de la barbilla a la oreja) o corte de la foto bajo la barbilla (`vale`) | Ajusta esos números en el paso 6 de `personaje.py` y mira `<id>-barbilla.png` |
| Ojos raros tras las gafas | Los ojos 3D asoman | Ya se tiñen del color de los cristales si la foto tiene gafas (zona 5 a la altura de los ojos) |
| Picos de piel en el cuello del neopreno | Borde de la zona subdividida | El límite está en `E[2] - 0.125`: déjalo por encima del cuello del neopreno |

Para ajustar números, cambia poco cada vez, vuelve a generar (25 s) y mira las fotos de cada ángulo.
