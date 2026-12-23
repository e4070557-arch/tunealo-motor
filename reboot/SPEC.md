# Formato del spec de Reinicio / Reboot (`reboot/episodes/epNN/spec_LANG.json`)

`tools/reboot_tools.py prepare` rellena: `lang, episode, title, hud, voice, kokoro_lang, output_name, options`.
El guionista escribe `phrases`, `scenes` y `texts`. El arranque (primeras frases y primera escena) tiene que ser
distinto del de todos los episodios anteriores: ver `OPERACION_REBOOT.md` §2 y `tools/check_opening.py`. Ejemplos completos: `episodes/ep01`, `ep02`, `ep03`.

## phrases
Lista de tramos de voz (cada uno se genera por separado y entre tramos hay una pausa). Frases cortas,
números con letras («siete y catorce», «seven fourteen»), «…» para suspense. Las dos palabras de voto en MAYÚSCULAS.

## scenes
Lista en orden. Cada escena empieza en el tramo `at` (índice en `phrases`) y dura hasta la siguiente.
**Referencias de tiempo** (todos los campos `*_at`): un entero = inicio del tramo; `[tramo, palabra]` = inicio de esa
palabra (índice desde 0); `[tramo, palabra, segundos]` = con desfase; `"+1.5"` = segundos desde que empieza la escena.

### Escenas hechas (las de los episodios 1-3; se reutilizan tal cual)
| type | qué es | eventos |
|---|---|---|
| `wake` | Daniel se despierta en la cama, alarma 7:14 sonando; cartel grande `badge` («× 5») | `badge_at` |
| `loop` | Daniel en el círculo de flechas: se duerme, el círculo gira rápido, una silueta desaparece | `sleep_at`, `spin_at`, `vanish_at` |
| `recap` | Daniel + Marcos saludando; Marcos se deshace; con `lucia_at` aparece Lucía («LE RECUERDA») | `vanish_at`, `lucia_at` |
| `voted` | «VOSOTROS ELEGISTEIS» / «DECIDIÓ EL BUCLE» con la tarjeta ganadora marcada | `check_at`, `sub_at` |
| `choice` | ¿QUÉ HACE DANIEL? con tarjetas A/B; luego «¡VOTA EN COMENTARIOS!» y `tom` | `b_at`, `vote_at`, `tom_at`, `worry_at` |
| `memories` | mecánica de seguidores: «1 SEGUIDOR = 1 RECUERDO», contador `count/goal`, botón SEGUIR | `goal_at`; `count`, `goal`, `rule1`, `rule2`, `follow` |
| `sleep` | Daniel se duerme a las 23:59; `ep_next` («EPISODIO 5 · MAÑANA») | `sink_at`, `next_at` |
| `threat` | Daniel se duerme y Lucía parpadea y se deshace en rojo (`luq`, `ep3`) | `glitch_at`, `next_at` |
| `alarm` / `night` / `again` | dormitorio: alarma normal / noche con Z / alarma en rojo y manos a la cabeza | `ring_at` |
| `kitchen` / `metro` | cocina con café / metro (con `"again": true` en rojo y «× 2») | `grim_at` |
| `office_meet`, `calendar`, `radio`, `empty_desk`, `nobody`, `phone_chat`, `lucia_frame`, `hook` | escenas del episodio 1 | ver `ep01` |
| `door`, `lucia_phone`, `mother`, `photo`, `envelope`, `keynote` | escenas del episodio 2 | ver `ep02` |
| `flat`, `closed_room`, `notes`, `tally`, `last_note` | escenas del episodio 3 | ver `ep03` |

### Escena libre `beat` (para todo lo nuevo)
```json
{"type": "beat", "at": 12, "bg": "street", "bulb": false, "dust": false, "dim": 0, "blanket": false,
 "chars": [{"who": "daniel", "x": 330, "s": 0.82, "pose": "stand", "expr": "worried", "look": 1,
            "enter_at": 12, "from": -160, "changes": [{"at": [13, 2], "pose": "head", "expr": "surprised"}],
            "appear_at": null, "vanish_at": null, "glitch_at": null, "exit_at": null, "ghost": null,
            "label": "IRENE", "label_color": "red"}],
 "props": [{"kind": "question", "x": 860, "y": 520, "at": 13}]}
```
- `bg`: bedroom_day, bedroom_night, bedroom_red, kitchen, kitchen_red, office, metro, corridor, living, lobby,
  empty_flat, street (noche), street_day, station (estación abandonada, reloj 3:33), dark, dark_red, dark_warm.
  En los dormitorios, para alguien acostado: `"blanket": true` y el personaje con `y: 1402, expr: sleep, shadow: false`
  (incorporado: `y: 1185`).
- `who`: daniel, marcos, lucia, madre, irene, cw1, cw2, cw3, pax1, pax2. `x` 150-930, `y` 1235 (pies), `s` 0.7-0.85.
- `pose`: stand, coffee, phone, strap, wave, shrug, head, think. `expr`: neutral, happy, sleep, sleepy, grimace,
  surprised, worried, confused, thinking, tired, sad. `look`: -1 izquierda, 0, 1 derecha.
- Personaje: `enter_at` (entra andando desde `from`), `exit_at` (sale hacia `to`), `appear_at` (aparece),
  `vanish_at` (se deshace y desaparece), `glitch_at` (parpadea deshaciéndose), `ghost` (0-1, transparente),
  `changes` (cambios de pose/expresión/mirada en un momento).
- `props` (`at` = cuándo aparece; `until` = hasta cuándo; `"layer": "back"` = detrás de los personajes):
  `label` (text, color, size: título grande con brillo), `text` (texto pequeño), `pill` (etiqueta de color),
  `big` (text: «× 5», «3:33», golpe de efecto), `question`, `exclaim`, `clock` (text, ring_at), `note` (lines,
  red_last, size, se escribe sola; `strike: true` tacha cada línea menos la roja), `envelope` (name, opened, s), `key`, `stamp` (text), `phone` (title, lines, color),
  `zzz`, `flash`, `loop` (círculo de flechas; color), `notes_wall` (pared de notas; n, date, dur).
  `mirror` (espejo de pie; w, h, `"layer": "back"`; `reflect`: lista de reflejos `{who, dx, s, pose, expr, look, ghost,
  vanish_at, glitch_at}` dentro del cristal; `reflect: []` = espejo vacío). Ver `ep07`.
  `pocketwatch` (el reloj de bolsillo dorado parado a las 7:14; s, glow, `crack_at` = se agrieta el cristal). Ver `ep17`.
  Colores: red, cyan, amber, yellow, white, green, purple, grey.

### Zonas seguras
Cabecera arriba (y < 360) y subtítulos en y≈1360: nada importante por encima de y=400 ni por debajo de y=1250 ni pegado
al borde derecho (x > 960). Etiquetas sobre cabezas: hacia y = 430-520.

## texts
Textos en pantalla del idioma (se aplican a todas las escenas; una escena puede llevar los suyos en `text`).
Para `choice`: `q`, `vote`, `tom`, `a_word`, `a_sub` (2 líneas), `b_word`, `b_sub`. Para `voted`: `chose`, `chosen`
("a" o "b"), `a1`, `a1s`, `b1`, `b1s`, `sister` (subtítulo). Para `sleep`: `ep_next`. Para `threat`: `luq`, `ep3`.
Para notas de `last_note`: `note` (lista de líneas). Copia los de `ep03` y cambia lo que toque.
