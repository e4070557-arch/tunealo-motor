"""Voz de todos los vídeos. Voz por defecto: «M5» de Supertonic 3 (gratis, local, es y en) vía sherpa-onnx.

  from tts import load, SR
  k = load(); audio, sr = k.create(texto, voice="M5", speed=1.0, lang="es")   # float32 mono a SR

- Voces Supertonic: F1-F5 y M1-M5. Las antiguas (em_alex, am_adam…, que siguen en specs viejos) se leen con M5.
  Para usar Kokoro a propósito: voice="kokoro:em_alex".
- «JOVEN»: voz expresiva de Qwen3-TTS (la F que eligió el usuario el 26-12-2026), es y en. Va en un proceso aparte (engine/qwen_worker.py, referencia en
  engine/voces/f_joven.*). La primera vez instala unos 6 GB y descarga 4,3 GB de huggingface.co; tarda unas 7-8 veces lo que dura el audio:
  si `voice` se corta por tiempo, repite la misma orden y sigue por la frase donde iba.
- Los modelos se descargan solos en models/ la primera vez.
- Cada frase de Supertonic se transcribe con Whisper; si no se entiende bien se repite (hasta 3 tomas) y se queda la mejor.
  Se puede desactivar con TTS_CHECK=0. Si Whisper no se puede descargar, avisa y sigue sin comprobar.
"""
import atexit, difflib, json, os, re, subprocess, sys, tarfile, tempfile, unicodedata
import numpy as np

SR = 44100
DEFAULT_VOICE = "M5"
GAIN = 1.23  # +1,8 dB: Supertonic suena más bajo que la voz anterior; así los vídeos mantienen el volumen de siempre
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODELS = os.environ.get("TTS_DIR", os.path.join(ROOT, "models"))
REL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
SUPER = "sherpa-onnx-supertonic-3-tts-int8-2026-05-11"
WHISPER = "sherpa-onnx-whisper-base"
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
QWEN = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
QWEN_VOICES = {"JOVEN": "f_joven"}
QWEN_DIR = os.environ.get("QWEN_DIR", "/home/claude/qwen")
SIDS = {f"{g}{i + 1}": b + i for g, b in (("F", 0), ("M", 5)) for i in range(5)}


def _curl(url, dst):
    subprocess.check_call(["curl", "-fsSL", "--retry", "3", "-o", dst + ".part", url])
    os.replace(dst + ".part", dst)


def _bundle(name, tag, need):
    d = os.path.join(MODELS, name)
    if not os.path.exists(os.path.join(d, need)):
        os.makedirs(MODELS, exist_ok=True)
        tb = os.path.join(MODELS, name + ".tar.bz2")
        _curl(REL + tag + "/" + name + ".tar.bz2", tb)
        with tarfile.open(tb) as t:
            t.extractall(MODELS, filter="data")
        os.remove(tb)
    return d


def _norm(s, lang=None):
    if lang:  # Whisper escribe las cifras; el guion las lleva en letras
        s = s.replace("%", " por ciento" if lang == "es" else " percent")
        try:
            from num2words import num2words
            s = re.sub(r"\d+", lambda m: " " + num2words(int(m.group()), lang=lang) + " ", s)
        except Exception:
            pass
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def _resample(a, sr, to):
    if sr == to:
        return a.astype(np.float32)
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-f", "f32le", "-ar", str(to), "-"], input=a.astype(np.float32).tobytes(), stdout=subprocess.PIPE, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


