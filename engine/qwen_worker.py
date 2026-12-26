"""Proceso aparte de engine/tts.py con Qwen3-TTS (Apache 2.0, local, gratis). Lee JSON por stdin: {"text","lang","seed","out"}; responde {"ok"|"error"}."""
import json, os, sys, torch
real = os.fdopen(os.dup(1), "w"); os.dup2(2, 1)   # las librerías escriben en stdout: lo mandamos a stderr
torch.set_num_threads(os.cpu_count() or 2)
import soundfile as sf
from qwen_tts import Qwen3TTSModel
model, ref = sys.argv[1], sys.argv[2]
m = Qwen3TTSModel.from_pretrained(model, dtype=torch.bfloat16, device_map="cpu", attn_implementation="sdpa")
pr = m.create_voice_clone_prompt(ref_audio=ref + ".flac", ref_text=open(ref + ".txt", encoding="utf-8").read().strip())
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
