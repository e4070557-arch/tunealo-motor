"""Voz de todos los vídeos. Voz por defecto: «M5» de Supertonic 3 (gratis, local, es y en) vía sherpa-onnx.

  from tts import load, SR
  k = load(); audio, sr = k.create(texto, voice="M5", speed=1.0, lang="es")   # float32 mono a SR

- Voces Supertonic: F1-F5 y M1-M5. Las antiguas (em_alex, am_adam…, que siguen en specs viejos) se leen con M5.
  Para usar Kokoro a propósito: voice="kokoro:em_alex".
- Los modelos se descargan solos en models/ la primera vez.
- Cada frase de Supertonic se transcribe con Whisper; si no se entiende bien se repite (hasta 3 tomas) y se queda la mejor.
  Se puede desactivar con TTS_CHECK=0. Si Whisper no se puede descargar, avisa y sigue sin comprobar.
"""
import difflib, os, re, subprocess, sys, tarfile, unicodedata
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
