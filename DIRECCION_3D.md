# Dirigir un episodio con el motor 3D (`motor3d/`, desde el 23-12-2026)

Cada episodio se **dirige plano a plano en código**, no con plantillas: escribes `episodes/epNN/shots.js` y tú decides
cámara, luz, actuación y montaje. El listón es `examples/ep20_3d/` (míralo entero antes de escribir: es la referencia de
calidad y de sintaxis: el episodio 20 rehecho como piloto). No copies sus planos: inventa los de hoy.

## Flujo
```
pip install --break-system-packages -q playwright pillow        # además de lo de OPERACION_DIARIA.md §0 (voz)
(cd motor3d && npm i --silent)
python3 engine/episode.py episodes/epNN es voice           # igual que siempre: audio_es.mp3 + timing_es.json
#   -> escribe episodes/epNN/shots.js
python3 motor3d/render.py episodes/epNN es stills          # 2 fotogramas por plano -> out3d_es/review_1.jpg, review_2.jpg
python3 motor3d/render.py episodes/epNN es stills 3.2 17.5 # solo esos segundos (para comprobar una corrección)
python3 motor3d/render.py episodes/epNN es opening         # arranque distinto a todos los anteriores: "opening_ok": true
python3 motor3d/render.py episodes/epNN es render 540      # ~1 s por fotograma (~35 min en total). REANUDABLE
```
- `render` va por planos y se para solo a los N segundos: **repite la misma orden (timeout de 600 s) hasta que la última
  línea sea `"ok": true`**. `"ok": false` con `pendiente` solo significa que falta seguir. No toques `shots.js`, el spec ni
  `motor3d/` una vez empezado: cualquier cambio obliga a rehacer todos los planos.
- Si solo cambian los efectos de sonido **no** relances `render`: usa `mux`.
- **Mira las hojas de revisión de verdad** y corrige antes de renderizar. Lo normal son 2-3 vueltas de `stills`.

## El spec
`phrases` como en `OPERACION_DIARIA.md` §2. `scenes` ya no describe el montaje, pero `tools/check_opening.py` lo usa para
que el arranque no se repita: pon una entrada por plano con
`{"type": "3d", "at": <frase>, "bg": "taller-noche", "cam": "dentro de la taquilla", "que": "qué se ve"}`. Te sirve de guion
gráfico: escríbelo **antes** que el código.

## `shots.js`
```js
export default K=>{
const {taller,person,makeCar,look,move,post,label,P,spec,sm,out,blink}=K;   // todo sale de K
const A=taller(),coche=makeCar(A.s,spec.car.after),leo=person(A.s,'leo',1.4);
return{hud:['TUNEALO',['DÍA 21/30','104 $']],hl:['carta','flecha'],            // hl: palabras en amarillo en los subtítulos
 shots:[
  {a:0,f(t,k,d){A.light('noche',t);coche.at(0,0,0,-.9).lights(1);leo.pose({pose:'think',expr:'surprised',look:[1,0],blink:blink(t)}).at(-1.2,0,1.4);
     move({p:[.8,1.2,6.4],q:[0,1.1,0],f:46},{p:[.2,1.2,5.2],q:[-.2,1.1,0],f:46},sm(0,1,k),t);post({ex:1.2});return A},
   over(t){label('104 $',540,540,180,{k:(t-P(1,'ciento'))/.3,col:'#8fe39a'})}},
 ],
 sfx:[['amb','taller'],['ritmo',92],['impact',P(0,'carta')]]}}
```
- `a`: segundo en que empieza el plano (el primero, 0). **Usa siempre `P(i)`, `P(i,'palabra')` y `E(i)`** (inicio de la
  frase i, de esa palabra, final de la frase) para que imagen y voz casen; corta 0,15-0,25 s antes de la frase.
- `f(t,k,d)`: coloca todo para el instante `t` (k = 0→1 dentro del plano, d = segundos desde el corte), llama a la cámara y
  devuelve el escenario. Tiene que ser **función pura de t** (nada de `Math.random` ni de acumular estado).
- Los objetos se crean una vez arriba y se quedan donde los dejó el plano anterior: al empezar cada plano **oculta lo que no
  sale** (`obj.hide()` o `.visible=false`). `over(t,k,d)` dibuja textos encima. `hud:false`, `caps:false` y `capY:1300` por plano.

