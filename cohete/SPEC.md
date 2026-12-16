# «Despega»: formato del capítulo (`cohete/episodes/epNN/spec_es.json`)

`python3 cohete/tools.py prepare es N 'VOTOS'` crea el spec con todo lo calculado (no lo toques):
`ep`, `output_name`, `voice`, `rocket.before/after` (parches del cohete antes y después de montar la pieza votada),
`winner` (pieza ganadora: `word`, `part`, `by` votes/nico/tie, `votes`, `label`), `options` (voto de hoy: `A`, `B`,
`part`), `test` (solo en capítulos con lanzamiento de prueba: `alt`, `alt_text`, `mishap`, `record`, `chart`…),
`record_before`, `accent` y un `brief` con lo que el guion tiene que contar. Tú solo escribes `scenes`.

## Guion (todas las `say` juntas)
- **165-190 palabras, voz de 61,5-68 s** (`voice` lo comprueba).
- **Gancho en el primer segundo**: la primera frase (≤ 8 palabras) es lo más llamativo de hoy, nunca contexto.
- **Contexto SIEMPRE** (escena `context`, entre las 3 primeras): quién es Nico, la promesa a la abuela Carmen (su foto a
  100 km, donde empieza el espacio), cuántos capítulos van/quedan y que la gente elige cada pieza. **Reescrito cada día**
  (ninguna frase del arranque puede repetir una de otro capítulo: lo comprueba `tools/check_opening.py`). Si hay
  récord, dilo («el récord está en cuarenta y cinco metros»).
- `chosen` (desde el cap. 2): «Vosotros elegisteis X» con la palabra ganadora (`winner.word`); si `winner.by` es
  `nico`: «Nadie votó, así que eligió Nico: X»; si `tie`: «Hubo empate y desempató Nico: X». Di qué cambia en el cohete.
- Desarrollo con el `twist` del día (`brief.twist`), sin contradecir capítulos anteriores (lee sus specs).
- `options`: la pregunta y las dos palabras EXACTAS para votar: «¿Aletas de madera o de plástico? Escribe MADERA o
  PLÁSTICO en los comentarios.» + la frase exacta «Aprovecha ahora que hay pocos votos: tu voto puede decidir la
  historia.»
- Si el capítulo tiene `test`: la última escena es `launch` y su `say` empieza con la cuenta atrás y «¡despega!»
  («Tres, dos, uno… ¡despega!»), dice la altura en palabras (`test.alt_text`), si es récord o no (y por qué, si hay
  `mishap`: tumble = sale torcido por el viento, spin = gira como una peonza) y acaba con el gancho de mañana.
  Si no hay `test`, la última escena es una `beat` con el gancho de mañana.
- Números en letras en la voz («cuatro metros»); en pantalla, con cifras.
- Seguridad (`bible.json` → `safety_es`): nunca expliques cómo fabricar motores, combustible ni explosivos; los motores
  se compran o los presta el club; desde el motor de modelismo grande se lanza solo en el campo del club.

## Escenas (`scenes`, 7-14, una cada 4-8 s)
Campos comunes: `kind`, `say`, `world`, `cam`, `chars`, `big`, `label`, `icon`, `fx`, `rocket`.

| kind | qué se ve |
|---|---|
| `beat` | escena libre: el cohete (`rocket`: `after` por defecto, `before` o `none`) en un mundo, con 0-3 personajes |
| `context` | el cohete + el altímetro de 1 m a 100 km con el récord + «CAPÍTULO N DE 30»; `big` opcional (por defecto «MISIÓN: 100 KM») |
| `chosen` | el cohete de ayer → a mitad de escena aparece la pieza nueva con un destello + «PIEZA: PALABRA» |
| `options` | los dos cohetes posibles (con A y con B) lado a lado con sus palabras + «ESCRIBE A O B EN COMENTARIOS» |
| `launch` | lanzamiento de prueba: cuenta atrás, despegue, altímetro subiendo, resultado y gráfica de todas las pruebas |

- `world`: garaje (taller de Nico), patio (casa, tapia y huerto de Paco), club (campo del club de cohetería, desde el
  cap. 10), campo, noche, lab, ciudad, desierto, nieve. `launch` elige solo (patio hasta el cap. 11, club después).
- `cam`: orbit, push, crane, pull, low, top, drift, close (primer plano del cohete).
- `chars`: [{`who`: nico/carmen/paco/lola, `pose`, `expr`, `x` opcional, `look` 1/-1}]. Poses: stand, coffee, phone,
  strap, wave, shrug, head, think, hips, point, hold, cheer. Expresiones: neutral, happy, sleep, sleepy, grimace,
  surprised, worried, confused, thinking, tired, sad. Lola solo desde el cap. 10.
- `big`: título grande arriba (`*palabra*` en amarillo, `\n` parte la línea). `label`: píldora corta.
  `icon`: apple, bell, book, bulb, calendar, check, chest, cloud, cross, hourglass, key, lock, moon, star, warn…
  `fx`: flash, sparks, smoke, confetti.
- La **primera escena** es una `beat` distinta cada día (mundo + cámara + cohete distintos de los 7 capítulos
  anteriores, y los primeros 3 s distintos en imagen: lo comprueba `stills`).
- Orden típico: `beat` (gancho) → `context` → `chosen` → 2-4 `beat` → `options` → (`launch` | `beat` final).
