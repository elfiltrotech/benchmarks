#!/usr/bin/env python3
import json, sys, time, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
size, audio, threads = sys.argv[1], sys.argv[2], int(sys.argv[3])

from faster_whisper import WhisperModel
import numpy as np

t0 = time.perf_counter()
model = WhisperModel(str(ROOT / "models" / f"whisper-{size}"), device="cpu",
                     compute_type="int8", cpu_threads=threads, num_workers=1,
                     local_files_only=True)
load_s = time.perf_counter() - t0

t1 = time.perf_counter()
with wave.open(audio, "rb") as w:
    assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000)
    pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
segments, info = model.transcribe(pcm, language="es", task="transcribe", beam_size=5,
                                  vad_filter=False)
text = "".join(s.text for s in segments).strip()
transcribe_s = time.perf_counter() - t1
print(json.dumps({"text": text, "load_s": load_s, "transcribe_s": transcribe_s}, ensure_ascii=False))