class TTS:
    def __init__(self):
        self._st = self._kk = None
        self._qw = {}
        self._asr = {}
        self._warned = set()

    def _supertonic(self):
        if self._st is None:
            import sherpa_onnx as so
            d = _bundle(SUPER, "tts-models", "voice.bin")
            p = lambda f: os.path.join(d, f)
            m = so.OfflineTtsModelConfig()
            m.num_threads = 2
            m.supertonic = so.OfflineTtsSupertonicModelConfig(
                p("duration_predictor.int8.onnx"), p("text_encoder.int8.onnx"), p("vector_estimator.int8.onnx"),
                p("vocoder.int8.onnx"), p("tts.json"), p("unicode_indexer.bin"), p("voice.bin"))
            c = so.OfflineTtsConfig()
            c.model = m
            self._st = so.OfflineTts(c)
        return self._st

    def _kokoro(self):
        if self._kk is None:
            from kokoro_onnx import Kokoro
            os.makedirs(MODELS, exist_ok=True)
            fs = [os.path.join(MODELS, f) for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin")]
            for f in fs:
                if not os.path.exists(f):
                    _curl(KOKORO + os.path.basename(f), f)
            self._kk = Kokoro(*fs)
        return self._kk

    def _qwen(self, voice):
        """Arranca (una vez) el proceso de Qwen3-TTS; instala el entorno y el modelo si faltan."""
        if voice not in self._qw:
            py, mod = os.path.join(QWEN_DIR, "venv", "bin", "python"), os.path.join(QWEN_DIR, "base")
            if not os.path.exists(os.path.join(QWEN_DIR, "ok")):
                os.makedirs(QWEN_DIR, exist_ok=True)
                sh = lambda *a: subprocess.check_call(a, stdout=sys.stderr, env={**os.environ, "HF_HUB_DISABLE_XET": "1"})
                if subprocess.call(["which", "uv"], stdout=subprocess.DEVNULL):
                    sh(sys.executable, "-m", "pip", "install", "--break-system-packages", "-q", "uv")
                if not os.path.exists(py):
                    sh("uv", "venv", "-q", "-p", "3.11", os.path.join(QWEN_DIR, "venv"))
                sh("uv", "pip", "install", "-q", "-p", py, "qwen-tts==0.1.1", "soundfile")
                sh(os.path.join(QWEN_DIR, "venv", "bin", "hf"), "download", QWEN, "--local-dir", mod)
                open(os.path.join(QWEN_DIR, "ok"), "w").close()
            here = os.path.dirname(os.path.abspath(__file__))
            log = open(os.path.join(QWEN_DIR, "worker.log"), "w")
            p = subprocess.Popen([py, os.path.join(here, "qwen_worker.py"), mod, os.path.join(here, "voces", QWEN_VOICES[voice])],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True)
            if "ok" not in json.loads(p.stdout.readline() or '{"error": "no arranca"}'):
                raise RuntimeError("Qwen3-TTS no arranca: mira " + log.name)
            atexit.register(p.kill)
            self._qw[voice] = p
        return self._qw[voice]

    def _qwen_take(self, text, voice, lang, take):
        import soundfile as sf
        p = self._qwen(voice)
        out = tempfile.mktemp(suffix=".wav")
        p.stdin.write(json.dumps(dict(text=text, lang=lang, seed=14 + take, out=out)) + "\n"); p.stdin.flush()
        r = json.loads(p.stdout.readline() or '{"error": "el proceso ha muerto"}')
        if "error" in r:
            raise RuntimeError("Qwen3-TTS: " + r["error"])
        a, sr = sf.read(out, dtype="float32"); os.remove(out)
        on = np.where(np.abs(a) > .008)[0]   # quita silencios largos de los extremos
        a = a[max(0, on[0] - sr // 25):on[-1] + sr // 12] if len(on) else a
        rms = float(np.sqrt((a ** 2).mean())) or 1.0
        return _resample(a * min(.085 / rms, .95 / float(np.abs(a).max())), sr, SR)

    def _score(self, a, text, lang):
        """Parecido 0-1 entre lo que se oye y el texto; None si no se puede comprobar."""
        if os.environ.get("TTS_CHECK", "1") == "0":
            return None
        if lang not in self._asr:
            try:
                import sherpa_onnx as so
                d = _bundle(WHISPER, "asr-models", "base-tokens.txt")
                p = lambda f: os.path.join(d, f)
                self._asr[lang] = so.OfflineRecognizer.from_whisper(
                    p("base-encoder.int8.onnx"), p("base-decoder.int8.onnx"), p("base-tokens.txt"), language=lang, num_threads=2)
            except Exception as e:
                print("AVISO: dicción sin comprobar:", e, file=sys.stderr)
                self._asr[lang] = None
        r = self._asr[lang]
        if r is None:
            return None
        s = r.create_stream()
        s.accept_waveform(16000, _resample(np.pad(a, SR // 4), SR, 16000))
        r.decode_stream(s)
        self.heard = s.result.text.strip()
        return difflib.SequenceMatcher(None, _norm(text, lang), _norm(self.heard, lang), autojunk=False).ratio()

    def create(self, text, voice=DEFAULT_VOICE, speed=1.0, lang="es"):
        if voice.startswith("kokoro:"):
            a, sr = self._kokoro().create(text, voice=voice.split(":")[1], speed=speed, lang=lang)
            return _resample(a, sr, SR), SR
        if voice in QWEN_VOICES:
            import hashlib, soundfile as sf
            lang, best = lang.split("-")[0], None
            cd = os.path.join(QWEN_DIR, "cache"); os.makedirs(cd, exist_ok=True)   # frase hecha = guardada: si se corta, repite la orden y sigue
            cf = os.path.join(cd, hashlib.sha1(f"{voice}|{lang}|{text}".encode()).hexdigest() + ".wav")
            if os.path.exists(cf):
                return sf.read(cf, dtype="float32")[0], SR
            for take in range(3):
                a = self._qwen_take(text, voice, lang, take)
                sc = self._score(a, text, lang)
                if best is None or (sc or 0) > best[0]:
                    best = (sc or 0, a, getattr(self, "heard", ""))
                if sc is None or sc >= 0.85:
                    break
            else:
                print(f"REVISAR dicción ({best[0]:.2f}): «{text}» se oye «{best[2]}»", file=sys.stderr)
            a = np.clip(best[1], -0.98, 0.98).astype(np.float32)
            sf.write(cf + ".tmp.wav", a, SR, subtype="PCM_16"); os.replace(cf + ".tmp.wav", cf)
            return a, SR
        if voice not in SIDS:
            if voice not in self._warned:
                print(f"AVISO: voz «{voice}» sustituida por {DEFAULT_VOICE}", file=sys.stderr)
                self._warned.add(voice)
            voice = DEFAULT_VOICE
        import sherpa_onnx as so
        lang = lang.split("-")[0]
        best = None
        for take in range(3):
            g = so.GenerationConfig()
            g.sid, g.num_steps, g.speed, g.extra = SIDS[voice], 16, float(speed), {"lang": lang}
            r = self._supertonic().generate(text, g)
            a = _resample(np.array(r.samples, dtype=np.float32), r.sample_rate, SR)
            if not len(a):
                raise RuntimeError("Supertonic no ha generado audio para: " + text)
            sc = self._score(a, text, lang)
            if best is None or (sc or 0) > best[0]:
                best = (sc or 0, a, getattr(self, "heard", ""))
            if sc is None or sc >= 0.9:
                break
        else:
            print(f"REVISAR dicción ({best[0]:.2f}): «{text}» se oye «{best[2]}»", file=sys.stderr)
        return np.clip(best[1] * GAIN, -0.98, 0.98).astype(np.float32), SR


def load():
    return TTS()
