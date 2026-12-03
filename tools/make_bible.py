"""Generates bible.json (season 1). Edit here, run once, commit the result."""
import json
PR = [150, 152, 150]
RED, BLACK = [222, 56, 43], [38, 40, 46]
paint_col = lambda c: dict(finish="gloss", body=c, front_door=c, rear_door=c, rust=False, dents=False)

def V(es, en, patches, leo=0, zoom="whole", part_es="", part_en=""):
    return dict(es=es, en=en, patches=patches, leo=leo, zoom=zoom, part_es=part_es, part_en=part_en)

SETS = {
    "paint": V(["ROJO", "NEGRO"], ["RED", "BLACK"], [paint_col(RED), paint_col(BLACK)], 0, "whole", "color", "colour"),
    "rims": V(["CROMO", "NEGRAS"], ["CHROME", "BLACK"],
              [dict(rims="chrome", hubcap_missing=False), dict(rims="black", hubcap_missing=False)], 0, "wheel", "llantas", "rims"),
}
D = {}
def day(n, es, en, vote=None, chars=("leo",), twist_patch=None, branch=None):
    D[n] = dict(day=n, twist_es=es, twist_en=en, vote=vote, chars=list(chars), twist_patch=twist_patch or {}, branch=branch)

day(1, "Leo recibe el coche y la nota del abuelo: «vale mucho más de lo que parece».",
    "Leo gets the car and Grandpa's note: 'worth much more than it looks'.",
    V(["PINTURA", "LLANTAS"], ["PAINT", "RIMS"],
      [dict(finish="primer", body=PR, front_door=PR, rear_door=PR, rust=False, dents=False),
       dict(rims="steel", hubcap_missing=False)], 0, "whole", "por dónde empezar", "where to start"), ("leo", "abuelo"))
day(2, "La zona elegida queda a medias: imprimación gris o llantas limpias pero sin brillo.",
    "The chosen area is half done: grey primer, or clean rims with no shine.", branch=dict(on=1, A="paint", B="rims"))
day(3, "Al limpiar el interior, bajo el asiento aparece una llave antigua con el número 7.",
    "Cleaning the inside, Leo finds an old key with the number 7 under the seat.", branch=dict(on=1, A="rims", B="paint"))
day(4, "El faro colgante se cae en mitad de la calle.", "The hanging headlight falls off in the middle of the street.",
    V(["REDONDOS", "LED"], ["ROUND", "LED"], [dict(headlight="round"), dict(headlight="led")], 0, "front", "faros", "headlights"))
day(5, "Aparece Bruno, de Bruno Motors: se ríe del coche y anuncia que también irá a la subasta.",
    "Bruno from Bruno Motors shows up, laughs at the car and says he is entering the auction too.",
    V(["TINTADOS", "CLAROS"], ["TINTED", "CLEAR"], [dict(glass="tinted"), dict(glass="clear")], 0, "glass", "cristales", "windows"),
    ("leo", "bruno"))
day(6, "Bruno ofrece 300 $ por el coche. Leo dice que no.", "Bruno offers $300 for the car. Leo says no.",
    V(["DEPORTIVO", "CLÁSICO"], ["SPORTY", "CLASSIC"], [dict(bumper="sporty"), dict(bumper="classic")], 0, "whole", "parachoques", "bumpers"),
    ("leo", "bruno"))
day(7, "En la placa del chasis hay un número de serie raro: P-03.", "The chassis plate has a strange serial number: P-03.",
    V(["GRANDE", "PEQUEÑO"], ["BIG", "SMALL"], [dict(spoiler="big"), dict(spoiler="small")], 1, "rear", "alerón", "spoiler"))
day(8, "Leo busca «P-03» en internet y no encuentra nada.", "Leo searches 'P-03' online and finds nothing.",
    V(["FRANJAS", "LLAMAS"], ["STRIPES", "FLAMES"], [dict(decal="stripes"), dict(decal="flames")], 0, "whole", "vinilos", "decals"))