### Escenarios (`{s, light(modo,t,k)}`; ancho útil en vertical: a 6 m de distancia con f:46 caben ~2,9 m)
| | luz | notas |
|---|---|---|
| `taller()` | `dia` `calido` `noche` `foco` | banco y herramientas al fondo izquierda (x -4,2…-2; tablero a y=0,97), carro rojo x=-0,7 z=-2,75, persiana derecha. `.bench.intensity` = lámpara del banco (bájala a .8 en primeros planos de papeles) |
| `calle()` | `noche` `dia` `tarde` | calzada en z -3…5; farolas en x=-3,2 y 3,6 |
| `rally()` | — | 1979, recuerdos del abuelo. `.polvo(x,t)` detrás del coche. Usa `post({sat:.6,tint:[1.12,1,.82]})` |
| `subasta()` | `show` | tarima a y=0,16; atril en x=-2,55 z=1,7; `.heads.visible=true` público en primer término (cámara a z≥8) |
| `plato()` | — | para comparar A/B: `.peana(x,y,z,radio,color)` |

### Coche: `makeCar(escenario.s, estado)`
Morro hacia +x, 4,3 m. `.at(x,y,z,giroY)`: `-Math.PI/2` = de frente a cámara, `-.9` = tres cuartos de frente, `-2.4` = tres
cuartos trasero, `0` = de lado. `.lights(0-1.5)`, `.neon(k)`, `.roll(rad)` (metros/.335), `.shake(t,k)`, `.hide()`.
Estados: `spec.car.before`, `spec.car.after`, `spec.options.A_state`, `spec.options.B_state`, `BASE` (día 1), `RALLY79`,
`BRUNO` (el rival). Todas las piezas de la biblia existen en 3D. Piezas y desde dónde lucen: llantas/pinzas/neumáticos
`p:[1.8,.46,2.3] q:[1.36,.38,.8]` con coche en 0 y giro -.12; frontal (parrilla, faros, antinieblas) de frente a 4,5-5,5 m;
baca/techo con cámara a y=2,4; persiana/alerón tres cuartos trasero; faldones y emblema de lado y a baja altura.

### Personajes: `person(grupo, nombre, resolución=1)` (1.4-2 si va en primer plano)
Tunealo: leo, abuelo, bruno, marta. Despega: nico, carmen, paco, lola. (También están los de Reinicio.) Son recortes 2D: siempre miran a cámara
(`.at(x,y,z,escala,flip,giroY)`, flip -1 = espejo). `.pose({...})`: `pose` stand coffee phone strap wave shrug head think hips
point hold cheer cross up · `expr` neutral happy laugh sad worried surprised scared thinking confused angry sly grimace tired
sleepy sleep proud · `look:[x,y]` (-1…1) · `blink:blink(t)` · `walk:t*9` · `talk:t` · `hand` mug phone wrench key letter hammer ·
`lean` `tilt` (rad) · `shake` (px) · `breath` · `arms` [[codoI],[manoI],[codoD],[manoD]] libre.

### Objetos
`locker(g,'7')` (`.open(0-1)`, `.lock`), `llave(g,.17)`, `papel(g,ancho,alto,['línea','línea'],{sig,sobre:1,size})`,
`libro(g,{lines})` (`.turn(0-1)`), `card(g,w,h,px,(c,W,H)=>{…},{glow,alpha,p,r})` para cualquier cartel, pantalla o foto,
`new Puffs(g,n,color)` (humo, polvo), `spr(glowT,color,tamaño,[x,y,z],g,opacidad)` (halo de luz), `beam` (haz), `blob` (sombra de
contacto). Lo que falte **constrúyelo** con `M(box(w,h,d,r),mat(color)|glossy(color)|chrome(),[x,y,z],grupo)` y `K.T` (Three.js):
un motor, una grúa, una lona, una cámara de tele… Si va a repetirse, añádelo a `motor3d/sets.js`.

### Motores (`motor3d/motores.js`, desde el cap. 23; ejemplo: `episodes/ep23/shots.js`)
`makeMotor(g)` = el original P-03 (poleas hacia +x, trompetas de admisión hacia +z) y `makeV8(g)` = el rival moderno: `.at(x,y,z,giro,escala)`,
`.late(0-1)` luz interior, `.gira(a)` poleas; solo el original: `.sucio(0-1)` polvo, `.shake(t,k)`, `.placa`. `pale(g)` palé (tablero a y=0,16),
`placaP03(g,ancho)` chapa grabada, `panal3D(g,ancho,alto)` rejilla de panal real. Escala 1 = 1,05 m de largo. Leo se quema si está justo
bajo la lámpara (x≈0, z≈0,5) con `calido`: baja la luz a .78.

