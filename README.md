# tunealo-motor

Motor de vídeo de la serie interactiva **Tunealo** (TikTok/YouTube TuDecides, español) y **Junker**
(YouDecide, inglés): un coche feísimo que la audiencia tunea votando en comentarios durante 30 días.

- `engine/render.py`, `engine/chars.py`: motor «A o B» (subtítulos, cabecera, render por escenas, personajes).
  Personajes de esta serie: `leo`, `abuelo`, `bruno`, `marta`.
- `engine/car.py`: el coche por piezas (cada voto es un parche del estado).
- `engine/episode.py`: episodio genérico a partir de `episodes/epNN/spec_LANG.json` (voz Kokoro, revisión, render).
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
