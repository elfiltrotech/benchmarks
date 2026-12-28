#!/usr/bin/env python3
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
s = json.loads((ROOT/"results/summary.json").read_text())
a = json.loads((ROOT/"audio/ground_truth.json").read_text())["clips"]
names = {"tinyasr":"TinyASR", "whisper-tiny":"Whisper tiny", "whisper-base":"Whisper base", "whisper-small":"Whisper small"}
def n(x,d=2): return f"{x:.{d}f}".replace(".", ",")
def pct(x): return n(x*100,2)+"%"
L=[]
add=L.append

add("""# TinyASR vs. faster-whisper en español

Prueba local realizada el 28 de diciembre de 2026, de 11:40 a 11:42 (EST, America/New_York).

## Proyecto y versiones

El [post de @alvarombt](https://x.com/alvarombt/status/2137294007839396209) del 27 de diciembre de 2026 y [su respuesta con enlaces](https://x.com/alvarombt/status/2137294063183581490) apuntan a:

- Código: https://github.com/dkaraush/tinyasr — crate **0.1.0**, API 10, commit **39021c5372df3d311c9968583c60331e03ab097b**. Licencia GPL-3.0-or-later.
- Pesos: https://huggingface.co/TelegramMessenger/TinyASR — revisión **7a22af6ecb5b28aab96afb92be6b528b079a4d7d**.
- Paquete INT4 **en-es-it-pt**: inglés, español, italiano y portugués. Los 75 idiomas se distribuyen en varios paquetes; no caben todos en 34 MB.
- TinyASR es una biblioteca sin CLI. Se compiló un ejecutable propio mínimo, **scripts/runner**, contra la API oficial de transcripción de archivos.
- Comparación: faster-whisper 1.2.1 / CTranslate2 4.9.5, modelos multilingües de Systran, inferencia **int8** en CPU. Los archivos Whisper descargados se cuantizan a int8 al cargarlos.

Los archivos comprimidos del modelo español y del VAD son idénticos en GitHub y Hugging Face. Los modelos opcionales tinylid y tinypar se descargaron, pero **no se usaron**; difieren entre GitHub y Hugging Face.

## Archivos de modelo

MB = 1.000.000 bytes; MiB = 1.048.576 bytes.
""")
add("| Archivo | Bytes | MB | SHA-256 |\n|---|---:|---:|---|")
t=s["models"]["tinyasr"]
files=t["download_files"]+t["files"]
for m,d in s["models"].items():
 if m!="tinyasr":
  files += [f for f in d["files"] if f["file"].endswith("model.bin")]
for f in files:
 add(f"| {f['file']} | {f['bytes']} | {n(f['mb'])} | {f['sha256']} |")
add("\nHashes completos, incluidos audios y tokenizadores: results/SHA256SUMS.\n")
add("""## Entorno

Debian GNU/Linux 13, kernel 6.12.115 x86_64, VM KVM, Intel Xeon con 8 vCPU (AVX2, AVX-512, AVX-VNNI), 15 GiB de RAM, sin swap. Solo CPU. Rust 1.101.0; el Rust 1.85.1 del sistema no pudo compilar los kernels SIMD. Detalles en results/environment.txt.

## Audios y referencias

Todos los audios finales son WAV PCM de 16 bits, 16 kHz, mono. Total: 77,136 segundos y 182 palabras de referencia. Metadatos y hashes: audio/ground_truth.json.
""")
desc={
"01_clean":"edge-tts 7.4.3, voz es-MX-DaliaNeural, velocidad normal",
"02_human":"Voz humana: Google FLEURS, es_419, dev, archivo 10027710469591428283.wav (CC BY 4.0)",
"03_technical":"edge-tts 7.4.3, voz es-ES-AlvaroNeural, velocidad normal",
"04_clean_noisy":"Audio 01 + lluvia y teclado grabados, SNR 5 dB",
"05_technical_noisy":"Audio 03 + lluvia y teclado grabados, SNR 5 dB",
}
add("| Audio | Duración | Origen | Referencia |\n|---|---:|---|---|")
for c in a:
 add(f"| {c['file']} | {n(c['duration_s'],3)} s | {desc[c['id']]} | {c['reference']} |")