### Cámara, acabado y textos
`look([pos],[mira],fov,t,pulso)` · `move({p,q,f},{p,q,f},k,t,pulso)` · `post({ex,vig,fl,tint,sat})` (sube `ex` a 1,3-1,7 de noche;
`fl` = destello en un corte: `.5*(1-d/.12)`) · `label(txt,x,y,tamaño,{k,col,bg,rot,font})` · `voteCard('A',palabra,-1,y,k,{s})`.

### Sonido (`sfx`): `[nombre, segundo, ganancia?]`
whoosh impact pop ding coin click metal creak paper riser heart engine ignition pass_by horn ratchet alarm crowd gavel tick
spark; `['amb','taller'|'misterio'|'calido'|'viento']`, `['ritmo',92]`. La voz siempre manda (se atenúan solos).

## Despega (el cohete)
Ejemplo completo: `cohete/episodes/ep01/shots.js`. Chapas: `hud:['DESPEGA',['CAPÍTULO N/30','RÉCORD 45 m']]`.
- `makeRocket(escenario.s, parches)`: mismos parches que la biblia (`spec.rocket.before`, `spec.rocket.after`,
  `[...spec.rocket.after, spec.options.A_patch]`). `.at(x,y,z,escala,giro,inclinación)`, `.flame(0-1.3,t)` (chorro de agua o fuego
  según el motor), `.doblar(0-1)` (aletas), `.H` y `.r` (altura y radio reales en metros), `.hide()`. La botella mide 36 cm:
  junto a personajes usa escala 1,7-2,6; desde el tubo de PVC baja a 1,3 y con aluminio a 1.
  Punta (desde el cap. 2): `.punta(dy,giro,visible)` la separa, la enrosca o la esconde; `.aplastar(true,estirón,ladeo)` = cartulina hecha un acordeón.
  Con ex 1,35 en `plato()` las piezas blancas se queman: usa ex .9. Si mueves las aletas (`b.userData.fins`), devuélvelas a su sitio en los planos siguientes.
- `makePad(escenario.s, cohete, escala)`: rampa según la pieza `pad`; el cohete se apoya en `pd.top`.
- `garaje()` luz `dia` `noche` `desvan` `foco`: banco en el centro (tablero y=0,90, z -1,9…-1,1; personajes detrás en z=-2,15).
- `patio()` `dia` `tarde` `amanecer` `noche`: lanza en (0,0,0.2); huerto de Paco en x 2,6…6,4 (hilera de lechugas libre en x=4,95),
  tapia lateral en x=2,35; Paco asomado: `.at(3.0,.42,-1.3,1.02,-1,-.75)`.
- `club()` mismas horas: rampa en el origen, `.gente.visible=true` (público de espaldas; cámara a z≥8,5).
- `cielo()`: `.alt(h, v)` pone el cielo de esa altura (0 a 100.000 m; `v` crece para que pasen las nubes). Cohete en el origen y
  cámara alrededor. En el espacio mira hacia abajo (cámara y≈1,4, mira y≈0,45) para que se vea la Tierra.
- Rótulos: `altimetro(h, récordAnterior, k)` (escala 1 m → 100 km), `grafica(spec.test.chart, k)`, `fmtAlt(m)`.
- Objetos: `dibujo(g,w)`, `foto(g,w,clásica)`, `baul(g)` (`.open`), `bomba(g)` (`.bomb(0-1)`).
- Desde el cap. 3: `estacion()` (antena gigante de noche y cabina en x=40: `light('fuera'|'cabina',t)`, `.apunta(giro,elev)`, `.ondas(t,k)`), personaje
  `carmenj` (Carmen joven con cascos), `gafas:0-1` en `pose` baja las gafas de Nico, `colador(paco.g)`, `cubo(g,color)`, `brocha(g)`. El parche `color` pinta la
  botella y la punta de plástico enteras (con banda de contraste). Barrido de pintura con `clippingPlanes`: `cohete/episodes/ep03/shots.js`, plano 19.
- El chorro sale hacia abajo desde la tobera: posado en la rampa queda bajo el suelo; se ve en cuanto despega (en el arranque usa `Puffs`).
- Lanzamiento: cuenta atrás con un plano por número, plano a ras de suelo en el «uno», despegue con `Puffs`, subida en `cielo()`
  con el altímetro (la altura en pantalla llega a `test.alt` en la palabra que la dice) y la caída o el paracaídas.

- `cielo()` con la cámara mirando hacia abajo cerca de los 100 km enseña el polo de la textura de la Tierra (líneas en abanico): gírala como en `ep04/shots.js`
  (`radius==60` → `rotation.x=1.25; rotation.z=5.2`). Un cartel transparente (`card` con `alpha`+`glow`) delante de un personaje lo recorta: ponle `material.depthWrite=false`.
