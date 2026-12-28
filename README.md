# Filtro Digital: pruebas técnicas reproducibles

**[@elfiltrotech](https://x.com/elfiltrotech)** · [Sitio de las pruebas](https://elfiltrotech.github.io/benchmarks/) · [Repositorio](https://github.com/elfiltrotech/benchmarks)

Aquí publicamos las pruebas técnicas de Filtro Digital. Cada informe trae las versiones que usamos, el entorno, las medianas, las limitaciones y los archivos para revisar el resultado.

Las cifras de este índice salen de `results/summary.json` (o de `results/search.json` y `results/compile.json` en Blood vs Rust). No las redondeamos de otra forma, salvo cuando la tabla indica el redondeo de presentación.

## Índice de pruebas

| Herramienta | Versión / commit | Categoría | Hallazgo principal verificado | Limitación real | Informe |
|---|---|---|---|---|---|
| Blood / bgrep frente a Rust / ripgrep | Blood 0.0.25 · bgrep 0.1.9 · Rust 1.101.0 · ripgrep 16.0.0 | Rendimiento y Sistemas | En un archivo de 500 MB con hilos predeterminados, bgrep midió 51,71 ms y ripgrep 16 midió 115,09 ms. En una carpeta con el mismo contenido, ripgrep midió 24,94 ms y bgrep 84,76 ms. | Cargas sintéticas. En un solo archivo ripgrep usa un hilo; el resultado cambia al buscar en directorios. | [blood-vs-rust](benchmarks/blood-vs-rust/) |
| TinyASR frente a faster-whisper | TinyASR 0.1.0 · commit `39021c5372df3d311c9968583c60331e03ab097b` · faster-whisper 1.2.1 | Audio / 3D | TinyASR: 34,14 MB de descarga, 76,9 MiB de RAM pico, RTF 0,0253 y WER 6,59 % en 5 audios. RTF mide cuánto tarda respecto a la duración del audio. WER es el porcentaje de palabras mal transcritas. | Muestra pequeña: 77,136 s, 182 palabras y una sola grabación humana. No probamos Whisper Large. | [tinyasr-es](benchmarks/tinyasr-es/) |
| VictoriaLogs MCP + skill | VictoriaLogs v1.57.0 · mcp-victorialogs v1.12.0 | IA y Agentes | Incidente simulado: 1.318.153 → 10.191 tokens (**−99,23 %**). Causa `payments v2.4.1` en 1.295 tokens de respuesta. Un token es la unidad con la que se parte el texto para medirlo. MCP es el protocolo con el que un agente llama herramientas. | Dataset sintético de 75.000 líneas. No corrimos un modelo de lenguaje. | [victorialogs-mcp](benchmarks/victorialogs-mcp/) |
| rtk | rtk 1.4.0 · commit `53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56` | Compresión de Contexto | 3.050 → 994 tokens `o200k_base` (**−67,41 %**) en cuatro comandos. | Recorta detalles de pytest. Un repositorio local preparado para la prueba. | [rtk](benchmarks/rtk/) |
| context-mode | 2.2.25 · commit `15ae6ff672e394b8cb57f59658c38f2b6f243193` | Compresión de Contexto | Búsqueda dirigida: 493 tokens y 2/2 errores. Con esquema MCP: −98,60 % de tokens. | Una búsqueda genérica de `"error"` recuperó 0/2 errores. Log sintético de 5.000 líneas. | [context-mode](benchmarks/context-mode/) |
| Monty | pydantic-monty 1.7.0 · commit `46a2daa8a6273216bd3969d23576bfcfa998b460` | Sandboxes y Contenedores | Sesión nueva en pool ya abierto: 0,584 ms, 0,527 ms y 0,453 ms frente a 11,981 ms, 19,432 ms y 11,335 ms de `python3 -c`. | Scripts de 9 a 14 líneas. Docker no estaba disponible; no hay medición local de contenedores. | [monty](benchmarks/monty/) |
| Sculta frente a Blender | Sculta 0.5.1 · commit `6b63c235f32a2a57ebeb0b914f04cd6b4e669208` · Blender 5.3.0 | Audio / 3D | Placa con 5 agujeros a GLB: 6,200 ms frente a 675,239 ms (**108,91×**). | El CLI ocupa 7,346 MB. Sculta no sustituye el render, el esculpido ni la animación de Blender. | [sculta](benchmarks/sculta/) |
| Kiri | 0.3.4 · commit `f0b14c35c073338eaefcde98697ff5bb312d182f` | Sandboxes y Contenedores | Funciona en Linux x86_64 sin KVM. API en caliente sin red: 5,604 ms. Daemon + agente: 16,066 MiB RSS. | En este entorno no reprodujimos los 2,5 ms del titular. No comparamos localmente con Docker. | [kiri](benchmarks/kiri/) |

## Metodología y entorno de pruebas

Corrimos todas las pruebas en el mismo entorno Linux x86_64 de Filtro Digital:

| Recurso | Valor |
|---|---|
| Sistema | Debian GNU/Linux 13 (trixie) |
| Kernel | 6.12.115 |
| CPU | Intel Xeon, 8 vCPU, solo CPU |
| Memoria | 15 GiB de RAM, sin swap |
| Virtualización | KVM |
| Red | Las pruebas de ASR corrieron sin conexión; el resto usó red solo para descargar artefactos fijados |

Reglas comunes:

1. **Medianas de varias corridas.** Los tiempos publicados son medianas. Cada informe indica calentamientos, repeticiones y rangos mínimo–máximo.
2. **Verificación SHA-256.** Binarios, datasets, modelos y salidas relevantes tienen hash publicado. Cada carpeta incluye `SHA256SUMS` de los archivos de este repositorio. Cuando el `SHA256SUMS` original de la corrida lista artefactos que no se redistribuyen (pesos, binarios de terceros), ese listado se conserva como `SHA256SUMS.original`.
3. **Cargas sintéticas y reales, separadas.** Un log generado, un incidente simulado o un proyecto de 50.000 líneas se describe como sintético. Una grabación humana de FLEURS, una suite real de pytest o un error real de TypeScript se describe como real.
4. **Independencia.** Filtro Digital no recibe pago de los proyectos medidos para alterar un resultado. Si una afirmación viral no se reproduce, el informe lo dice con la cifra medida.
5. **Sin modelo de lenguaje, salvo que el informe diga lo contrario.** Las pruebas de tokens miden tamaño de contexto. No miden factura, calidad de respuesta ni éxito de un agente.
6. **Máquina compartida.** Los tiempos pueden variar un poco entre ejecuciones. Por eso publicamos medianas y rangos, no una sola corrida.

Los volcados `results/environment.txt` se conservan como se capturaron en la máquina de pruebas.

## Cómo leer estos informes

Cada carpeta `benchmarks/<slug>/` sigue la misma estructura:

- `README.md`: resumen, versiones, tablas, limitaciones, reproducción y hashes.
- `*-chart.png`: gráfica comparativa generada a partir de los resultados.
- `*-terminal.png`: recreación visual de una consola Linux con comandos y salidas reales.
- `scripts/`: scripts usados para instalar, medir, verificar y renderizar.
- `results/summary.json`: mediciones estructuradas.
- `results/environment.txt`: sistema, versiones y hashes capturados.
- `SHA256SUMS`: hashes de los archivos publicados en esa carpeta.

Orden recomendado de lectura:

1. El hallazgo principal y la limitación, en la tabla de arriba.
2. El README de la carpeta, con las tablas completas.
3. `results/summary.json`, para contrastar cada cifra.
4. `sha256sum -c SHA256SUMS`, para comprobar que los archivos no cambiaron.

Las imágenes de consola pueden mostrar el directorio de trabajo original de la corrida. Las cifras de esas imágenes coinciden con los JSON publicados.

## Cómo reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
```

Después entra en la carpeta de la prueba y sigue su README. Ejemplo:

```bash
cd benchmarks/rtk
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_benchmark.py
```

Requisitos habituales: Linux x86_64, Python 3.13, y las herramientas que indique cada informe (Rust, Node.js, ffmpeg, jq, Chromium). Los binarios y modelos de terceros no se redistribuyen; cada README indica la URL, la versión y el SHA-256 para descargarlos.

Algunos scripts de renderizado conservan rutas del entorno original. Las instrucciones de cada README usan rutas relativas al repositorio.

## Plantilla para nuevas pruebas

Las pruebas futuras deben seguir [TEMPLATE.md](TEMPLATE.md).

## Sitio público

El sitio estático está en [`docs/`](docs/). Tras fusionar en `main`, se activa en GitHub con:

**Settings → Pages → Branch: `main` → Folder: `/docs`**

URL prevista: https://elfiltrotech.github.io/benchmarks/

## Contacto

- X: https://x.com/elfiltrotech
- Repositorio: https://github.com/elfiltrotech/benchmarks