add("""
La muestra humana fue la primera entrada del archivo FLEURS dev con duración de 8 a 16 segundos, elegida antes de ejecutar los modelos. Revisión de FLEURS: 70bb2e84b976b7e960aa89f1c648e09c59f894dd.

El ruido proviene de grabaciones reales de [ESC-50](https://github.com/karolpiczak/ESC-50), commit 33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6: 1-17367-A-10.wav (lluvia) y 1-137-A-32.wav (teclado). Licencia CC BY-NC 3.0. Cada grabación dura 5 segundos y se repitió con ffmpeg. Se mezclaron con igual potencia RMS y luego con la voz mediante ffmpeg amix, a una relación señal/ruido de 5 dB calculada sobre todo el clip, incluidas las pausas.

Los archivos originales se conservan en audio/sources/. Regenerar la síntesis con el servicio online de edge-tts puede producir bytes distintos; por eso la reproducción reutiliza los audios guardados.

## Metodología

- 4 modelos × 5 audios × 3 repeticiones = **60 ejecuciones**, secuenciales, cada una en un proceso nuevo. El orden de los modelos rota entre repeticiones.
- Todos los modelos recibieron exactamente los mismos WAV, idioma fijo **es** y 4 hilos. Sin prompts, hotwords ni sesgo de contexto.
- TinyASR: transcripción de archivo de contexto completo, beam 4 (predeterminado), con su VAD Silero obligatorio.
- faster-whisper: beam 5 y demás valores predeterminados, incluido fallback de temperatura; vad_filter=False.
- Todas las ejecuciones se hicieron dentro de **unshare -Urn**, un espacio de red sin conexión, y con los modos offline de Hugging Face.
- **Tiempo total**: reloj de pared del proceso completo, incluido arranque, carga del modelo y transcripción. Se informa la mediana por audio.
- **Tiempo de transcripción**: medido dentro del proceso después de cargar el modelo; incluye lectura del WAV.
- **RTF** = tiempo de procesamiento / duración del audio. Menor es mejor; 0,025 significa 40 veces más rápido que el tiempo real.
- **RAM pico**: máximo de Maximum resident set size de /usr/bin/time -v entre todas las ejecuciones. Es la memoria del proceso completo, no solo de los pesos.
- **WER**: distancia de edición por palabras / palabras de referencia. Normalización Unicode NFKC, minúsculas, puntuación y símbolos convertidos en espacios. Se conservan las tildes y no se reescriben números.
- El WER principal acumula las **tres repeticiones**, porque algunas salidas de Whisper variaron. En results/summary.json está en **all_runs**; los campos wer, overall y groups conservan el WER de la primera repetición.
- Disco: TinyASR descomprimido + VAD; Whisper incluye pesos, tokenizador, vocabulario y configuración. No incluye binarios ni librerías del entorno.

## Resultados de recursos
""")
add("| Modelo | Descarga MB | Disco en uso MB | RAM pico MiB | Tiempo total s | RTF total | Veces tiempo real | Tiempo transcripción s | RTF transcripción |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for m,d in s["models"].items():
 o=d["overall"]
 add(f"| {names[m]} | {n(d['download_mb'])} | {n(d['disk_mb'])} | {n(o['peak_rss_mib'],1)} | {n(o['wall_s'])} | {n(o['rtf_wall'],4)} | {n(o['realtime_speed_wall'],1)}× | {n(o['transcribe_s'])} | {n(o['rtf_transcribe'],4)} |")
add("\nLos tiempos son la suma de las medianas de los cinco audios.\n\n## WER por audio\n")
add("| Modelo | Cotidiano limpio | Voz humana | Técnico limpio | Cotidiano con ruido | Técnico con ruido | Todos sin ruido | Todos con ruido | Total | CER total |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for m,d in s["models"].items():
 vals=[d["clips"][c["id"]]["all_runs"]["wer"] for c in a]
 ar=d["all_runs"]
 vals += [ar["all_clean"]["wer"],ar["all_noisy"]["wer"],ar["overall"]["wer"],ar["overall"]["cer"]]
 add("| "+names[m]+" | "+" | ".join(pct(v) for v in vals)+" |")
add("\n### Variación entre repeticiones\n\n| Modelo | WER repetición 1 | WER repetición 2 | WER repetición 3 |\n|---|---:|---:|---:|")
for m,d in s["models"].items():
 add("| "+names[m]+" | "+" | ".join(pct(r["wer"]) for r in d["all_runs"]["per_repeat"])+" |")
add("\n## Transcripciones literales (primera repetición)\n")
for c in a:
 add(f"### {c['id']}\n\n**Referencia:** {c['reference']}\n")
 for m,d in s["models"].items():
  add(f"- **{names[m]}:** {d['clips'][c['id']]['transcript']}")
 add("")
add("""Todas las repeticiones están en results/transcripts.md; las salidas JSON, errores estándar y registros de /usr/bin/time -v están en results/raw/.

## Conclusión y limitaciones

En esta muestra, TinyASR fue el modelo más pequeño, más rápido, con menor memoria y con menor WER global. Acertó todo el español cotidiano limpio y la única muestra humana. Falló en varios términos técnicos en inglés y empeoró al combinar esos términos con ruido.

- Muestra muy pequeña: tres textos distintos, cinco audios y una sola grabación humana. No permite generalizar a todo el español.
- La mayoría del audio es sintético. La pronunciación de anglicismos por una voz TTS en español puede perjudicar a todos los modelos.
- El WER penaliza separaciones como «posgre SQL» o «Open Telemetry», aunque se entiendan. Se incluye CER como medida complementaria.
- Solo se comparó con Whisper tiny, base y small. **No se probó Whisper Large v3**, por lo que esta prueba no confirma ni refuta la comparación del post original.
- TinyASR es Rust nativo y faster-whisper usa Python/CTranslate2; la memoria y el arranque incluyen esas diferencias de entorno. En audios cortos, cargar el modelo en cada proceso pesa mucho. Una aplicación que mantenga el modelo cargado será más rápida.
- La RAM pico medida de TinyASR es mayor que los ~40–46 MB anunciados por el proyecto; aquí se mide el proceso completo durante carga e inferencia.
- No se probaron el modo streaming, otros niveles de ruido, otros acentos, un solo hilo ni el sesgo de contexto que TinyASR admite para palabras poco frecuentes.
- TinyASR requiere indicar el idioma o descargar además el detector tinylid. Su licencia es GPL-3.0-or-later, relevante si se integra en una aplicación distribuida.
- VM compartida: los tiempos pueden variar ligeramente entre ejecuciones.

## Reproducir

Requisitos del sistema: Linux, Rust reciente (se usó 1.101.0), gcc, ffmpeg, GNU time, uv y Google Chrome para la gráfica.

~~~bash
cd /workspace/tinyasr-spanish-bench

# Entorno Python
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# Código y compilación
git clone https://github.com/dkaraush/tinyasr tinyasr   # solo si no existe
git -C tinyasr checkout 39021c5372df3d311c9968583c60331e03ab097b
export PATH="$HOME/.cargo/bin:$PATH"
CARGO_TARGET_DIR="$PWD/tinyasr/target" cargo build --release --locked --manifest-path scripts/runner/Cargo.toml
mkdir -p bin
cp tinyasr/target/release/tinyasr-bench-runner bin/

# Pesos (si faltan)
REV=7a22af6ecb5b28aab96afb92be6b528b079a4d7d
for f in en-es-it-pt.tzf silero_vad.onnx; do
  curl -fsSL -o "models/$f.gz" "https://huggingface.co/TelegramMessenger/TinyASR/resolve/$REV/models/$f.gz"
  gzip -dc "models/$f.gz" > "models/$f"
done
.venv/bin/python scripts/download_whisper.py

# Audio, benchmark, métricas, gráfica y este README
.venv/bin/python scripts/prepare_audio.py
bash scripts/run_benchmark.sh
~~~

scripts/prepare_audio.py --regenerate vuelve a descargar o sintetizar las fuentes. Para verificar los archivos originales: sha256sum -c results/SHA256SUMS.

## Gráfica

tinyasr-spanish-chart.png (1600×1000), generada desde tinyasr-spanish-chart.html con Chrome headless mediante scripts/make_chart.py.
""")
(ROOT/"README.generated.md").write_text("\n".join(L))