day(9, "El escape explota en una nube negra: hay que cambiarlo.", "The exhaust explodes in a black cloud: it has to go.",
    V(["DOBLE", "SIMPLE"], ["DOUBLE", "SINGLE"], [dict(exhaust="double", smoke=False), dict(exhaust="single", smoke=False)],
      0, "rear", "escape", "exhaust"))
day(10, "A mitad de camino, un tasador dice que el coche vale 2.000 $.", "Halfway there, an appraiser says the car is worth $2,000.",
    V(["BAJO", "ALTO"], ["LOW", "HIGH"], [dict(stance="low"), dict(stance="high")], 0, "whole", "suspensión", "suspension"))
day(11, "Aparece una foto del abuelo en el rally de 1979, junto a este coche con el dorsal 7.",
    "A photo turns up: Grandpa at the 1979 rally, next to this very car with the number 7.",
    V(["AZUL", "ROSA"], ["BLUE", "PINK"], [dict(neon="blue"), dict(neon="pink")], 0, "underside", "neón", "neon"), ("leo", "abuelo"))
day(12, "Bruno manda una inspección al taller para intentar cerrarlo antes de tiempo.",
    "Bruno sends an inspector to the garage to try to shut it down early.",
    V(["CUERO", "TELA"], ["LEATHER", "FABRIC"], [dict(seats="leather"), dict(seats="fabric")], 0, "glass", "asientos", "seats"),
    ("leo", "bruno"))
day(13, "Primera prueba por la calle: la gente se para a grabarlo.", "First test drive: people stop to film it.",
    V(["TOMA", "LISO"], ["SCOOP", "PLAIN"], [dict(scoop=True), dict(scoop=False)], 0, "front", "capó", "hood"))
day(14, "Goteras en el taller, justo encima del coche.", "The garage roof leaks right above the car.",
    V(["CROMO", "NEGROS"], ["CHROME", "BLACK"], [dict(mirrors="chrome"), dict(mirrors="black")], 1, "door", "retrovisores", "mirrors"))
day(15, "Marta, la subastadora, viene a inscribir el coche.", "Marta, the auctioneer, comes to register the car.",
    V(["LEO", "RAMÓN"], ["LEO", "RAMON"], [dict(plate="LEO"), dict(plate="RAMON")], 1, "rear", "matrícula", "number plate"),
    ("leo", "marta"))
day(16, "Bruno sube su oferta a 3.000 $.", "Bruno raises his offer to $3,000.",
    V(["NEGRO", "IGUAL"], ["BLACK", "MATCH"], [dict(roof="black"), dict(roof="body")], 0, "roof", "techo", "roof"), ("leo", "bruno"))
day(17, "La llave del 7 no abre ninguna cerradura del coche.", "The number 7 key doesn't open any lock on the car.",
    V(["NÚMERO", "LIMPIO"], ["NUMBER", "CLEAN"], [dict(number=True), dict(number=False)], 0, "door", "dorsal", "racing number"))
day(18, "Detrás de una estantería del taller aparece una taquilla con el número 7.",
    "Behind a shelf in the garage, Leo finds a locker with the number 7.",
    V(["MATE", "BRILLO"], ["MATTE", "GLOSS"], [dict(finish="matte"), dict(finish="gloss")], 1, "whole", "acabado", "finish"))
day(19, "Un fan del rally reconoce el coche por la calle.", "A rally fan recognises the car in the street.",
    V(["ROJAS", "AMARILLAS"], ["RED", "YELLOW"], [dict(calipers="red"), dict(calipers="yellow")], 0, "wheel", "pinzas de freno", "brake calipers"))
