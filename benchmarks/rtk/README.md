# rtk: reducción de salida de comandos en Linux

28 de diciembre de 2026, hora de Nueva York · [Filtro Digital](https://x.com/elfiltrotech)

## Resumen

Pasamos cuatro comandos por rtk 1.4.0 y medimos la salida con tiktoken `o200k_base`. Sin rtk eran **3.050 tokens**; con rtk, **994**: **−67,41 %**. El anuncio habla de un 60–90 %, y este total cae dentro, por la parte baja. Comando a comando el recorte fue de **57,07 % a 76,39 %**. `git status` no llegó al 60 %, y ninguno llegó al 90 %.

En pytest, rtk dejó los nombres de las pruebas fallidas y la línea del fallo. Recortó una de las dos diferencias de la aserción y 3 de los 5 niveles de la traza del `KeyError`.

![Gráfica rtk](rtk-chart.png)

![Consola rtk](rtk-terminal.png)

## Instalación

- Repositorio: [rtk-ai/rtk](https://github.com/rtk-ai/rtk)
- Versión: **rtk 1.4.0**, release `v1.4.0`
- Commit de la etiqueta: `53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56`
- Descarga: [rtk-x86_64-unknown-linux-musl.tar.gz](https://github.com/rtk-ai/rtk/releases/download/v1.4.0/rtk-x86_64-unknown-linux-musl.tar.gz)
- SHA-256 del archivo: `de84bd34266d0bcf78b7a33c94e603611ad29df3eacf8cc24cec411466d141c9` (coincide con `checksums.txt` de la release)
- Binario: 17.405.944 bytes. SHA-256: `4ee73ed576a0c1a5202d939aad45f80d03e2549f42a5151cbc3f68fd726ecb14`
- Licencia: el CLI es **Apache-2.0**. El binario estándar incluye `rtk-engine` bajo **BUSL-1.1**. Existe `rtk-oss`, solo Apache-2.0; no lo probamos.

El README oficial de esta versión dice «up to 90% less command output» y aclara que recortar la salida de un comando no recorta en la misma proporción el costo total de un agente.

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU. Python 3.13.5, pytest 9.2.0, git 2.47.3, tiktoken 0.14.0. El detalle está en [`results/environment.txt`](results/environment.txt).

## Escenario y método

La carga del repositorio es **sintética**: la genera `scripts/fixture.py`. Es un servicio pequeño de facturación en Python, con **32 commits**, 3 cambios staged, 5 sin preparar y 6 entradas sin seguimiento.

Encima de ese repositorio corre una suite real de pytest: **14 pruebas, 12 correctas y 2 fallidas**.

- Cada comando salió sin rtk y con `rtk`, con los mismos argumentos.
- Por variante: 1 ejecución inicial, 2 de calentamiento y **9 medidas**, en orden alternado.
- Tokenizadores: `o200k_base` (principal) y `cl100k_base`.
- El porcentaje global sale de la suma de tokens, no del promedio de porcentajes.
- Dejamos la configuración por defecto de rtk, un HOME temporal y ningún hook en el sistema.

## Tokens: o200k_base

| Comando | Sin rtk | Con rtk | Reducción | Bytes sin → con rtk | Reducción en bytes |
|---|---:|---:|---:|---:|---:|
| `git status` | 191 | 82 | 57,07 % | 694 → 289 | 58,36 % |
| `git log -20` | 1.459 | 536 | 63,26 % | 4.477 → 2.241 | 49,94 % |
| `ls -la` | 557 | 177 | 68,22 % | 1.204 → 449 | 62,71 % |
| `pytest -p no:cacheprovider` | 843 | 199 | 76,39 % | 3.532 → 644 | 81,77 % |
| **Total** | **3.050** | **994** | **67,41 %** | **9.907 → 3.623** | **63,43 %** |

En pytest con rtk el conteo se movió entre 198 y 200 tokens, según el texto y los tiempos que mostraba pytest. El resto de conteos fue igual en las 9 ejecuciones.

### cl100k_base

| Comando | Sin rtk | Con rtk | Reducción |
|---|---:|---:|---:|
| `git status` | 189 | 81 | 57,14 % |
| `git log -20` | 1.473 | 550 | 62,66 % |
| `ls -la` | 556 | 176 | 68,35 % |
| `pytest -p no:cacheprovider` | 850 | 199 | 76,59 % |
| **Total** | **3.068** | **1.006** | **67,21 %** |

## Latencia

| Comando | Mediana sin rtk (ms) | Mediana con rtk (ms) | Diferencia (ms) |
|---|---:|---:|---:|
| `git status` | 1,645 | 7,743 | +6,098 |
| `git log -20` | 1,697 | 5,912 | +4,215 |
| `ls -la` | 2,167 | 7,163 | +4,996 |
| `pytest -p no:cacheprovider` | 215,012 | 210,917 | −4,095 |

En los tres comandos cortos, rtk sumó entre 4,2 y 6,1 ms. En pytest los rangos se pisan; esa diferencia no demuestra que rtk acelere las pruebas.

## Qué conserva y qué recorta en los tests

La salida literal de `rtk pytest -p no:cacheprovider` está en [`results/outputs/pytest.rtk.txt`](results/outputs/pytest.rtk.txt).

- Deja los nombres de las dos pruebas fallidas, el archivo y la línea (`tests/test_checkout.py:17` y `billing/invoices.py:8`), el tipo de excepción y el código de salida.
- Recorta la diferencia de la aserción. El original mostraba `discounted_cents` y `total_cents`. rtk mostró solo uno de los dos en cada ejecución.
- De la traza del `KeyError` deja el primero y el último de 5 niveles.
- `rtk recall <hash>` devolvió lo que había omitido. Esa recuperación costó 334 tokens; con los 199 iniciales suma 533, todavía por debajo de los 843 originales.

## Comparación con opciones compactas nativas

| Comando nativo | Tokens nativos | Tokens con rtk |
|---|---:|---:|
| `git status --short --branch` | 82 | 82 |
| `git log --oneline -20` | 208 | 536 |
| `ls -A` | 70 | 177 |
| `pytest -q --tb=short -p no:cacheprovider` | 378 | 199 |
| **Total** | **738** | **994** |

Las opciones nativas sumaron 738 tokens, un 75,80 % menos que las salidas por defecto. No todas dicen lo mismo: `git log --oneline` quita autor y fecha, y `ls -A` solo muestra nombres.

## Diferencia con `rtk gain`

El informe interno `rtk gain` no coincidió con esta comparación directa. Juntó 52 invocaciones y habló de un 42,6 % de ahorro global. Para `git log -20` dijo 17,6 %, mientras que la comparación directa dio 49,94 % menos bytes. No encontramos la causa. Las cifras principales de este informe salen de las salidas que capturamos.

## Limitaciones

- Un solo repositorio local, creado para la prueba.
- Solo medimos pytest en Python.
- No corrimos un agente con un modelo de lenguaje.
- Las fechas relativas de `rtk git log` cambian según el día.
- No medimos cuánto tarda un hook metido dentro de un agente.
- La imagen de consola recrea comandos reales; no es una captura del escritorio. La transcripción está en [`results/terminal-transcript.txt`](results/terminal-transcript.txt).

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/rtk
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
# Descarga rtk 1.4.0, verifica el SHA-256 y colócalo en bin/rtk
.venv/bin/python scripts/run_benchmark.py
.venv/bin/python scripts/show_summary.py
```

## Verificación

```bash
sha256sum -c SHA256SUMS
```

El listado original de la corrida, que incluye el binario y las fuentes de la release, se conserva en [`SHA256SUMS.original`](SHA256SUMS.original).

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/environment.txt`](results/environment.txt)
- [`results/outputs/`](results/outputs/)
- [`scripts/`](scripts/)
