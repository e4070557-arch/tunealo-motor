# tunealo-motor

Motor de vídeo de la serie interactiva **Tunealo** (TikTok/YouTube TuDecides, español) y **Junker**
(YouDecide, inglés): un coche feísimo que la audiencia tunea votando en comentarios durante 30 días.

- `engine/render.py`, `engine/chars.py`: motor «A o B» (subtítulos, cabecera, render por escenas, personajes).
  Personajes de esta serie: `leo`, `abuelo`, `bruno`, `marta`.
- `engine/car.py`: el coche por piezas (cada voto es un parche del estado).
- `engine/episode.py`: episodio genérico a partir de `episodes/epNN/spec_LANG.json` (voz M5 de Supertonic, revisión, render).
- `bible.json` (de `tools/make_bible.py`): giros y votaciones de los 30 días.
- `state/`: estado de cada idioma (día publicado, piezas, historial, IDs de vídeo).
- `tools/`: contar votos, preparar el día, cerrar el día.
- `legacy_ep1/`: el episodio 1 tal como se hizo.

Los vídeos publicados se alojan en `e4070557-arch/tunealo-videos` (público) para que Buffer pueda descargarlos.
Procedimiento completo de cada día: **[OPERACION_DIARIA.md](OPERACION_DIARIA.md)**.

## Reinicio / Reboot (13:00)
Serie de misterio en bucle (Daniel revive el martes 1 de diciembre). Motor propio en `reboot/` (`episode.py`, escenas, personajes, biblia en `reboot/bible.json`, formato en `reboot/SPEC.md`), estado en `state/reboot_LANG.json`, herramientas en `tools/reboot_tools.py`. Procedimiento: **[OPERACION_REBOOT.md](OPERACION_REBOOT.md)**.

## Aspecto 3D (desde el 11-12-2026)
`engine/look3d.py` da volumen a todos los vídeos nuevos: `shade()` ilumina los sprites de personajes y coches
(se aplica dentro de `draw_char` y `car._sprite`), las bolas del multiball son esferas con luz difusa, brillo y
contorno, y `post()` da el acabado de cámara (tilt-shift arriba/abajo, bloom en las luces y gradación de color)
antes de dibujar HUD y subtítulos en `engine/render.py`, `reboot/render.py` y `engine/multiball.py`.
No hay que hacer nada en las tareas diarias: se aplica solo.

## Escenarios 3D (desde el 11-12-2026)
`engine/gl3d.py` (OpenGL por software con EGL/llvmpipe; sin GPU) + `engine/rooms3d.py` (habitaciones low-poly con luz,
sombras y cámara viva). Reinicio/Reboot: todos los fondos (`bedroom_*`, `kitchen*`, `office`, `metro`, `corridor`,
`living`, `lobby`, `empty_flat`, `street*`, `station`, `dark*`) son 3D; si la escena no retoca el fondo, la cámara hace un
travelling suave en cada fotograma (`reboot/render.py::_live_bg`). Tunealo/Junker: `workshop`, `street`, `night` y
`auction` se renderizan en 3D con una cámara equivalente a la Cam 2D del motor. Personajes, coche, carteles y
subtítulos siguen siendo 2D encima (como en las animaciones de referencia). Necesita `pip install moderngl`.
Importante: no abrir OpenGL en el proceso padre antes de repartir el render con multiprocessing (EGL heredado por fork
se bloquea); por eso la comprobación del arranque se hace en un proceso aparte en `render_all`.


## Divulgación (desde el 17-12-2026)
`engine/divul.py` + `engine/props3d.py` (biblioteca de objetos y mundos 3D) + `engine/lv.py` (utilidades 2D): noticia científica real contada en ~65 s con escenas 3D. Procedimiento: `DIVULGACION.md`. Prueba en el hueco de las 21:00 en lugar de ¿Verdad o mentira? hasta el 30-12.

## Motor 3D con dirección plano a plano (desde el 23-12-2026)
`motor3d/` (Three.js en Chromium sin GPU): `core.js` (render, acabado, cámara, textos), `people.js` (reparto de todas las
series), `car.js` (el coche por piezas en 3D), `sets.js` (escenarios y objetos), `sfx.py` (efectos), `render.py`. Guía:
**[DIRECCION_3D.md](DIRECCION_3D.md)**. Ejemplo completo: `examples/ep20_3d/`. Lo usa Tunealo; el resto sigue con su motor.

`motor3d/rocket.js` (cohete por piezas) y `motor3d/sets_despega.js` (garaje, patio, club, cielo, rótulos): serie **Despega**, ver [OPERACION_COHETE.md](OPERACION_COHETE.md).
