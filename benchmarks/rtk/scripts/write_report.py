#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results/summary.json").read_text())

def n(x):
    return f"{x:,}".replace(",", ".")

def f(x, k=2):
    return f"{x:.{k}f}".replace(".", ",")

def pct(x):
    return f(x) + " %"

tool = d["tool"]
t = d["totals"]
c = d["commands"]
sup = d["supplementary"]

rows = []
lat = []
cl = []
for key, x in c.items():
    a, b = x["raw"], x["rtk"]
    rows.append(f"| `{a['command']}` | {n(a['canonical']['o200k_base'])} | {n(b['canonical']['o200k_base'])} | {pct(x['reduction_percent']['o200k_base'])} | {n(a['canonical']['bytes'])} → {n(b['canonical']['bytes'])} | {pct(x['reduction_percent']['bytes'])} |")
    delta = x["median_latency_overhead_ms"]
    lat.append(f"| `{a['command']}` | {f(a['median_ms'],3)} | {f(b['median_ms'],3)} | {'+' if delta>=0 else '−'}{f(abs(delta),3)} | {f(a['min_ms'],2)}–{f(a['max_ms'],2)} | {f(b['min_ms'],2)}–{f(b['max_ms'],2)} |")
    cl.append(f"| `{a['command']}` | {n(a['canonical']['cl100k_base'])} | {n(b['canonical']['cl100k_base'])} | {pct(x['reduction_percent']['cl100k_base'])} |")

native = []
for key, x in sup["native_compact"].items():
    native.append(f"| `{x['command']}` | {n(x['o200k_base'])} | {n(c[key]['rtk']['canonical']['o200k_base'])} |")

checks = []
for key, x in d["failure_details"].items():
    checks.append(f"| `{x['text']}` | {'Sí' if x['in_raw'] else 'No'} | {'Sí' if x['in_rtk'] else 'No'} | {'Sí' if d['recall']['full_checks'][key] else 'No'} |")

rtk_test = (ROOT / "results/outputs/pytest.rtk.txt").read_text().rstrip()
native_total = sup["native_compact_total_o200k_base"]
recall = d["recall"]["full"]["o200k_base"]
combined = c["pytest"]["rtk"]["canonical"]["o200k_base"] + recall
raw_test = c["pytest"]["raw"]["canonical"]["o200k_base"]