- También en español: `python3 tools/align_words.py DIR es` después de `voice` (cap. 4: corregía hasta 0,77 s). Mira además el primer y el último fotograma de cada plano, no solo los de `stills`.

- Desde el cap. 5 (`cohete/episodes/ep05/shots.js`): `arruga(par)` (botella de hoy que se abolla, `.k(0-1)`), `cuerda()`/`ata()` (cohete atado a cuatro estacas), `motor()`,
  tarros de votos, interior de la botella con gente asomada, mano que tapa la cámara y lona. `flame()` se queda encendido al cambiar de plano: apágalo en la función que limpia el escenario.
- Para enseñar PVC, cartón o cualquier material hay que quitar la pintura: `[...spec.rocket.after,{color:null},spec.options.A_patch]`; con `color` los dos tubos salen rojos iguales.
- Desde la tendencia 4 (`tendencias/t04/shots.js`): `peg()` (muñeco de madera torneada con cara, brazos y pose), `rey()`, `soldado()` (`.paso(f)`), `casa()` (`.luz`, `.puerta`), `castillo()`, plaza (`tarde`/`dia`/`noche`), cine,
  planetas que se parten, pueblo submarino, ciudad retrofuturista, torre con telescopio, salón del trono, casas de cartón con puntales y claqueta. Con `doblar()`, los textos propios van con `tx()` y los de `label()` se repiten en `textos`.
- **Tampoco lances `render` con la voz a medias** (1-1: la inglesa se quedó parada 20 min): genera las dos voces primero.
- No lances `stills` mientras se genera la voz JOVEN: juntos agotan la memoria (8 GB) y la voz se queda parada. Si pasa, corta `voice` y repite la orden: sigue donde estaba.

- Desde el cap. 6 (`cohete/episodes/ep06/shots.js`): `bolsa()`/`conBolsa(cohete)` (la bolsita naranja de la abuela, `.abre(0-1)`), `para()` (paracaídas), `camara()` (`.led`), `tiende(t,golpe)`
  (tendedero con sábanas que se deforman), balanza de votos, cinta métrica, `trizas`, campanario y árbol para comparar alturas, `barras()` (gráfica a escala real: `grafica()` es logarítmica y
  redondea 50,5 a 51) y `conRecord()` (la chapa del récord cambia en el momento en que se bate).
- Si la descarga del modelo de voz da error 429 de Hugging Face, espera 4-5 minutos y repite `hf download`: solo baja lo que falta.

- Desde el cap. 7 (`cohete/episodes/ep07/shots.js`): `corta(u)` + `recorta()` (línea vertical que barre la pantalla: a cada lado, un cohete distinto con el mismo encuadre), señales de carretera del cielo,
  cinta transportadora de piezas, votos en paracaídas, jamba con las marcas de altura, `viento()`/`rayas()`, herramientas de Paco (`sierra`, `martillo`, `escuadra`, `cepillo`), rampa dibujada con luz, ruleta A/B
  y móvil con vídeo animado (`video(t,d)`). Paco en la tapia sale a contraluz: créalo con `em` .36. Las tarjetas con `alpha` delante de personajes, siempre con `depthWrite=false`. Un `capY:1600` deja libre la base del cohete.

- Desde el cap. 8 (`cohete/episodes/ep08/shots.js`): niños del barrio en `people.js` (`nina`, `nina2`, `nino1`, `nino2`, `nino3`; escala .6-.75) y `hand:'movil'` (móvil visto por detrás, para grabar).
  También: peana giratoria con panel de dos caras, comentarios que chocan con el cohete, anillo de meta, `plm`/`plw` (pilas de votos con el número encima, colocado con `project(cam)`),
  Nico ondeando como una bandera, `visor()` (vídeo grabado con el móvil), pared de móviles con contador, piruletas y bastones, banderas a cuadros (`.onda(t)`), un cohete con dos dibujos separados por
  un plano horizontal y `manga()` (manga de viento). `calle()`: la acera está a y=.16 para z<-3,7. Si un personaje sujeta un papel, que le quede por debajo de la barbilla.

