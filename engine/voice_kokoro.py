"""Phrase-by-phrase narration with Kokoro (free, local). Known phrase timings -> PH + word times.
usage: python3 voice_kokoro.py script.txt voice lang out_prefix   (writes out_prefix.mp3, ph_xx.py, words_xx.py)"""
import sys, re, numpy as np, soundfile as sf, subprocess, os
from kokoro_onnx import Kokoro
script, voice, lang, prefix, tag = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
lines = [l.strip() for l in open(script, encoding='utf-8') if l.strip()]
k = Kokoro(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kokoro-v1.0.onnx"),
           os.path.join(os.path.dirname(os.path.abspath(__file__)), "voices-v1.0.bin"))
SR = 24000
out, ph, words, t = [], [], [], 0.0
for i, line in enumerate(lines):
    say = re.sub(r'\b([A-ZÁÉÍÓÚÑ]{2,})\b', lambda m: m.group(1).lower(), line)  # avoid spelling CAPS words
    a, sr = k.create(say, voice=voice, speed=1.0, lang=lang)
    assert sr == SR
    # trim leading/trailing near-silence
    env = np.abs(a) > 0.01
    idx = np.where(env)[0]
    a = a[max(0, idx[0] - 240): idx[-1] + 480] if len(idx) else a
    dur = len(a) / SR
    start = t
    out.append(a)
    t += dur
    ph.append((round(start, 3), round(t, 3), line))
    ws = line.split()
    wts = [len(re.sub(r'[^\w]', '', w)) + 2 for w in ws]
    tot = sum(wts)
    acc = start
    for w, wt in zip(ws, wts):
        d = dur * wt / tot
        words.append((w, round(acc, 3), round(acc + d, 3)))
        acc += d
    gap = 0.55 if line.endswith(('…', '.', '?', ':')) else 0.3
    if i < len(lines) - 1:
        out.append(np.zeros(int(gap * SR), dtype=a.dtype))
        t += gap
out.append(np.zeros(int(0.35 * SR), dtype=out[0].dtype))
audio = np.concatenate(out)
sf.write(prefix + ".wav", audio, SR)
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", prefix + ".wav", "-ar", "44100", "-b:a", "192k", prefix + ".mp3"])
with open(f"ph_{tag}.py", "w", encoding="utf-8") as f:
    f.write("PH = [\n" + "".join(f"    {p!r},\n" for p in ph) + "]\n")
with open(f"words_{tag}.py", "w", encoding="utf-8") as f:
    f.write("W = [\n" + "".join(f"    {w!r},\n" for w in words) + "]\n")
print(prefix + ".mp3", round(len(audio) / SR, 2), "s,", len(ph), "phrases,", len(words), "words")
