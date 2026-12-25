# Divulgación: noticia científica ilustrada en 3D (hueco de las 21:00)

> **PARRILLA (desde el 26-12-2026): lee antes `PARRILLA.md` y `state/parrilla.json`. Deciden qué se publica y a qué hora, por encima de
> este documento.** Formato retirado: no lo hagas salvo que la parrilla lo pida.

**Prueba del 17-12-2026 al 30-12-2026** (petición del usuario, tras ver que los vídeos de noticias hechos a mano
—el bebé, el Silbón, el titanosaurio— rinden mejor que la media). Durante la prueba, en el hueco de las 21:00
`divulgacion` sustituye a `verdadmentira`: bola → divulgación → bola → ¿Qué prefieres? → … El 31-12 se comparan
en Windsor sus visitas, comentarios y tiempo de visualización con los de los polls y la bola, y el usuario decide.

Un vídeo = una noticia real y reciente de ciencia (paleontología, arqueología, espacio, animales, naturaleza,
medicina e investigación, tecnología, inventos), contada en ~65 s con escenas 3D generadas por `engine/divul.py`
(estética 3D del canal: mundos con luz y cámara en movimiento, objetos 3D y personajes 2D encima). ES y EN cuentan
la misma noticia (adaptación natural, no literal).

## 1. Elegir la noticia (lo más importante)
1. Busca con WebSearch noticias de ciencia de los **últimos 7 días** (en español: SINC, EFE Ciencia, Europa Press
   Ciencia, CSIC, universidades, museos; en general: NASA, ESA, Nature, Science, Reuters, BBC…). Prioriza las que
   tengan relación con España (el canal ES es español) y que tengan un dato sorprendente que se entienda en 1 frase.
2. **Compruébala en al menos 2 fuentes fiables** y abre (WebFetch) al menos una para leer los detalles. Solo escribe
   datos que estén en las fuentes. Si dos fuentes no coinciden en una cifra, usa la más prudente o no la uses.
3. Prohibido: política, religión, guerras, crímenes, sucesos o desastres con víctimas, temas sexuales, polémicas,
   consejos de salud o dietas, curas milagro y **personas reales como protagonistas** (no pongas nombres de personas
   en pantalla ni en la voz: di «un equipo del CSIC», «investigadores de la Universidad de…»). Nada de fotos.
4. No repitas un tema de `history` (`details.topic` de los `divulgacion` anteriores) ni una noticia que ya
   salió a mano (titanosaurio de Isona, el bebé, el Silbón).
5. Si no encuentras ninguna noticia que cumpla todo esto, haz ese día `verdadmentira` como antes y dilo al final.

## 2. Guion (`divul/dNN/spec_es.json` y `spec_en.json`)
- 155-170 palabras en español y 175-190 en inglés (voz M5, más pausada que la anterior), **62-68 s de voz** (`voice` lo mide; fuera de 61,5-70 s no sigue).
- **Gancho en el primer segundo**: la primera frase tiene 8 palabras como mucho y es lo más sorprendente
  («Bajo una montaña de Lleida dormía un gigante.»), nunca contexto («Hoy os traigo una noticia…»).
- Orden: gancho → dónde/quién → qué encontraron → por qué importa (un número, una comparación de tamaño o una
  lista) → qué pasa ahora → **pregunta final** que invite a comentar (con 2-3 opciones en pantalla).
- Frases cortas. Escribe los números de la voz en letras («setenta millones»); en pantalla, con cifras.
- Las citas entre «» solo si la fuente las recoge así; si no, no uses `quote` literal: resume («SERÁ UNA ESPECIE
  NUEVA» solo si lo dijeron). `attrib` = institución, no persona.
- Tercera persona, tono de divulgador entusiasta, sin exagerar ni inventar.

### Formato del spec
```json
{
 "format": "divulgacion", "episode": NN, "output_name": "DIVULGA_NN_es.mp4",
 "voice": "M5", "kokoro_lang": "es",
 "topic": "Cuello de titanosaurio en Isona (Lleida)",
 "kicker": "Ciencia · España", "source": "Fuente: EFE · Institut Català de Paleontologia",
 "sources": ["https://...", "https://..."],
 "accent": "naranja",
 "scenes": [ { "kind": "hook", "say": "...", "world": "desierto", "obj": "skeleton", "big": "UN TITÁN\nBAJO *LLEIDA*", "tag": "+70 millones de años" }, ... ]
}
```
EN: `"voice": "M5"`, `"kokoro_lang": "en-us"`, `"output_name": "DISCOVERY_NN_en.mp4"`, `kicker` en inglés
(«Science · Spain»), mismo `episode`, mismas escenas traducidas. `accent`: rojo, naranja, azul, verde, morado,
turquesa, amarillo (cambia cada vídeo). `*palabra*` en `big`/`title` la pinta en amarillo; `\n` parte la línea.

**Escenas** (6-11; la primera `hook`, la última `question`). Campos comunes: `say` (lo que dice la voz en esa
escena), `world`, `cam` (opcional), `tint` (opcional, color [r,g,b] 0-1 del objeto), `size` (opcional).