- Desde el cap. 9 (`cohete/episodes/ep09/shots.js`): `bombi()` (bombilla que se balancea y se apaga), `ojo` (ojo de buey pegado a la cámara), `mano(par,piel,manga,ind)` (mano en 3D; `ind` = solo el índice), `pulsa()` (pulsador gigante,
  `.pon(0-1)`), compuerta en el tubo con la foto dentro, vendaval (`par` paraguas, `lec` lechugas, `cal` calzoncillos), bandera que barre la pantalla, carrera de cochecitos-voto, nube que sopla (`nub`, `cara`), cámara que gira con el cohete,
  `lis` (listón de salto de altura para comparar con el récord), `ven` (ventilador), plumas y puerta con una sombra tras el cristal. `cola(r,x,y,z,escala,giro,-1.1)` enseña la cola para contar aletas: con giro `Math.PI` se ven las tres y con
  `Math.PI*13/12` las cuatro; en esos planos baja `Q.light('',t,.65)` o los cuadros blancos se queman.

- Desde el cap. 28 (`episodes/ep28/shots.js`): `RAYA` (`car.js`) son los puntos de la raya del sabotaje, por si hay que seguirla con una luz o una herramienta; se pinta sola con `scratch:true`
  (así está el coche si gana DEJAR). También: `corte(coche,x,lado)` (raya que se abre o se borra a lo largo del coche), `puerta()` (una puerta suelta recortada del coche), escenario
  giratorio, cinta transportadora, `gemelo()`, corcho de detective, calendario, torre de billetes, paletas de puja, `pistola()` de pintura y dormitorio visto desde arriba.
- `fl` por encima de .15 deja la imagen entera en blanco un instante; los carteles (`card`) bajo un foco se queman: ponles `em:0` y baja la luz del escenario.

- Desde el cap. 29 (`episodes/ep29/shots.js`): `lona(par)` (seda dorada con la forma del coche: `.en(x,y,z,giro,escala)`, `.tira(0-1,t)` la arranca de un tirón), `focos()`/`foU` (focos de escenario, `.k(0-1)`),
  `telon()` (cortinas), butacas y paleta «TU VOTO», mazo que cae sobre la cámara, urna de cristal, reloj gigante, `mano` que se abre (`mano.d`, `mano.p`), etiquetas de precio y aros de luz que transforman el coche.
  El rótulo SUBASTA choca con las tarjetas a y≈450: `rot.visible=false`. Con `fl` mayor de .045 la imagen se vela.

- Desde el cap. 30 (`episodes/ep30/shots.js`, final de Tunealo): `Z` (sala de subasta con tres filas de palcos y `publico(t,f)`), `termo(par)` (termómetro de dinero gigante: `.pon(0-1)`), `telon` que cruza la
  tarima y cambia el coche, `lamp` (parrilla de focos que se encienden uno a uno), `pal()`/`puja()`/`agarra()` (paletas de puja en la mano), `mangoM` y `bloq` (mazo y bloque), `sal` (salpicadero con cuentavueltas y llave que gira),
  nota del abuelo, `pape()`/`llueve()` (confeti de papel), fila de coches de la evolución y Leo asomado a la ventanilla (personaje recortado con `clippingPlanes`). Con el público de espaldas, baja `U.heads.position.y` a -.42 para no tapar el coche.

## Reglas de dirección
1. **Un plano nuevo cada 2-5 s, 16-22 por episodio.** Alterna tamaños: detalle, primer plano, plano medio, general.
2. **Se ve lo que se cuenta, en la palabra en que se cuenta.** Nada de «coche de fondo mientras habla la voz».
3. **El primer plano se mueve desde el fotograma 1.** En las series (Tunealo y Despega) enseña siempre qué era y qué es ahora, para que se entienda sin haber
   visto nada (avisos de `OPERACION_DIARIA.md` y `OPERACION_COHETE.md`); en los demás vídeos es la acción más rara del día.
4. Cada plano tiene un movimiento de cámara con intención y algo que pasa (gesto, luz, objeto).
5. Al menos dos puntos de vista inesperados por episodio (desde dentro de un objeto, a ras de suelo, reflejo, cenital…).
6. El cambio de pieza (`before` → `after`) es el momento estrella: primer plano, destello, `impact` y su rótulo.
7. Actuación: la expresión cambia en la palabra clave; mirada hacia lo que importa; nadie quieto mirando a la nada.
8. A/B: un plano para cada opción con su coche real y luego los dos juntos con las tarjetas.
9. Zonas seguras: cabecera en y≈215; subtítulos en y≈1500 (caras y objetos clave entre y=300 y y=1350); nada en x>1000 ni y>1600.

## Qué mirar en la revisión
Personaje cortado por el borde o tapado, objeto atravesando otro, imagen quemada (baja `ex` o la luz) o demasiado oscura,
subtítulo sobre una cara, rótulo sobre un objeto clave, texto en espejo, coche equivocado, plano que no cuenta su frase.
