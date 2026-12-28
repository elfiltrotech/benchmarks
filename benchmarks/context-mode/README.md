# context-mode: reducción de contexto y recuperación de errores

Corrimos esta prueba el 28 de diciembre de 2026 (hora de Nueva York) para Filtro Digital ([@elfiltrotech](https://x.com/elfiltrotech)).

## Resumen

En un log sintético de 5.000 líneas (161.243 tokens) con dos errores reales insertados, la búsqueda dirigida `["TS2322", "FAIL"]` devolvió **493 tokens** y recuperó **2 de 2** errores. Un token es la unidad con la que se parte el texto para medirlo. Con el esquema MCP incluido, la reducción fue **98,60 %** de tokens. MCP es el protocolo con el que un agente llama herramientas.

Una reducción alta no garantiza encontrar los errores. La búsqueda genérica `["error"]` devolvió 1.418 tokens y recuperó **0 de 2**. Recorrer las 22 páginas de esa búsqueda acumuló 30.658 tokens y tampoco mostró los dos errores.

![Gráfica context-mode](context-mode-chart.png)

![Consola context-mode](context-mode-terminal.png)

## Versión e instalación

- Repositorio: [mksglu/context-mode](https://github.com/mksglu/context-mode)
- Versión: **2.2.25**, etiqueta **v2.2.25**, commit **`15ae6ff672e394b8cb57f59658c38f2b6f243193`**
- Licencia: **Elastic License 2.0 (Elastic-2.0)**
- Node.js v24.24.0 (el paquete pide >= 24.15.0)
- Servidor MCP local por stdio: `node runtime/node_modules/context-mode/cli.mjs server --agent codex`
- SHA-256 de `server.mjs`: `881ba519669278740b52671e07be4220c67fc0e9933bedb13d44367723a1104e`

La descripción de `ctx_execute` indica que ejecuta código en el host como el usuario. En esta versión, «sandbox» no equivale a una máquina virtual o un contenedor.

## Datos

- `data/build-test.log`: **5.000 líneas**, 446.606 B / 161.243 tokens, semilla **20261228**
- SHA-256: `e3a0d1bd54c8d2d8a50c9fd74f69bf25fb8440f410927ff8a318570ed2963dd4`
- El ruido es **sintético** e incluye menciones benignas de la palabra «error».
- Los dos errores son **reales**: se obtuvieron ejecutando el compilador de TypeScript y una prueba de Python que fallaban.
  - Línea 1374: `src/billing.ts(5,61): error TS2322: Type 'string' is not assignable to type 'number'.`
  - Líneas 3816–3822: fallo de `test_reserve_stock_decrements_exact_quantity`, `AssertionError: 6 != 7`.

El log no se redistribuye en este repositorio. `scripts/generate_data.py` lo regenera; el hash publicado permite verificarlo.

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU. tiktoken 0.14.0, `o200k_base`. Detalle en [`results/environment.txt`](results/environment.txt).

## Reducción de contexto

«Devuelto» incluye la confirmación de indexado y la primera respuesta de búsqueda.

| Escenario | Devuelto | Reducción bytes / tokens | Devuelto + esquema MCP | Reducción con esquema | Errores recuperados |
|---|---:|---:|---:|---:|---:|
| ctx_search ["error"] | 4.022 B / 1.418 tokens | 99,10 % / 99,12 % | 11.507 B / 3.176 tokens | 97,42 % / 98,03 % | 0/2 |
| ctx_search ["error", "FAIL"] | 4.849 B / 1.600 tokens | 98,91 % / 99,01 % | 12.334 B / 3.358 tokens | 97,24 % / 97,92 % | 1/2 |
| ctx_search lenguaje natural | 4.898 B / 1.699 tokens | 98,90 % / 98,95 % | 12.383 B / 3.457 tokens | 97,23 % / 97,86 % | 0/2 |
| ctx_search ["TS2322", "FAIL"] | 1.682 B / 493 tokens | 99,62 % / 99,69 % | 9.167 B / 2.251 tokens | 97,95 % / 98,60 % | 2/2 |
| ctx_search ["TS2322", "AssertionError"] | 1.686 B / 524 tokens | 99,62 % / 99,67 % | 9.171 B / 2.282 tokens | 97,95 % / 98,58 % | 2/2 |
| ctx_batch ["error", "FAIL"] | 8.268 B / 2.806 tokens | 98,15 % / 98,26 % | 15.753 B / 4.564 tokens | 96,47 % / 97,17 % | 1/2 |
| ctx_execute con intent genérico | 4.219 B / 1.393 tokens | 99,06 % / 99,14 % | 11.704 B / 3.151 tokens | 97,38 % / 98,05 % | 1/2 |

Costo fijo: `tools/list` expuso **9 herramientas**, 7.485 B / 1.758 tokens. Instrucciones de initialize: 506 B / 115 tokens.

## Recuperación de errores

- **["TS2322", "FAIL"]:** devolvió el error de TypeScript con archivo, línea y columna, y las 7 líneas del fallo de prueba.
- **["error"]:** no devolvió ninguno de los dos errores en la primera página.
- **["error", "FAIL"], ctx_batch y ctx_execute genéricos:** devolvieron el fallo de prueba, no el error de compilación.
- Las respuestas fueron idénticas en las 5 repeticiones de cada escenario.

Los identificadores como `build-test.log #30` son números de fragmento, no números de línea del log.

## Tiempos

Ejecutamos cada escenario 5 veces, con servidor nuevo y base vacía.

| Escenario | Indexado, mediana ms | Primera búsqueda, mediana ms | Búsqueda repetida, mediana ms |
|---|---:|---:|---:|
| ["error"] | 50,90 | 10,67 | 5,81 |
| ["error", "FAIL"] | 52,48 | 9,85 | 4,95 |
| lenguaje natural | 56,99 | 19,01 | 9,50 |
| ["TS2322", "FAIL"] | 57,30 | 9,01 | 3,85 |
| ["TS2322", "AssertionError"] | 55,40 | 7,80 | 3,60 |
| ctx_batch | — | 65,43 | — |
| ctx_execute | — | 76,00 | — |

Mediana global de indexado en 25 sesiones: **53,81 ms**. Arranque + initialize: **252,06 ms**.

## Comparación con ripgrep

- `rg` dirigido a `error TS[0-9]+` y `^FAIL:`: **370 tokens**, 2/2 errores, mediana 2,11 ms. También es una consulta dirigida que supone conocer el formato.
- Un `rg` genérico de error o FAIL con contexto devolvió 93.556 tokens.
- En un archivo pequeño de 8 líneas (139 tokens), context-mode devolvió 187 tokens, y con el esquema MCP llegó a 1.945 tokens.

## Limitaciones

- Un solo log. El 99,4 % del README del proyecto es la mediana de bytes ahorrados en 36 casos de su propio benchmark, con otra versión.
- No ejecutamos un modelo de lenguaje. Las consultas se eligieron de antemano.
- Las consultas dirigidas conocen códigos concretos, algo que un agente no siempre sabe antes de leer el log.
- No probamos hooks de Claude Code ni otros agentes.
- Máquina compartida: los tiempos pueden variar.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/context-mode
bash scripts/setup.sh
.venv/bin/python scripts/generate_data.py
.venv/bin/python scripts/run_benchmark.py
.venv/bin/python scripts/verify_results.py
```

## Verificación

```bash
sha256sum -c SHA256SUMS
```

El listado original, que incluye el log generado y las capturas JSON-RPC de la corrida, se conserva en [`SHA256SUMS.original`](SHA256SUMS.original). El hash del log (`e3a0d1bd…3dd4`) debe coincidir tras regenerarlo.

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/environment.txt`](results/environment.txt)
- [`results/targeted.txt`](results/targeted.txt)
- [`scripts/`](scripts/)