| kind | qué se ve | campos |
|---|---|---|
| `hook` | objeto grande con foco, título enorme | `obj`, `big`, `tag` |
| `object` | el objeto gira; 1-3 etiquetas apiladas | `obj`, `labels` [≤3], `title` opcional, `anim` spin/still/pulse |
| `place` | chincheta que cae sobre el mapa 3D + nombre del sitio | `place`, `tag`, `obj` opcional al lado |
| `compare` | 2-3 cosas a escala real, una al lado de otra | `items` [{`obj` o `"person"`, `size` en metros, `label`}], `title` |
| `number` | cifra enorme (cuenta si es ≥ 10) + barras 3D opcionales | `value` («70», «1.500», «3 de cada 4»), `sub`, `obj`, `bars` [{`v`, `label`}] |
| `list` | 2-3 elementos sobre pedestales, la cámara pasa de uno a otro | `items` [{`obj`, `label`}], `title` |
| `people` | 1-2 investigadores (personajes 2D) junto a una mesa + tarjeta con la cita | `who` [cientifica, cientifico, exploradora, explorador, mayor], `quote`, `attrib`, `obj` |
| `timeline` | 2-4 hitos con fecha, la cámara avanza | `points` [{`when`, `label`, `obj`}], `title` |
| `question` | objeto + pregunta + 2-3 opciones + «COMÉNTALO ABAJO» | `obj`, `big`, `options`, `cta` |

**Mundos** (`world`): campo, desierto, museo, lab, espacio, mar, ciudad, nieve, noche, cueva, fondo (fondo marino), playa. Usa 3-5 distintos por
vídeo y que cuadren con la historia (fósiles: desierto/cueva/museo/lab; espacio: espacio/noche; océano: mar…).

**Objetos** (`obj`): dino (saurópodo), trex, skeleton, bone, skull, ammonite, mammoth, planet, earth, moon, sun,
asteroid, rocket, satellite, telescope, blackhole, virus, cell, dna, brain, heart, pill, flask, microscope, robot,
chip, battery, solar, turbine, phone, tree, mountain, volcano, iceberg, whale, fish, bug, car, train, plane, ship,
bus, building, house, tower, coin, chest, amphora, gem, book, pyramid, trophy, drop, cloud, atom, bulb,
pig (figurita de cerdito, blanca), hut (cabaña de madera con tejado de paja; añadidos el 21-12), shark (tiburón de puntas negras), video (pantalla con botón de reproducir, siempre de frente),
coral (añadidos el 25-12).
`python3 engine/divul.py - - catalog` los pinta todos en `/tmp/divul_catalog.jpg`. Elige el que mejor represente
cada escena; si ninguno encaja, usa uno genérico del tema (flask, microscope, book, earth) y apóyate en las etiquetas.

**Extras** (desde el 25-12): `dist` (hook, object, question, people) aleja la cámara si el objeto se corta (1.2-1.8);
`swarm` en `number` añade N copias pequeñas del objeto detrás (grupos de animales).

**Cámara** (`cam`, opcional; si no, se elige sola): orbit, push, crane, pull, low, top, drift.

## 3. Comandos
```
python3 engine/divul.py divul/dNN es voice    # valida el spec y el arranque, genera voz; mira duration_ok
python3 engine/divul.py divul/dNN en voice
python3 engine/divul.py divul/dNN es stills   # mira out_es/review.jpg y opening_es.jpg; "opening_ok" tiene que ser true
python3 engine/divul.py divul/dNN en stills
python3 engine/divul.py divul/dNN es render   # ~6-8 min por idioma
python3 engine/divul.py divul/dNN en render
```
- `voice` sale con error si el spec no cumple (te dice qué) o si el arranque se parece a otro vídeo de divulgación
  (primera frase, frases del principio, mundo+objeto de la primera escena): corrige y repite.
- **Revisa `review.jpg` de verdad**: que cada escena enseñe lo que dice la voz, que no haya textos cortados ni
  etiquetas encima de otras, que el objeto se vea (ni tapado ni diminuto). Si algo falla, cambia `obj`, `world`,
  `cam`, `size` o acorta textos y vuelve a sacar `stills`.

## 4. Publicar
Igual que el resto del hueco de las 21:00 (`OPERACION_EXTRA.md`, «2. Subir y programar»): mp4 en
`tunealo-videos/divul/`, Buffer a las 21:00 (YouTube TuDecides ES, YouTube YouDecide EN, TikTok TuDecides ES).
- Título con lo que la gente busca + gancho: «Hallan en Lleida el cuello de un dinosaurio gigante 🦕 ¿Especie
  nueva?». 3-4 hashtags del tema (#ciencia #dinosaurios #paleontologia #curiosidades). `isAiGenerated: true`.
- En el texto pon «Fuentes:» con 1-2 de las webs consultadas (nombre del medio o institución) y la pregunta final.

## 5. Historial
Entrada en `state/extra.json` → `history`: `format` `"divulgacion"`, `slot` `"21:00"`, `folder` `divul/dNN`,
`nn`, `titles`, `urls`, `buffer_ids`, `details` = {`topic`, `sources` (URLs), `hook` (primera frase ES),
`scenes` [kind/world/obj de cada escena]}. Sube `counters.divulgacion`. Commit de `divul/dNN` (specs, timing,
`opening_*.npy/.jpg`; sin mp4, audio ni `out_*`).
