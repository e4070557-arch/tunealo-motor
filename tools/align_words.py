"""Ajusta los tiempos de las palabras (timing_LANG.json) a las pausas reales de la voz, para que cortes y rótulos caigan
en su palabra. engine/episode.py los reparte por longitud y dentro de una frase pueden irse 0,3 s.
usage: python3 tools/align_words.py VIDEO_DIR LANG   # después de `voice` y antes de `stills`"""
import json, os, re, subprocess, sys
D, L = sys.argv[1:3]; p = os.path.join(D, f"timing_{L}.json"); t = json.load(open(p, encoding="utf-8")); o = 0; worst = 0
for s, e, txt in t["phrases"]:
    ws = txt.split(); n = len(ws)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(s), "-t", str(e - s), "-i", os.path.join(D, f"audio_{L}.mp3"), "-af", "silencedetect=noise=-32dB:d=0.09", "-f", "null", "-"], capture_output=True, text=True).stderr
    v = [float(x) + s for x in re.findall(r"silence_(?:start|end): ([\d.]+)", r)]; sil = [x for x in zip(v[::2], v[1::2]) if x[0] > s + .1 and x[1] < e - .1]
    wt = [len(re.sub(r"\W", "", w)) + 2 for w in ws]; cuts = [(0, s, s)]
    pu = [(i + 1, s + (e - s) * sum(wt[:i + 1]) / sum(wt)) for i in range(n - 1) if re.search(r"[.,:;!?…]$", ws[i])]

    def best(i, j):  # empareja signos de puntuación y pausas en orden: cuantas más parejas mejor, y la suma de distancias mínima
        if i == len(pu) or j == len(sil): return (0, 0, [])
        c = [best(i + 1, j), best(i, j + 1)]; d = abs(sil[j][0] - pu[i][1])
        if d < .6: k = best(i + 1, j + 1); c.append((k[0] - 1, k[1] + d, [(pu[i][0], *sil[j])] + k[2]))
        return min(c, key=lambda x: x[:2])
    cuts += best(0, 0)[2]
    cuts.append((n, e, e))
    for (a, _, st), (b, en, _) in zip(cuts, cuts[1:]):
        x = st
        for j in range(a, b):
            d = (en - st) * wt[j] / sum(wt[a:b]); worst = max(worst, abs(t["words"][o + j][1] - x)); t["words"][o + j][1:] = [round(x, 3), round(x + d, 3)]; x += d
    o += n
json.dump(t, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(f"palabras ajustadas; mayor corrección {worst:.2f} s")
