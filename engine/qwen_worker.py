"""Proceso aparte de engine/tts.py con Qwen3-TTS (Apache 2.0, local, gratis). Lee JSON por stdin: {"text","lang","seed","out"}; responde {"ok"|"error"}."""
import json, os, sys, torch
real = os.fdopen(os.dup(1), "w"); os.dup2(2, 1)   # las librerías escriben en stdout: lo mandamos a stderr
torch.set_num_threads(os.cpu_count() or 2)
import soundfile as sf
from qwen_tts import Qwen3TTSModel
model, ref = sys.argv[1], sys.argv[2]
m = Qwen3TTSModel.from_pretrained(model, dtype=torch.bfloat16, device_map="cpu", attn_implementation="sdpa")
pr = m.create_voice_clone_prompt(ref_audio=ref + ".flac", ref_text=open(ref + ".txt", encoding="utf-8").read().strip())
# El paquete vuelve a descodificar toda la referencia (18 s) en cada frase: dejamos solo sus 2 últimos segundos como contexto.
N, KEEP = int(pr[0].ref_code.shape[0]), 25
tk = m.model.speech_tokenizer; decode0 = tk.decode
def decode(items, *a, **k):
    import numpy as np
    w, sr = decode0([{"audio_codes": x["audio_codes"][N - KEEP:]} for x in items], *a, **k)
    return [np.concatenate([np.zeros(round(len(y) / (x["audio_codes"].shape[0] - N + KEEP) * (N - KEEP)), y.dtype), y]) for x, y in zip(items, w)], sr
if N > KEEP: tk.decode = decode
say = lambda d: (real.write(json.dumps(d) + "\n"), real.flush())
say({"ok": "listo"})
for line in sys.stdin:
    q = json.loads(line)
    try:
        torch.manual_seed(q["seed"])
        w, sr = m.generate_voice_clone(text=q["text"], language={"es": "Spanish", "en": "English"}[q["lang"]], voice_clone_prompt=pr,
                                       max_new_tokens=int(60 + len(q["text"]) * 2.2))
        sf.write(q["out"], w[0], sr); say({"ok": q["out"]})
    except Exception as e:
        say({"error": repr(e)})
