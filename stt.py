import os
import threading
import time

import numpy as np
import sherpa_onnx
import sounddevice as sd
from tts import speak

MODEL_DIRS = [
    "sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06",
    "sherpa-onnx-streaming-zipformer-en-20M-2023-02-17",
]


def _pick_model_dir():
    for d in MODEL_DIRS:
        if os.path.isdir(d) and os.path.isfile(os.path.join(d, "tokens.txt")):
            return d
    return MODEL_DIRS[0]


def _find_model_file(model_dir, *patterns):
    for pattern in patterns:
        path = os.path.join(model_dir, pattern)
        if os.path.isfile(path):
            return path
    for name in sorted(os.listdir(model_dir)):
        lower = name.lower()
        if all(p in lower for p in patterns):
            return os.path.join(model_dir, name)
    raise FileNotFoundError(f"Missing model file in {model_dir} matching {patterns}")


class STTHandler:
    def __init__(self, text_callback, partial_callback=None):
        self.text_callback = text_callback
        self.partial_callback = partial_callback
        model_dir = _pick_model_dir()

        def pick(role):
            files = sorted(os.listdir(model_dir))
            # Prefer int8, then plain onnx
            for want_int8 in (True, False):
                for name in files:
                    lower = name.lower()
                    if role in lower and lower.endswith('.onnx'):
                        if want_int8 == ('int8' in lower):
                            return os.path.join(model_dir, name)
            raise FileNotFoundError(f"Missing {role} onnx in {model_dir}")

        encoder = pick("encoder")
        decoder = pick("decoder")
        joiner = pick("joiner")
        tokens = os.path.join(model_dir, "tokens.txt")
        print(f'Loading STT model: {model_dir}')
        _t0 = time.monotonic()
        self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=tokens,
            encoder=encoder,
            decoder=decoder,
            joiner=joiner,
            num_threads=2,
            sample_rate=16000,
            feature_dim=80,
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=1.2,
            rule2_min_trailing_silence=0.4,
            rule3_min_utterance_length=20.0,
            decoding_method="greedy_search",
            provider="cpu",
        )
        print(f'STT model loaded in {time.monotonic() - _t0:.1f}s')
        self.agc_gain = 1.0
        self.agc_target_rms = 0.05
        self.agc_max_gain = 10.0
        self.agc_min_rms = 0.001
        self.stream = sd.InputStream(
            samplerate=16000,
            blocksize=4000,
            dtype='float32',
            channels=1,
        )
        self.stream.start()

    def _apply_agc(self, samples: np.ndarray) -> np.ndarray:
        rms = float(np.sqrt(np.mean(np.square(samples), dtype=np.float32)))
        if rms > self.agc_min_rms:
            desired_gain = self.agc_target_rms / (rms + 1e-6)
            desired_gain = min(self.agc_max_gain, max(0.25, desired_gain))
            self.agc_gain = (0.9 * self.agc_gain) + (0.1 * desired_gain)
        samples = samples * self.agc_gain
        return np.clip(samples, -1.0, 1.0).astype(np.float32)

    def get_text(self):
        rec_stream = self.recognizer.create_stream()
        last_partial = ""
        while True:
            data, _ = self.stream.read(4000)
            samples = self._apply_agc(data.reshape(-1).astype(np.float32))

            rec_stream.accept_waveform(16000, samples)
            while self.recognizer.is_ready(rec_stream):
                self.recognizer.decode_stream(rec_stream)

            text = self.recognizer.get_result(rec_stream).strip()
            if text and text != last_partial:
                last_partial = text
                if self.partial_callback is not None:
                    self.partial_callback(text)

            if self.recognizer.is_endpoint(rec_stream):
                text = self.recognizer.get_result(rec_stream).strip().lower()
                self.recognizer.reset(rec_stream)
                last_partial = ""
                if not text:
                    continue
                print(f'Transcribed: {text}')
                threading.Thread(target=self.text_callback, args=(text,), daemon=True).start()


def stt_init(callback, partial_callback=None) -> STTHandler:
    handler = STTHandler(callback, partial_callback)
    # Fire-and-forget so the announcement doesn't delay the rest of startup.
    threading.Thread(target=speak, args=('STT online',), daemon=True).start()
    return handler

