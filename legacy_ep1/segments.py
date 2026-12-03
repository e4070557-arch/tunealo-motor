"""Turn silencedetect output into speech tramos and assign the script words to each tramo.
usage: python3 segments.py silences.txt words_module duration > ph_xx.py"""
import re, sys, importlib
sil = [float(x) for x in re.findall(r'[0-9.]+', open(sys.argv[1]).read())]
words = importlib.import_module(sys.argv[2]).W
dur = float(sys.argv[3])
pairs = list(zip(sil[0::2], sil[1::2]))
tramos, cur = [], 0.0
for s, e in pairs:
    if s > cur:
        tramos.append((cur, s))
    cur = e
tramos.append((cur, dur))
def dist(w, tr):
    a, b = tr
    m = (w[1] + min(w[2], w[1] + 0.3)) / 2
    return 0 if a <= m <= b else min(abs(m - a), abs(m - b))
groups = {i: [] for i in range(len(tramos))}
for w in words:
    groups[min(range(len(tramos)), key=lambda i: dist(w, tramos[i]))].append(w)
out = []
for i, (a, b) in enumerate(tramos):
    ws = groups[i]
    if ws:
        out.append((round(max(a, ws[0][1] - 0.02), 2), round(min(b, ws[-1][2]), 2), ' '.join(w[0] for w in ws)))
assert sum(len(t[2].split()) for t in out) == len(words), 'words lost'
print('PH = [')
for p in out:
    print(f'    {p!r},')
print(']')