report = f"""# Benchmark de rtk en Linux

Prueba realizada el 28 de diciembre de 2026 (hora de Nueva York) para Filtro Digital (@elfiltrotech).

## Conclusión

En cuatro comandos, rtk redujo la salida de **{n(t['o200k_base']['raw'])} a {n(t['o200k_base']['rtk'])} tokens: −{pct(t['o200k_base']['reduction_percent'])}** con tiktoken `o200k_base`. El total cae dentro del 60–90 % que se difunde, en la parte baja. Por comando, el ahorro fue de **57,07 % a 76,39 %**: `git status` quedó por debajo de 60 % y ninguno llegó a 90 %.

El README oficial de esta versión dice «up to 90% less command output» y aclara que reducir la salida de comandos no equivale a reducir en la misma proporción el costo total de un agente.

## Instalación

- Repositorio: [rtk-ai/rtk](https://github.com/rtk-ai/rtk)
- Versión: **{tool['version_output']}**, release oficial `v1.4.0`.
- Commit de la etiqueta: `{tool['tag_commit']}` (obtenido con `git ls-remote`; el binario solo informa su número de versión).
- Descarga: [{tool['download_url'].split('/')[-1]}]({tool['download_url']}).
- El SHA-256 del archivo descargado coincide con `checksums.txt` de la misma release: `{tool['archive_sha256']}`.
- Tamaño del binario: **{n(tool['binary_bytes'])} bytes = {f(tool['binary_mb_decimal'],2)} MB** ({f(tool['binary_mib'],2)} MiB). Archivo comprimido: {n(tool['archive_bytes'])} bytes.
- SHA-256 del binario: `{tool['binary_sha256']}`.
- Licencia: el CLI es **Apache-2.0**, pero el binario estándar incluye `rtk-engine` bajo **BUSL-1.1** (código disponible, no es una licencia open source aprobada por OSI). Permite uso gratuito en producción como parte de rtk; restringe ofrecer el motor a terceros como producto o servicio comercial. La licencia indica cambio a Apache-2.0 el 2030-09-09. Existe una edición separada, `rtk-oss`, solo Apache-2.0 y sin ese motor; no se probó.

## Escenario y método

- Repositorio Git local generado por `scripts/fixture.py`: un servicio pequeño de facturación de suscripciones en Python, con **32 commits**, 3 cambios preparados (staged), 5 cambios sin preparar (incluida una eliminación) y 6 entradas sin seguimiento. La raíz contiene 22 entradas, sin contar los directorios actual y superior.
- Suite real de pytest: **14 pruebas, 12 correctas y 2 fallidas**. Una falla por una aserción entre diccionarios; la otra lanza `KeyError` a través de una cadena de llamadas.
- Cada comando se ejecutó sin rtk y anteponiendo `rtk`, con los mismos argumentos. `rtk rewrite` confirmó que esas son las mismas transformaciones que usa rtk para estos comandos.
- Por variante: 1 ejecución inicial y 2 de calentamiento descartadas, seguidas de **9 ejecuciones medidas**, alternando el orden. La latencia extra es la mediana con rtk menos la mediana sin rtk. Se midió el tiempo completo de iniciar el proceso y capturar su salida.
- Se capturaron stdout y stderr juntos, sin modificar el texto. Los conteos principales corresponden a la primera ejecución medida; `results/summary.json` guarda todas.
- Tokenizadores: **tiktoken 0.14.0, `o200k_base` (principal) y `cl100k_base`**. No es necesariamente el tokenizador de Claude u otros modelos.
- El porcentaje global se calcula sobre la suma de tokens de una ejecución de cada comando, no como promedio de los cuatro porcentajes.
- Configuración predeterminada de rtk, HOME temporal aislado, telemetría desactivada por defecto y sin instalar hooks en el sistema.
- Entorno: Debian 13, Linux x86_64, Intel Xeon de 8 CPU lógicas, Python {d['environment']['python']}, {d['environment']['pytest']}, {d['environment']['git']}. Detalles en `results/environment.txt`.

## Tokens: o200k_base

| Comando | Sin rtk | Con rtk | Reducción | Bytes sin → con rtk | Reducción en bytes |
|---|---:|---:|---:|---:|---:|
{chr(10).join(rows)}
| **Total** | **{n(t['o200k_base']['raw'])}** | **{n(t['o200k_base']['rtk'])}** | **{pct(t['o200k_base']['reduction_percent'])}** | **{n(t['bytes']['raw'])} → {n(t['bytes']['rtk'])}** | **{pct(t['bytes']['reduction_percent'])}** |

En las 9 ejecuciones, los conteos fueron idénticos salvo en pytest con rtk: varió entre **198 y 200 tokens** `o200k_base`, según el contenido y los tiempos que mostraba pytest.

### cl100k_base

| Comando | Sin rtk | Con rtk | Reducción |
|---|---:|---:|---:|
{chr(10).join(cl)}
| **Total** | **{n(t['cl100k_base']['raw'])}** | **{n(t['cl100k_base']['rtk'])}** | **{pct(t['cl100k_base']['reduction_percent'])}** |

## Latencia

| Comando | Mediana sin rtk (ms) | Mediana con rtk (ms) | Diferencia (ms) | Rango sin rtk (ms) | Rango con rtk (ms) |
|---|---:|---:|---:|---:|---:|
{chr(10).join(lat)}

rtk añadió entre **4,2 y 6,1 ms** a los tres comandos cortos. En pytest la mediana con rtk fue 4,1 ms menor, pero los rangos se superponen ampliamente; esa diferencia no demuestra que rtk acelere las pruebas. La máquina virtual es compartida con otros procesos.

Los códigos de salida coincidieron en todas las ejecuciones: **0** para Git y ls, **1** para pytest.

## Qué conserva y qué recorta en los tests

Salida literal de `rtk pytest -p no:cacheprovider`:

```text
{rtk_test}
```

| Detalle | pytest original | Con rtk | `rtk recall --full` |
|---|---|---|---|
{chr(10).join(checks)}

- **Conserva** los nombres de las dos pruebas fallidas, el archivo y la línea exactos de cada fallo (`tests/test_checkout.py:17` y `billing/invoices.py:8`), el tipo de excepción y el código de salida.
- **Recorta la diferencia de la aserción.** El original mostraba dos campos distintos: `discounted_cents` (9750 frente a 7500) y `total_cents` (10725 frente a 8250). En cada una de las 9 ejecuciones, rtk mostró solo uno de los dos: 5 veces `total_cents` y 4 veces `discounted_cents`. El orden de esas líneas cambiaba entre ejecuciones de pytest. rtk sí indica que omitió líneas (`… +2 more E lines`).
- **Recorta la traza.** De los 5 niveles del `KeyError`, conserva el primero y el último. Elimina `billing/service.py:15` (`monthly_renewal`), `billing/service.py:12` (`checkout`) y `billing/invoices.py:17` (`finalize_invoice`). También elimina el código fuente mostrado y el texto que imprimió la prueba.
- **Recuperación:** `rtk recall <hash>` y `rtk recall <hash> --full` devolvieron los detalles omitidos. La recuperación costó **{recall} tokens** adicionales; junto con los 199 iniciales suma **{combined} tokens**, todavía menos que los {raw_test} originales, pero requiere otra llamada. Lo recuperado corresponde a la ejecución interna de rtk con `pytest --tb=short -q -rxX`, no es una copia byte a byte de la salida predeterminada de pytest. La base de recuperación se guardó en el HOME temporal y no se conservó al terminar; las salidas recuperadas sí quedaron en `results/outputs/`.
- Con `rtk pytest -vv`, rtk siguió truncando la diferencia y mostró el aviso `Full output truncated, use '-vv' to show`, aunque ya se había usado `-vv`.

## Otros datos que se pierden

- `git status`: conservó las 14 entradas y distinguió cambios preparados, no preparados y sin seguimiento.
- `git log -20`: conservó los 20 commits, con hash corto, autor y fecha relativa. Eliminó hashes completos, correos y fechas exactas, y truncó los cuerpos de los mensajes.
- `ls -la`: conservó las 22 entradas, con permisos en octal y tamaños aproximados. Eliminó propietario, grupo, fechas y las entradas de los directorios actual y superior.

## Comparación con opciones compactas nativas

| Comando nativo | Tokens nativos (o200k_base) | Tokens con rtk |
|---|---:|---:|
{chr(10).join(native)}
| **Total** | **{n(native_total)}** | **{n(t['o200k_base']['rtk'])}** |

Las opciones nativas sumaron {n(native_total)} tokens, **{pct(sup['native_compact_reduction_vs_default_percent'])} menos** que las salidas predeterminadas. No todas son equivalentes: `git log --oneline -20` omite autor y fecha, y `ls -A` solo muestra nombres. `git status --short --branch` produce prácticamente lo mismo que rtk. En pytest, rtk sí fue más compacto que `pytest -q --tb=short`, a cambio de omitir más contexto.

Dos comandos pequeños adicionales, `ls README.md` (3 tokens) y `git branch --show-current` (2 tokens), devolvieron exactamente la misma salida con y sin rtk.

## Diferencia con `rtk gain`

El informe interno `rtk gain` no coincidió con esta comparación directa. Acumuló 52 invocaciones, incluidos calentamientos y pruebas complementarias, y reportó 42,6 % de ahorro global. Para `git log -20` reportó **17,6 %**, mientras que la comparación directa dio 49,94 % menos bytes; para `ls README.md` reportó **75 %**, aunque la salida capturada fue idéntica. Se reprodujo la misma discrepancia en una ejecución aislada de esos dos comandos. No se determinó la causa. Según su documentación, rtk estima tokens como bytes / 4. Las cifras principales de este informe se calcularon directamente sobre las salidas capturadas.

## Limitaciones

- Es un único repositorio local creado para la prueba, con historial y fallos preparados deliberadamente. Otros proyectos, comandos o tamaños de salida pueden dar porcentajes distintos.
- Solo se probó pytest en Python; no se midieron Cargo, npm ni otros lenguajes.
- No se ejecutó un agente con un modelo de lenguaje. No se midió el costo total de una sesión ni si el modelo resuelve peor o mejor las tareas con la salida reducida.
- Las fechas relativas de `rtk git log` dependen del día de ejecución, por lo que repetir la prueba en otra fecha puede cambiar ligeramente algunos conteos.
- Se usaron comandos directos; no se midió la latencia adicional de un hook integrado en un agente.

## Imágenes

- `rtk-chart.png`: gráfica de 1600 × 1000.
- `rtk-terminal.png`: imagen de 1600 × 1357 con estilo de terminal. Es una representación renderizada con HTML y Chromium de comandos ejecutados realmente sobre los resultados guardados; no es una captura del escritorio. La transcripción está en `results/terminal-transcript.txt`.

## Reproducir

```bash
cd /workspace/backlog-bench/rtk
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_benchmark.py
.venv/bin/python scripts/render_chart.py
.venv/bin/python scripts/render_terminal.py
.venv/bin/python scripts/write_report.py
```

El benchmark recrea únicamente `fixture/` y reemplaza las salidas anteriores. El binario oficial ya está en `bin/rtk`. Para renderizar las imágenes se usa Playwright y Chrome/Chromium; la ruta de Playwright puede indicarse con `PLAYWRIGHT_MODULE`.

## Archivos

- `results/summary.json`: métricas, todas las mediciones y comprobaciones.
- `results/environment.txt`: entorno de ejecución.
- `results/outputs/*.txt`: salidas literales principales y complementarias.
- `results/outputs/runs/`: salida literal de cada una de las 72 ejecuciones medidas.
- `sources/`: documentación, licencias y metadatos de la versión.
- `SHA256SUMS`: hashes de los archivos del informe, resultados, scripts e imágenes.
"""
(ROOT / "README.generated.md").write_text(report, encoding="utf-8")
print("README.generated.md written")