day(20, "La llave abre la taquilla: dentro hay un libro de registro y una carta del abuelo.",
    "The key opens the locker: inside are a logbook and a letter from Grandpa.",
    V(["AMARILLOS", "BLANCOS"], ["YELLOW", "WHITE"], [dict(fog="yellow"), dict(fog="white")], 0, "front", "antinieblas", "fog lights"),
    ("leo", "abuelo"))
day(21, "La carta lo revela: es «La Flecha», el prototipo P-03 que ganó el rally de 1979.",
    "The letter reveals it: this is 'The Arrow', prototype P-03, winner of the 1979 rally.",
    V(["BACA", "NADA"], ["RACK", "NONE"], [dict(rack=True), dict(rack=False)], 1, "roof", "baca", "roof rack"), ("leo", "abuelo"))
day(22, "Bruno ve los vídeos y descubre el secreto.", "Bruno watches the videos and finds out the secret.",
    V(["ANCHAS", "FINAS"], ["WIDE", "SLIM"], [dict(tires="wide"), dict(tires="slim")], 0, "wheel", "neumáticos", "tyres"), ("leo", "bruno"))
day(23, "Bajo una lona del taller aparece el motor original del prototipo.",
    "Under a tarp in the garage, Leo finds the prototype's original engine.",
    V(["PANAL", "BARRAS"], ["MESH", "BARS"], [dict(grille="mesh"), dict(grille="bars")], 0, "front", "parrilla", "grille"))
day(24, "Decisión clave: montar el motor original o uno moderno.", "Big decision: fit the original engine or a modern one.",
    V(["ORIGINAL", "V8"], ["ORIGINAL", "V8"], [dict(engine="original"), dict(engine="v8")], 0, "front", "motor", "engine"))
day(25, "El motor arranca y suena como en 1979.", "The engine starts and sounds like 1979.",
    V(["FLECHA", "RAYO"], ["ARROW", "BOLT"], [dict(emblem="arrow"), dict(emblem="bolt")], 0, "door", "emblema", "emblem"))
day(26, "Un periodista pide hacer un reportaje sobre el coche.", "A journalist asks to do a story on the car.",
    V(["PERSIANA", "LIMPIO"], ["LOUVERS", "CLEAN"], [dict(louvers=True), dict(louvers=False)], 1, "rear", "luna trasera", "rear window"))
day(27, "Sesión de fotos para el catálogo de la subasta.", "Photo shoot for the auction catalogue.",
    V(["FALDONES", "NADA"], ["SKIRTS", "NONE"], [dict(skirts=True), dict(skirts=False)], 0, "side", "faldones", "side skirts"))
day(28, "Sabotaje: alguien raya la puerta durante la noche.", "Sabotage: someone scratches the door overnight.",
    V(["ARREGLAR", "DEJAR"], ["FIX", "KEEP"], [dict(scratch=False), dict(scratch=True)], 0, "door", "arañazo", "scratch"),
    ("leo", "bruno"), twist_patch=dict(scratch=True))
day(29, "La víspera de la subasta, Bruno presume de su deportivo.", "On the eve of the auction, Bruno shows off his sports car.",
    V(["LONA", "FOCOS"], ["COVER", "LIGHTS"], [dict(reveal="cover"), dict(reveal="lights")], 1, "whole", "presentación", "reveal"),
    ("leo", "bruno"))
day(30, "Subasta en directo: Marta abre la puja y la audiencia puja en comentarios.",
    "Live auction: Marta opens the bidding and the audience bids in the comments.", None, ("leo", "marta", "bruno"))

bible = dict(season=1, title=dict(es="CHATARRA", en="JUNKER"), series_name=dict(es="Tunealo", en="Junker"),
             goal_usd=10000, publish_time="18:00", timezone="Europe/Madrid", vote_close="17:00",
             no_votes_rule="leo", sets=SETS, days=[D[k] for k in sorted(D)])
json.dump(bible, open("bible.json", "w"), ensure_ascii=False, indent=1)
print("bible.json", len(bible["days"]), "days")
