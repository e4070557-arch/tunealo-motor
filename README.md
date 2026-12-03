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
