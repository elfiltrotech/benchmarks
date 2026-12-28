#!/usr/bin/env python3
"""Prepare fixed Spanish benchmark audio. Reuses saved source files unless --regenerate is passed."""
import asyncio, hashlib, json, subprocess, sys, urllib.request, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "audio"
SRC = AUDIO / "sources"
SRC.mkdir(parents=True, exist_ok=True)
SR = 16000
REGEN = "--regenerate" in sys.argv
ESC_REV = "33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6"
NOISES = [
    ("1-17367-A-10.wav", "rain"),
    ("1-137-A-32.wav", "keyboard_typing"),
]
SNR_DB = 5.0

CLEAN = ("Mañana por la tarde vamos a reunirnos en la biblioteca del barrio. "
         "Recuerda llevar tu cuaderno y una botella de agua, porque después caminaremos hasta el parque. "
         "Si empieza a llover, podemos tomar un café y esperar a que deje de llover.")
TECH = ("Hoy desplegamos la aplicación en Kubernetes y guardamos los datos en PostgreSQL. "
        "Con OpenTelemetry revisamos las métricas, y usamos ripgrep para buscar errores en los registros. "
        "El módulo de WebAssembly funciona sin conexión; antes de instalarlo, verifica el hash SHA-256.")

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def ff(args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)

def load(p):
    with wave.open(str(p), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, SR)
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768

def save(p, x):
    y = np.clip(np.round(x * 32768), -32768, 32767).astype("<i2")
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(y.tobytes())

async def tts(name, text, voice):
    import edge_tts
    p = SRC / f"{name}.mp3"
    if REGEN or not p.exists():
        await edge_tts.Communicate(text, voice, rate="+0%", volume="+0%", pitch="+0Hz").save(str(p))
    return p

def convert(source, dest, loop_seconds=None):
    args = []
    if loop_seconds:
        args += ["-stream_loop", "-1"]
    args += ["-i", source]
    if loop_seconds:
        args += ["-t", f"{loop_seconds:.6f}"]
    args += ["-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", "-map_metadata", "-1",
             "-fflags", "+bitexact", "-flags:a", "+bitexact", dest]
    ff(args)

def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))

async def main():
    if REGEN or not (SRC / "fleurs-original.wav").exists():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_human.py")], check=True)
    human = json.loads((SRC / "fleurs.json").read_text())
    specs = [
        ("01_clean", "clean", CLEAN, "es-MX-DaliaNeural"),
        ("02_human", "human", human["raw_transcription"], None),
        ("03_technical", "technical", TECH, "es-ES-AlvaroNeural"),
    ]
    clips = []
    for name, category, text, voice in specs:
        if voice:
            source = await tts(name, text, voice)
            meta = {"type": "synthetic neural TTS", "engine": "edge-tts (Microsoft Edge online TTS)",
                    "voice": voice, "rate": "+0%", "volume": "+0%", "pitch": "+0Hz"}
        else:
            source = SRC / "fleurs-original.wav"
            meta = {"type": "human speech", **human}
        dest = AUDIO / f"{name}.wav"
        convert(source, dest)
        clips.append({"id": name, "category": category, "file": f"audio/{name}.wav",
                      "reference": text, "source_file": str(source.relative_to(ROOT)),
                      "source_sha256": sha(source), "source": meta})

    noise_sources = []
    for fn, cat in NOISES:
        p = SRC / fn
        url = f"https://raw.githubusercontent.com/karolpiczak/ESC-50/{ESC_REV}/audio/{fn}"
        if REGEN or not p.exists():
            urllib.request.urlretrieve(url, p)
        noise_sources.append({"category": cat, "file": str(p.relative_to(ROOT)), "url": url,
                              "sha256": sha(p), "dataset": "ESC-50", "license": "CC BY-NC 3.0"})

    for base_id, name, category in [
        ("01_clean", "04_clean_noisy", "noisy"),
        ("03_technical", "05_technical_noisy", "technical_noisy"),
    ]:
        base = next(c for c in clips if c["id"] == base_id)
        speech = load(ROOT / base["file"])
        n = len(speech)
        components = []
        for fn, cat in NOISES:
            tmp = SRC / f"{name}-{cat}.wav"
            convert(SRC / fn, tmp, loop_seconds=(n + 1600) / SR)
            z = load(tmp)[:n]
            assert len(z) == n
            components.append(z / rms(z))
            tmp.unlink()
        # Rain and keyboard typing contribute equal RMS power.
        noise = components[0] + components[1]
        noise = noise * (rms(speech) / rms(noise)) / (10 ** (SNR_DB / 20))
        np_speech = SRC / f"{name}-speech.wav"
        np_noise = SRC / f"{name}-noise.wav"
        save(np_speech, speech)
        # Store scaled noise as float WAV to preserve precision.
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le",
                        "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_f32le", str(np_noise)],
                       input=noise.astype("<f4").tobytes(), check=True)
        gain = min(1.0, 0.98 / float(np.max(np.abs(speech + noise))))
        dest = AUDIO / f"{name}.wav"
        ff(["-i", np_speech, "-i", np_noise, "-filter_complex",
            f"[0:a][1:a]amix=inputs=2:duration=first:normalize=0,volume={gain:.8f}[a]",
            "-map", "[a]", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le",
            "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", dest])
        np_speech.unlink(); np_noise.unlink()
        mixed = load(dest)
        actual = 20 * np.log10(rms(speech * gain) / rms(mixed - speech * gain))
        clips.append({"id": name, "category": category, "file": f"audio/{name}.wav",
                      "reference": base["reference"],
                      "source": {"type": "mixed audio", "base_clip": base_id,
                                 "target_snr_db": SNR_DB, "measured_snr_db": round(float(actual), 3),
                                 "snr_definition": "RMS over the entire clip, including pauses",
                                 "gain": gain, "noise": noise_sources,
                                 "noise_mix": "Equal RMS rain and keyboard typing; each 5-second recording looped with ffmpeg."}})

    for c in clips:
        p = ROOT / c["file"]
        x = load(p)
        c.update({"duration_s": round(len(x) / SR, 6), "sample_rate": SR, "channels": 1,
                  "format": "PCM signed 16-bit little-endian WAV", "sha256": sha(p),
                  "peak": round(float(np.max(np.abs(x))), 5)})
        (AUDIO / f"{c['id']}.txt").write_text(c["reference"] + "\n")
    (AUDIO / "ground_truth.json").write_text(json.dumps({"clips": clips}, ensure_ascii=False, indent=2) + "\n")
    for c in clips:
        print(c["id"], c["duration_s"], c["sha256"], c["source"].get("measured_snr_db", ""))

if __name__ == "__main__":
    asyncio.run(main())
