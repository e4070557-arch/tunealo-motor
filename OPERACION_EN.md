# Operación EN: YouTube YouDecide a las 13:00 y a las 18:00 (Madrid)

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** Los huecos de las 13:00 y 18:00 en inglés ya no existen.

> **YouTube (desde el 20-12-2026): lee `YOUTUBE.md` y haz caso a eso por encima de lo que diga este documento.**
> Plan gratuito: Buffer solo admite 1 Short cada 24 h por canal y Windsor 1 subida al día.
> Aquí: la tarea de inglés de las 13:00/18:00 queda en pausa (YouDecide solo tiene hueco para el vídeo de las 21:00).

Desde el 16-12-2026 (petición del usuario, según las estadísticas) Reboot y Junker en inglés están en pausa: sacaban
10-120 visitas en YouTube YouDecide, mientras que los polls y la bola en inglés sacan 900-1.300. Sus dos huecos diarios
en YouTube YouDecide pasan a ser:

| hora | `slot` en `state/extra.json` | formato |
|---|---|---|
| 13:00 | `"13:00-en"` | poll en inglés, alterna `verdadmentira` ↔ `queprefieres` (el contrario del último con ese `slot`) |
| 18:00 | `"18:00-en"` | `multiball` en inglés |

El hueco de las 21:00 (ES + EN) sigue siendo de `OPERACION_EXTRA.md` (otra tarea). Con los tres, YouTube YouDecide
publica 3 vídeos al día: no subas nada más a ese canal.

Todo lo demás (entorno, motores, reglas de variedad, arranque distinto, revisión de `review.jpg`, «ok»: true, textos de
publicación, Buffer, estado) es **igual que en `OPERACION_EXTRA.md`**: léelo entero y síguelo, con estas diferencias:

1. **Solo inglés.** Escribe solo `spec_en.json` y lanza solo los pasos `en`. Nada de español ni de TikTok.
2. **Antes de empezar:** fecha de hoy en Madrid = D. Si en `history` ya hay una entrada con `date == D` y `slot`
   `"13:00-en"`, ese hueco está hecho; igual con `"18:00-en"`. Si los dos están hechos, termina con una línea.
3. **13:00 — poll:** mira la última entrada con `slot` `"13:00-en"`; si fue `verdadmentira` toca `queprefieres` y al
   revés (si no hay ninguna, `verdadmentira`). Carpeta `polls/vmNN` o `polls/qpNN` con el siguiente número de
   `counters` de ese formato. Preguntas y afirmaciones nuevas: ninguna puede estar en el historial de ningún poll
   (de ningún `slot` ni idioma). `output_name` `TRUEORFALSE_NN_en.mp4` / `WOULDYOURATHER_NN_en.mp4`.
4. **18:00 — multiball** (motor nuevo `engine/burbujas.py`, ver `OPERACION_EXTRA.md`)**:** carpeta `satisfying/sNN` (siguiente número de `counters.multiball`), solo `auto` + `stills en`
   + `render en` (`MB_NAME_EN=MULTIPLY_NN_en.mp4`). `ARENA` distinto del último multiball de **cualquier** `slot`,
   `THEME` que no esté entre los 3 últimos, título y subtítulo nuevos (`MB_TITLE_EN`, `MB_SUB_EN`).
5. **Programación:** Buffer, solo el canal de YouTube YouDecide, a las 13:00 y a las 18:00 de hoy (Europe/Madrid).
   Si alguna hora ya pasó cuando termines, prográmalo 15 minutos después de ahora y dilo en el resumen.
6. **Estado:** una entrada en `history` por vídeo, con su `slot`, `format`, `theme`, `layout`/`params`, títulos y
   preguntas o semilla; sube `counters[format]`; commit y push de `tunealo-motor` (sin mp4 ni `out_*`) y de los mp4 a
   `tunealo-videos`.

Termina con un resumen corto: qué formato salió en cada hueco, enlaces y qué quedó programado.
