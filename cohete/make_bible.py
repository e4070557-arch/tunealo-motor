"""Genera cohete/bible.json (temporada 1 de «Despega»). python3 cohete/make_bible.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

RED, WHITE, GOLD, SILVER = [0.86, 0.18, 0.18], [0.95, 0.95, 0.95], [0.86, 0.68, 0.26], [0.80, 0.82, 0.86]


def V(part, a, b, pa, pb, leo=0, zoom=None):
    return dict(part_es=part, es=[a, b], patches=[pa, pb], leo=leo)


TESTS = {1, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30}
EPS = [
    # ep, twist (lo que pasa además de montar la pieza votada), personajes, mundo sugerido para lanzar, voto, extra
    (1, "Nico encuentra en el desván un dibujo que hizo la abuela Carmen de niña: un cohete con su cara. Le promete llevar su foto al espacio en 30 capítulos. Monta el primer cohete con una botella, cartón y cartulina. Primera prueba: cae en el huerto de Paco.",
     ["nico", "carmen", "paco"], V("aletas", "MADERA", "PLÁSTICO", {"fins": "madera"}, {"fins": "plastico"})),
    (2, "Paco aparece con el huerto encharcado y el cohete en la mano. La abuela se ríe; Nico promete lanzar lejos del huerto.",
     ["nico", "paco"], V("punta", "PELOTA", "CONO", {"nose": "pelota"}, {"nose": "plastico"}, leo=1)),
    (3, "La abuela saca su vieja libreta de cuando trabajaba en una estación de antenas que seguía satélites: «la punta y las aletas lo son todo».",
     ["nico", "carmen"], V("color", "ROJO", "BLANCO", {"color": RED}, {"color": WHITE})),
    (4, "Nico mira el récord y hace cuentas: con agua y aire no llegará nunca al espacio. Hace falta otro motor.",
     ["nico", "carmen"], V("motor", "DOBLE", "MODELISMO", {"engine": "agua2"}, {"engine": "modelismo_s"}, leo=1)),
    (5, "El nuevo motor empuja tanto que la botella se arruga. Hace falta un tubo de verdad.",
     ["nico"], V("tubo", "PVC", "CARTÓN", {"body": "pvc"}, {"body": "carton"})),
    (6, "La abuela cose una bolsita con una tela vieja «por si acaso». Nico prepara la segunda prueba seria.",
     ["nico", "carmen"], V("extra", "PARACAÍDAS", "CÁMARA", {"chute": True}, {"camera": True})),
    (7, "Sorpresa: Paco, el vecino gruñón, era carpintero y se ofrece a ayudar… a su manera.",
     ["nico", "paco"], V("rampa", "MADERA", "METAL", {"pad": "madera"}, {"pad": "metal"})),
    (8, "Un vídeo del último lanzamiento se hace viral en el barrio: los niños de la calle ya saben quién es Nico.",
     ["nico", "carmen"], V("dibujo", "RAYAS", "CUADROS", {"pattern": "rayas"}, {"pattern": "cuadros"})),
    (9, "Prueba con mucho viento: el cohete sale torcido y no bate el récord. Nico se queda serio.",
     ["nico", "carmen", "paco"], V("aletas", "TRES", "CUATRO", {"fin_count": 3}, {"fin_count": 4}, leo=1)),
    (10, "Aparece Lola, del club de cohetería: los motores grandes solo se pueden lanzar en el campo del club, con permiso y medidas de seguridad. Les invita.",
     ["nico", "lola"], V("motor", "GRANDE", "DOBLE", {"engine": "modelismo_g"}, {"engine": "doble_g"})),
    (11, "Los vecinos piden que el cohete tenga nombre. Paco propone uno; la abuela otro.",
     ["nico", "carmen", "paco"], V("nombre", "CARMEN", "LUNA", {"name": "CARMEN"}, {"name": "LUNA"})),
    (12, "Primer lanzamiento en el campo del club, con cuenta atrás de verdad y gente mirando.",
     ["nico", "lola", "carmen"], V("mascota", "ASTRONAUTA", "GATO", {"mascot": "astronauta"}, {"mascot": "gato"})),
    (13, "El tubo ha salido chamuscado del último vuelo: para lo que viene hace falta metal o fibra.",
     ["nico", "lola"], V("cuerpo", "ALUMINIO", "CARBONO", {"body": "aluminio", "nose": "aluminio"}, {"body": "carbono", "nose": "aluminio"})),
    (14, "Lola propone un lanzamiento de noche: con luces se puede seguir el cohete en el cielo.",
     ["nico", "lola"], V("luces", "VERDES", "AZULES", {"lights": [0.3, 1.0, 0.45]}, {"lights": [0.3, 0.6, 1.0]})),
    (15, "Lanzamiento nocturno: medio barrio sube al campo con mantas y termos.",
     ["nico", "carmen", "paco", "lola"], V("punta", "AFILADA", "REDONDA", {"nose_shape": "afilada"}, {"nose_shape": "redonda"})),
    (16, "Lola dibuja en la tierra: para pasar de kilómetros hacen falta etapas… o varios motores a la vez.",
     ["nico", "lola"], V("potencia", "ETAPAS", "RACIMO", {"stages": 2}, {"engine": "racimo"})),
    (17, "Ya sube tan alto que lo pierden de vista: hace falta saber dónde cae.",
     ["nico", "lola"], V("antena", "LARGA", "PLATO", {"antenna": "larga"}, {"antenna": "plato"})),
    (18, "Prueba accidentada: el cohete empieza a girar como una peonza y se queda lejos del récord.",
     ["nico", "lola", "paco"], V("aletas", "FLECHA", "RECTAS", {"fin_shape": "flecha", "fins": "aluminio"}, {"fin_shape": "recta", "fins": "aluminio"})),
    (19, "La abuela confiesa que nunca ha visto el cielo desde arriba. Nico decide que el cohete tiene que brillar.",
     ["nico", "carmen"], V("color", "ORO", "PLATA", {"color": GOLD, "pattern": "liso"}, {"color": SILVER, "pattern": "liso"})),
    (20, "Lola consigue, a través del club, un motor de competición de los que solo se usan con permisos especiales.",
     ["nico", "lola"], V("motor", "HÍBRIDO", "SÓLIDO", {"engine": "hibrido"}, {"engine": "solido"})),
    (21, "Arriba el aire roza tanto que calienta la punta: lo notan en el último vuelo.",
     ["nico", "lola", "carmen"], V("escudo", "CORCHO", "CERÁMICA", {"shield": "corcho"}, {"shield": "ceramica"}, leo=1)),
    (22, "Paco construye en el campo del club una torre de lanzamiento enorme, «como las de verdad».",
     ["nico", "paco"], V("torre", "ROJA", "BLANCA", {"pad": "torre_roja"}, {"pad": "torre_blanca"})),
    (23, "Con tanta altura, un poco de viento lo desvía kilómetros. Necesita corregir el rumbo solo.",
     ["nico", "lola"], V("guía", "MÓVILES", "GIROSCOPIO", {"guide": "canards"}, {"guide": "giroscopio"})),
    (24, "Prueba enorme: el cohete se pierde entre las nubes y la antena lo sigue hasta muy arriba.",
     ["nico", "lola", "carmen", "paco"], V("salto", "ETAPA", "MOTOR", {"stages": 3}, {"engine": "hibrido_plus"})),
    (25, "La abuela busca en una caja de zapatos la foto que viajará al espacio.",
     ["nico", "carmen"], V("foto", "COLOR", "CLÁSICA", {"photo": "color"}, {"photo": "clasica"})),
    (26, "Para recuperar la foto, el paracaídas tiene que verse desde muy lejos.",
     ["nico", "carmen"], V("paracaídas", "NARANJA", "RAYAS", {"chute": True, "chute_col": [1.0, 0.5, 0.1]}, {"chute": True, "chute_col": [0.95, 0.95, 0.95]})),
    (27, "Último ensayo antes del gran día. Paco se emociona y no lo quiere reconocer.",
     ["nico", "carmen", "paco", "lola"], V("botón", "ABUELA", "PACO", {"button": "carmen"}, {"button": "paco"})),
    (28, "El club ofrece el motor más potente que ha tenido nunca, pero solo puede elegir uno.",
     ["nico", "lola"], V("motor final", "LÍQUIDO", "HÍBRIDO", {"engine": "liquido"}, {"engine": "hibrido_plus"})),
    (29, "Lo tienen todo. Lola consigue la última etapa que faltaba. Solo queda elegir cuándo despegar.",
     ["nico", "carmen", "paco", "lola"], V("hora", "AMANECER", "NOCHE", {"launch_time": "amanecer"}, {"launch_time": "noche"})),
    (30, "El gran lanzamiento: cuenta atrás, todo el barrio mirando y la foto de la abuela rumbo a los 100 km.",
     ["nico", "carmen", "paco", "lola"], None),
]
MISHAP = {9: "tumble", 18: "spin"}
TWIST_PATCH = {29: {"stages": 3}}


def main():
    days = []
    for ep, tw, chars, vote in EPS:
        d = dict(ep=ep, twist_es=tw, chars=chars, test=ep in TESTS)
        if vote:
            d["vote"] = vote
        if ep in MISHAP:
            d["mishap"] = MISHAP[ep]
        if ep in TWIST_PATCH:
            d["twist_patch"] = TWIST_PATCH[ep]
        days.append(d)
    bible = dict(
        season=1, series={"es": "Despega"}, title={"es": "DESPEGA"},
        premise_es="Nico (19 años) le promete a su abuela Carmen, que de joven trabajó en una estación de antenas que seguía satélites y siempre soñó con el espacio, llevar su foto al espacio —100 km de altura— en 30 capítulos, con un cohete que empieza siendo una botella de manualidades. Cada capítulo la gente vota la siguiente pieza; de vez en cuando hay lanzamiento de prueba y se ve cuántos metros sube.",
        goal_m=100000, season_length=30, publish_time="13:00", timezone="Europe/Madrid", no_votes_rule="nico",
        final_min_m=100600,
        characters=dict(
            nico="Nico, 19 años, inventor manitas, optimista, con gafas protectoras en la frente. Narrador en tercera persona: nunca habla a cámara.",
            carmen="La abuela Carmen, 74 años, pelo blanco, gafas; trabajó en una estación de antenas que seguía satélites. Sabe de cohetes y tiene una libreta llena de apuntes. Sueña con ver la Tierra desde arriba.",
            paco="Paco, el vecino gruñón de bigote y gorra; carpintero jubilado. Se queja de todo pero acaba siendo el mayor fan.",
            lola="Lola, del club de cohetería (desde el cap. 10); casco y chaleco. Los motores grandes solo se lanzan en el campo del club, con permiso y medidas de seguridad."),
        safety_es="Nunca se explica cómo fabricar motores, combustible ni explosivos: los motores se compran o los presta el club, y desde el motor de modelismo grande se lanza solo en el campo del club. No hay heridos, fuego descontrolado ni nada que imitar en casa.",
        days=days)
    json.dump(bible, open(os.path.join(HERE, "bible.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # comprobación: alturas de las pruebas por los dos caminos extremos
    import sys
    sys.path.insert(0, HERE)
    import rocket as RK
    for pick in (0, 1, "leo"):
        patches, rec, line = [], 0, []
        for d in days:
            if d.get("twist_patch"):
                patches.append(d["twist_patch"])
            if d["test"]:
                a = RK.altitude(RK.make_state(patches))
                if d["ep"] == 30:
                    a = max(a, bible["final_min_m"])
                if d.get("mishap"):
                    a *= 0.4
                rec = max(rec, a)
                line.append(f"{d['ep']}:{RK.fmt_alt(a)}")
            if d.get("vote"):
                i = d["vote"]["leo"] if pick == "leo" else pick
                patches.append(d["vote"]["patches"][i])
        print(pick, " ".join(line))


if __name__ == "__main__":
    main()
