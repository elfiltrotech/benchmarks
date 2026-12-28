# TinyASR frente a faster-whisper en español

28 de diciembre de 2026, de 11:40 a 11:42, hora de Nueva York · [Filtro Digital](https://x.com/elfiltrotech)

## Resumen

Pasamos 5 audios en español (77,136 s, 182 palabras de referencia) por TinyASR y por tres tamaños de Whisper. TinyASR fue el más pequeño, el más rápido, el que menos RAM pidió y el que menos palabras falló: WER **6,59 %**, frente a 10,62 % de Whisper small, 13,92 % de Whisper base y 22,71 % de Whisper tiny. Ese WER es el porcentaje de palabras que no coinciden con el texto de referencia. El tiempo total de TinyASR fue 1,95 s. El RTF, tiempo de proceso dividido por la duración del audio, quedó en 0,0253: unas 39,6× más rápido que escuchar el audio en tiempo real.

En español cotidiano limpio y en la única muestra humana, TinyASR acertó. Falló varios términos técnicos en inglés, y le fue peor cuando esos términos iban con ruido.

![Gráfica TinyASR](tinyasr-es-chart.png)

![Consola TinyASR](tinyasr-es-terminal.png)

La imagen de consola recrea comandos y salidas reales. No es una captura del escritorio.

## Proyecto y versiones

El [post de @alvarombt](https://x.com/alvarombt/status/2137294007839396209) del 27 de diciembre de 2026 y [su respuesta con enlaces](https://x.com/alvarombt/status/2137294063183581490) apuntan a:

- Código: [dkaraush/tinyasr](https://github.com/dkaraush/tinyasr), crate **0.1.0**, API 10, commit **`39021c5372df3d311c9968583c60331e03ab097b`**. Licencia **GPL-3.0-or-later**.
- Pesos: [TelegramMessenger/TinyASR](https://huggingface.co/TelegramMessenger/TinyASR), revisión **`7a22af6ecb5b28aab96afb92be6b528b079a4d7d`**.
- Paquete INT4 **en-es-it-pt**: inglés, español, italiano y portugués. Los 75 idiomas vienen repartidos en varios paquetes.
- TinyASR es una biblioteca sin CLI. Compilamos un ejecutable mínimo, `scripts/runner`, contra la API oficial de transcripción de archivos.
- Comparación: faster-whisper 1.2.1 / CTranslate2 4.9.5, modelos multilingües de Systran, inferencia **int8** en CPU.

Bajamos los modelos opcionales tinylid y tinypar y **no los usamos**.

## Archivos de modelo

MB = 1.000.000 bytes.

| Archivo | Bytes | MB | SHA-256 |
|---|---:|---:|---|
| models/en-es-it-pt.tzf.gz | 32.201.841 | 32,20 | `7f2dcfcf16abd076769291aff538afa48ae08697c1ec69b90c7b9896f28b2e20` |
| models/silero_vad.onnx.gz | 1.936.861 | 1,94 | `4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13` |
| models/en-es-it-pt.tzf | 36.923.569 | 36,92 | `93d31b5893148bc52012611ad0075fd84d1b51eee5b32bac8fca39fa1c8afdf3` |
| models/silero_vad.onnx | 2.204.103 | 2,20 | `f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31` |
| models/whisper-tiny/model.bin | 75.538.270 | 75,54 | `dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1` |
| models/whisper-base/model.bin | 145.217.532 | 145,22 | `d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9` |
| models/whisper-small/model.bin | 483.546.902 | 483,55 | `3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671` |

Los hashes de audios y tokenizadores están en [`results/SHA256SUMS`](results/SHA256SUMS). No redistribuimos los WAV; esos hashes sirven para comprobarlos si los regeneras o los recuperas.

## Entorno

Debian GNU/Linux 13, kernel 6.12.115 x86_64, Intel Xeon 8 vCPU, 15 GiB de RAM, sin swap, solo CPU. Rust 1.101.0. Python 3.13.5. El detalle está en [`results/environment.txt`](results/environment.txt).

## Audios y referencias

WAV PCM 16 bits, 16 kHz, mono. Metadatos: [`audio/ground_truth.json`](audio/ground_truth.json).

| Audio | Duración | Tipo | Origen |
|---|---:|---|---|
| 01_clean | 15,288 s | sintético | edge-tts 7.4.3, voz es-MX-DaliaNeural |
| 02_human | 8,400 s | real | Google FLEURS, es_419, dev, `10027710469591428283.wav` (CC BY 4.0) |
| 03_technical | 19,080 s | sintético | edge-tts 7.4.3, voz es-ES-AlvaroNeural |
| 04_clean_noisy | 15,288 s | sintético + ruido real | Audio 01 + lluvia y teclado, SNR 5 dB |
| 05_technical_noisy | 19,080 s | sintético + ruido real | Audio 03 + lluvia y teclado, SNR 5 dB |

La muestra humana fue la primera entrada de FLEURS dev que duraba entre 8 y 16 segundos. La elegimos antes de correr los modelos. Revisión de FLEURS: `70bb2e84b976b7e960aa89f1c648e09c59f894dd`.

El ruido sale de [ESC-50](https://github.com/karolpiczak/ESC-50), commit `33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6`: `1-17367-A-10.wav` (lluvia) y `1-137-A-32.wav` (teclado). Licencia CC BY-NC 3.0.

SHA-256 de los WAV:

- `01_clean.wav`: `3f4e6ebee6b0253cec4e63e83647cb55e30671a9f4534aa175c86d4987259229`
- `02_human.wav`: `850c3a6378b51d7e3b39369c7e12df78114168a57747711ebad21001cff511fe`
- `03_technical.wav`: `64b5c8f4bf04ab3d5dd96893c1efe1bccb9d48873b0151a6c2a77ed299e2ee7c`
- `04_clean_noisy.wav`: `9179f44e67c3919e719f7b253f02314da5f029bff5b6727939fddba179d110b9`
- `05_technical_noisy.wav`: `429b25e5c5ec2d20f176ab7599d4a14ae057d5855f416221562464141de5c217`

## Método

- 4 modelos × 5 audios × 3 repeticiones = **60 ejecuciones**, una detrás de otra, cada una en un proceso nuevo.
- Mismos WAV, idioma fijo **es**, 4 hilos. Sin prompts ni sesgo de contexto.
- TinyASR: beam 4, VAD Silero obligatorio.
- faster-whisper: beam 5, `vad_filter=False`.
- Todas las ejecuciones dentro de `unshare -Urn` y con los modos offline de Hugging Face.
- **Tiempo total**: el proceso entero, con arranque y carga del modelo. Tomamos la mediana por audio; la tabla suma las medianas de los cinco.
- **WER principal**: el acumulado de las **tres repeticiones** (`all_runs` en `results/summary.json`).
- Normalización: Unicode NFKC, minúsculas, puntuación pasada a espacios. Las tildes se quedan.

## Recursos

| Modelo | Descarga MB | Disco MB | RAM pico MiB | Tiempo total s | RTF total | Veces tiempo real | Transcripción s | RTF transcripción |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TinyASR | 34,14 | 39,13 | 76,9 | 1,95 | 0,0253 | 39,6× | 0,85 | 0,0111 |
| Whisper tiny | 78,20 | 78,20 | 288,5 | 4,30 | 0,0557 | 18,0× | 2,02 | 0,0262 |
| Whisper base | 147,88 | 147,88 | 341,8 | 5,83 | 0,0755 | 13,2× | 2,85 | 0,0369 |
| Whisper small | 486,21 | 486,21 | 729,3 | 13,68 | 0,1773 | 5,6× | 7,80 | 0,1011 |

Valores exactos en [`results/summary.json`](results/summary.json): TinyASR `download_mb` 34,138702, `disk_mb` 39,127672, `peak_rss_mib` 76,91796875, `wall_s` 1,949842018992058, `rtf_wall` 0,025277976807094718.

## WER por audio (tres repeticiones)

| Modelo | Cotidiano limpio | Voz humana | Técnico limpio | Cotidiano con ruido | Técnico con ruido | Todos sin ruido | Todos con ruido | Total | CER total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TinyASR | 0,00 % | 0,00 % | 9,76 % | 2,38 % | 17,07 % | 4,04 % | 9,64 % | 6,59 % | 2,30 % |
| Whisper tiny | 0,79 % | 33,33 % | 17,07 % | 10,32 % | 59,35 % | 12,79 % | 34,54 % | 22,71 % | 14,40 % |
| Whisper base | 1,59 % | 25,00 % | 17,07 % | 3,17 % | 30,08 % | 11,78 % | 16,47 % | 13,92 % | 5,61 % |
| Whisper small | 1,59 % | 0,00 % | 18,70 % | 2,38 % | 24,39 % | 8,42 % | 13,25 % | 10,62 % | 3,34 % |

El CER mira caracteres, no palabras. Lo publicamos al lado del WER porque un corte como «posgre SQL» dispara el WER aunque el texto se entienda.

### Variación entre repeticiones

| Modelo | WER repetición 1 | WER repetición 2 | WER repetición 3 |
|---|---:|---:|---:|
| TinyASR | 6,59 % | 6,59 % | 6,59 % |
| Whisper tiny | 18,68 % | 16,48 % | 32,97 % |
| Whisper base | 17,03 % | 11,54 % | 13,19 % |
| Whisper small | 10,44 % | 10,44 % | 10,99 % |

Las transcripciones literales están en [`results/transcripts.md`](results/transcripts.md).

## Limitaciones

- La muestra es pequeña: tres textos, cinco audios y una sola grabación humana.
- Casi todo el audio es sintético. Si el TTS pronuncia mal un anglicismo, eso puede perjudicar a todos los modelos.
- El WER penaliza cortes como «posgre SQL» u «Open Telemetry». El CER va como medida complementaria.
- No probamos Whisper Large v3. Esta prueba no confirma ni desmiente esa comparación del post original.
- TinyASR es Rust nativo y faster-whisper usa Python/CTranslate2. En audios cortos, cargar el modelo en cada proceso pesa mucho.
- La RAM pico de TinyASR (76,9 MiB) mide el proceso entero, no solo los pesos.
- No probamos streaming, otros acentos, un solo hilo ni el sesgo de contexto.
- TinyASR pide el idioma o hay que bajar tinylid. La licencia GPL-3.0-or-later importa si lo metes en una aplicación que vas a distribuir.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/tinyasr-es
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
git clone https://github.com/dkaraush/tinyasr tinyasr
git -C tinyasr checkout 39021c5372df3d311c9968583c60331e03ab097b
export PATH="$HOME/.cargo/bin:$PATH"
CARGO_TARGET_DIR="$PWD/tinyasr/target" cargo build --release --locked --manifest-path scripts/runner/Cargo.toml
mkdir -p bin models
cp tinyasr/target/release/tinyasr-bench-runner bin/
REV=7a22af6ecb5b28aab96afb92be6b528b079a4d7d
for f in en-es-it-pt.tzf silero_vad.onnx; do
  curl -fsSL -o "models/$f.gz" "https://huggingface.co/TelegramMessenger/TinyASR/resolve/$REV/models/$f.gz"
  gzip -dc "models/$f.gz" > "models/$f"
done
.venv/bin/python scripts/download_whisper.py
.venv/bin/python scripts/prepare_audio.py
bash scripts/run_benchmark.sh
```

Los WAV de esta corrida deben coincidir con los SHA-256 de arriba. Si regeneras la síntesis con edge-tts, los bytes pueden salir distintos. `scripts/make_readme.py`, que llama `run_benchmark.sh`, escribe `README.generated.md` y deja este README como está.

## Verificación

```bash
sha256sum -c SHA256SUMS
sha256sum -c results/SHA256SUMS
```

`results/SHA256SUMS` lista modelos, binario y WAV de la corrida original. Esos archivos no se redistribuyen aquí.

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/environment.txt`](results/environment.txt)
- [`results/transcripts.md`](results/transcripts.md)
- [`results/raw/`](results/raw/)
- [`scripts/`](scripts/)
- [`audio/ground_truth.json`](audio/ground_truth.json)
