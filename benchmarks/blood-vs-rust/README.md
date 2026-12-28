# Blood vs Rust: búsqueda y compilación en Linux

27 de diciembre de 2026, hora de Nueva York · [Filtro Digital](https://x.com/elfiltrotech)

## Resumen

Comparamos Blood 0.0.25 y su buscador bgrep 0.1.9 con Rust 1.101.0 y ripgrep 16.0.0, en el Linux x86_64 de Filtro Digital. Las búsquedas devolvieron las mismas coincidencias. Quién gana depende del caso: bgrep arrancó antes y fue más rápido en un solo archivo grande con los hilos por defecto; ripgrep 16 ganó con un hilo y al buscar en directorios.

En compilación, Blood fue más rápido en `check`, tanto en frío como en caliente. Rust ganó el `release` en frío. Después de editar una línea, Blood recompiló `release` en 1002,74 ms; Rust con `CARGO_INCREMENTAL=1` lo hizo en 861,01 ms.

![Gráfica Blood vs Rust](blood-vs-rust-chart.png)

![Consola de búsqueda](blood-vs-rust-terminal.png)

![Consola de compilación](blood-vs-rust-terminal-compile.png)

Las imágenes de consola recrean comandos y salidas reales. No son capturas del escritorio.

## Versiones

| Componente | Versión | SHA-256 del binario usado |
|---|---|---|
| Blood | 0.0.25 (`store vintage #e480e909`) | `1b4f8035447afe307ce1c48239579948ddab8b0014e09f44661e7eafd63192de` |
| bgrep | 0.1.9 | `6136bd55dc6ff473388241ff0c4adbd2a6dc852f89e6a38fc9e0ce95c330359c` |
| ripgrep | 16.0.0 (rev `669cb4c755`) | `a2c6a7a2f19cb267c2f61de8599c025e0f401d3eeb804c595143ba92507b7892` |
| ripgrep del sistema | 14.1.1 | `55f963c480771ef14d4400664433f63e36e16d41c56ab44410c9521f2736763a` |
| rustc / cargo | 1.101.0 | — |
| hyperfine | 2.0.0 | — |
| clang | Debian 19.1.7 | — |

Fuentes: [Blood v0.0.25](https://github.com/anomalyco/blood/blob/v0.0.25/README.md), [blood-lang.org](https://blood-lang.org), [perfiles de Cargo](https://doc.rust-lang.org/cargo/reference/profiles.html).

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU. El detalle está en [`results/environment.txt`](results/environment.txt).

## Cargas

Todas las cargas de esta prueba son **sintéticas**.

Para la búsqueda usamos logs que repiten un bloque fijo de 10.000 líneas. El 1 % coincide con el patrón `ERROR.*timeout=[0-9]{3,4}`.

| Archivo | Bytes | Líneas | SHA-256 |
|---|---:|---:|---|
| `small_1kb.log` | 1.001 | 9 | `79e08da694fc0dbbd79828ec58cd2035f70e6ef18579584ff00b53e7884ff437` |
| `log_50mb.log` | 49.999.922 | 447.603 | `5748f24db2158a905e4e16a0c0f03f9ee97788c7f0e6de88192ae97ff002b1ac` |
| `log_500mb.log` | 499.999.971 | 4.475.996 | `b6d19dffded0733d0040c3181846e2b2d24a47e91ed9c764535dc36e34d8d5e1` |

Para compilar armamos un proyecto de un solo paquete, 10 módulos y 2.500 funciones, sin dependencias externas. Blood tiene 50.088 líneas; Rust, 50.077.

## Método

- Búsqueda: 2 calentamientos y 9 mediciones por herramienta y prueba, en orden alternado. Apagamos la caché de bgrep (`BGREP_NO_CACHE=1`).
- En un único archivo, ripgrep busca con un solo hilo. Por eso repetimos la búsqueda sobre directorios con el mismo contenido partido en archivos de 10 MB.
- Compilación: 5 repeticiones. En cada una limpiamos la caché, medimos en frío, cambiamos una constante del módulo central y medimos en caliente.
- Blood parte de una caché vacía. Rust ya trae su biblioteca estándar compilada.
- Los programas compilados imprimieron la misma salida en Blood y en Rust en las 5 repeticiones.

## Búsqueda (ms): mediana (mínimo–máximo)

| Prueba | bgrep 0.1.9 | ripgrep 16.0.0 | ripgrep 14.1.1 | Comparación bgrep vs rg 16 | Coincidencias | Paridad |
|---|---:|---:|---:|---|---:|---|
| startup | 1,22 (1,12–1,66) | 2,01 (1,90–2,25) | 2,06 (2,02–2,23) | bgrep 1,65× | 1 | OK |
| 50mb_1t | 14,02 (13,29–14,65) | 11,39 (10,90–19,02) | 11,50 (10,71–12,43) | ripgrep 16 1,23× | 4.476 | OK |
| 50mb_default | 5,71 (5,57–6,69) | 10,81 (10,61–12,29) | 10,87 (10,52–13,38) | bgrep 1,89× | 4.476 | OK |
| 500mb_1t | 135,50 (133,01–147,16) | 116,69 (115,49–126,29) | 115,98 (113,79–117,19) | ripgrep 16 1,16× | 44.760 | OK |
| 500mb_default | 51,71 (46,16–59,88) | 115,09 (113,14–148,25) | 115,48 (113,17–117,30) | bgrep 2,23× | 44.760 | OK |
| dir_50mb_1t | 12,73 (12,35–14,34) | 14,25 (12,51–19,36) | 13,31 (12,66–14,92) | bgrep 1,12× | 4.476 | OK |
| dir_50mb_default | 11,88 (11,61–12,65) | 6,22 (6,07–6,62) | 6,47 (6,06–6,73) | ripgrep 16 1,91× | 4.476 | OK |
| dir_500mb_1t | 130,64 (128,81–137,63) | 123,65 (122,39–133,72) | 127,05 (122,79–129,98) | ripgrep 16 1,06× | 44.760 | OK |
| dir_500mb_default | 84,76 (83,63–91,94) | 24,94 (23,07–25,91) | 23,82 (22,66–25,96) | ripgrep 16 3,40× | 44.760 | OK |

Fuente: [`results/search.json`](results/search.json) y [`results/summary.md`](results/summary.md). [`results/summary.json`](results/summary.json) junta esos archivos; no añade mediciones nuevas.

## Compilación (ms): mediana (mínimo–máximo)

| Prueba | Blood | Rust predeterminado | Rust `CARGO_INCREMENTAL=1` |
|---|---:|---:|---:|
| cold_check | 623,79 (600,07–859,06) | 1.055,76 (1.022,85–1.098,44) | — |
| warm_check | 52,43 (50,94–57,05) | 327,82 (309,52–480,41) | — |
| cold_release | 2.820,12 (2.717,14–3.178,61) | 2.150,16 (2.117,25–2.201,59) | 2.296,80 (2.278,39–2.409,61) |
| warm_release | 1.002,74 (981,84–1.062,07) | 2.137,15 (2.095,86–2.186,22) | 861,01 (838,67–862,97) |

Fuente: [`results/compile.json`](results/compile.json).

## SHA-256 de salidas de búsqueda ordenadas

- startup: 1 línea; `d166602007394ac049d2f866df6ef33f4441a2f4985e94e32a72095cec7bd036`
- 50mb_1t / 50mb_default / dir_50mb_*: 4.476 líneas; `6226fc3afd79cfd1a022128baadd769aa5c3a8149a8b7c68d4326e45d8565f87`
- 500mb_1t / 500mb_default / dir_500mb_*: 44.760 líneas; `e61b4d078d3543ec204685f5931afc81273a0c7b225dc58bd438924ba93c6dd9`

## Limitaciones

- Los logs y el proyecto son sintéticos. Un repositorio real, con dependencias o con otro patrón, puede cambiar el orden.
- En un solo archivo, ripgrep no usa varios hilos. Si solo miras ese caso, bgrep sale favorecido cuando sí paraleliza.
- Blood y Rust no parten de la misma caché: Blood empieza vacío; Rust trae la biblioteca estándar ya compilada.
- El proyecto no tiene dependencias externas. No representa un workspace grande.
- La máquina virtual es compartida. Los tiempos pueden moverse un poco.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/blood-vs-rust
# Instala Blood, bgrep, ripgrep 16, hyperfine, clang y Rust según scripts/install.sh
export PATH="$PWD/tools/bin:$HOME/.blood/bin:$HOME/.cargo/bin:$PATH"
python3 scripts/bench_search.py && python3 scripts/bench_compile.py && python3 scripts/summarize.py && python3 scripts/make_chart.py
```

Los scripts regeneran datos y proyectos. `scripts/install.sh` conserva rutas del entorno original; ajústalas al directorio clonado antes de ejecutarlo.

## Verificación

```bash
sha256sum -c SHA256SUMS
```

## Archivos

- [`results/summary.json`](results/summary.json), [`results/search.json`](results/search.json), [`results/compile.json`](results/compile.json)
- [`results/environment.txt`](results/environment.txt)
- [`scripts/`](scripts/)
