import io
import json
import os
import shutil
import subprocess
import threading
import wave

import numpy as np
import onnxruntime
from piper import PiperConfig, PiperVoice

MODEL_PATH = "piper-voices/en_US-ryan-medium.onnx"
CONFIG_PATH = "piper-voices/en_US-ryan-medium.onnx.json"

_voice = None
_speak_lock = threading.Lock()


def tts_init():
    global _voice
    if not os.path.isfile(MODEL_PATH):
        raise FileNotFoundError(f"Piper model not found: {MODEL_PATH}")

    # PiperVoice.load() doesn't expose onnxruntime session options. Building
    # the session ourselves with a 1-thread pool loads ~30% faster on this
    # Pi (avoids thread-pool setup/contention overhead during the graph
    # optimization onnxruntime does at load time); synthesis speed is
    # unaffected for the short phrases this app speaks.
    with open(CONFIG_PATH, "r", encoding="utf-8") as config_file:
        config_dict = json.load(config_file)
    sess_options = onnxruntime.SessionOptions()
    sess_options.intra_op_num_threads = 1
    sess_options.inter_op_num_threads = 1
    session = onnxruntime.InferenceSession(
        MODEL_PATH, sess_options=sess_options, providers=["CPUExecutionProvider"]
    )
    _voice = PiperVoice(session=session, config=PiperConfig.from_dict(config_dict))

    # Fire-and-forget so the announcement's synthesis+playback time doesn't
    # delay the rest of startup.
    threading.Thread(target=speak, args=("tts online",), daemon=True).start()


def speak(sentence: str):
    if _voice is None:
        raise RuntimeError("TTS not initialized")
    sentence = (sentence or "").strip()
    if not sentence:
        return
    chunks = []
    sample_rate = None
    for chunk in _voice.synthesize(sentence):
        chunks.append(chunk.audio_int16_array)
        sample_rate = chunk.sample_rate
    if not chunks:
        return
    audio = np.concatenate(chunks).astype(np.float32)
    target_rate = 48000
    if sample_rate != target_rate:
        new_len = int(len(audio) * target_rate / sample_rate)
        indices = np.linspace(0, len(audio) - 1, new_len)
        audio = np.interp(indices, np.arange(len(audio)), audio)
    audio = np.clip(audio, -32768, 32767).astype(np.int16)

    wav_buf = io.BytesIO()
    with wave.open(wav_buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(target_rate)
        wav_file.writeframes(audio.tobytes())
    wav_bytes = wav_buf.getvalue()

    with _speak_lock:
        if shutil.which("pw-play"):
            subprocess.run(
                ["pw-play", "--media-role=Speech", "-"],
                input=wav_bytes,
                check=False,
            )
        else:
            result = subprocess.run(["aplay", "-q", "-"], input=wav_bytes, capture_output=True)
            if result.returncode != 0:
                subprocess.run(["aplay", "-q", "-D", "plughw:2,0", "-"], input=wav_bytes, check=False)

