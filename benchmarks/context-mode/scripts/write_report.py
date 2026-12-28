#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results/summary.json").read_text())
m = json.loads((ROOT / "data/metadata.json").read_text())

def n(x): return f"{x:,}".replace(",", ".")
def f(x): return f"{x:.2f}".replace(".", ",")
def pair(x): return f"{n(x['bytes'])} B / {n(x['tokens'])} tokens"
def red(x): return f"{f(x['bytes'])}% / {f(x['tokens'])}%"
def found(r):
    return f"{int(r['compiler']['critical_error_present']) + int(r['runtime']['critical_error_present'])}/2"

S = d["scenarios"]
labels = {
 "generic_error": 'ctx_search ["error"]',
 "generic_pair": 'ctx_search ["error", "FAIL"]',
 "natural_language": 'ctx_search ["compiler type error", "failed test assertion"]',
 "targeted": 'ctx_search ["TS2322", "FAIL"]',
 "targeted_assertion": 'ctx_search ["TS2322", "AssertionError"]',
 "batch_generic": 'ctx_batch ["error", "FAIL"]',
 "execute_generic": 'ctx_execute con intent genérico',
}
rows = []
for k, s in S.items():
 rows.append(f"| {labels[k]} | {pair(s['payload'])} | {red(s['reduction_percent']['payload'])} | {pair(s['totals']['payload_plus_schema'])} | {red(s['reduction_percent']['payload_plus_schema'])} | {found(s['retrieval'])} |")

timing = []
for k, s in S.items():
 idx = f(s["index_ms"]["median"]) if "index_ms" in s else "—"
 warm = f(s["warm_search_ms"]["median"]) if "warm_search_ms" in s else "—"
 timing.append(f"| {labels[k]} | {idx} | {f(s['first_search_or_combined_call_ms']['median'])} | {warm} |")

t = S["targeted"]
o = d["overhead"]
sql = d["sqlite_instrumented"]
pg = d["pagination"]
c = d["control"]
small = d["small_log"]
rg = d["baselines"]["rg_diagnostic"]
sw = d["software"]

text = f"""# Benchmark de context-mode en Linux

Prueba ejecutada el 28 de diciembre de 2026 (hora de Nueva York, EST). No se publicó nada.

## Versión e instalación

- Repositorio: https://github.com/mksglu/context-mode
- Versión: **{sw['version']}**, etiqueta **{sw['tag']}**, commit **{sw['commit']}**.
- Licencia: **Elastic License 2.0 (Elastic-2.0)**. Es una licencia de código disponible con restricciones; no es una licencia open source aprobada por OSI.
- Requisitos: **Node.js >=24.15.0**. Se usó Node v24.24.0. Servidor MCP local por **stdio**: ~~node runtime/node_modules/context-mode/cli.mjs server --agent codex~~. No hizo falta Bun ni una API externa.
- Se instaló localmente el paquete oficial npm **context-mode@2.2.25**, sin instalar plugins ni modificar la configuración global de agentes.
- El archivo server.mjs del paquete npm coincide byte a byte con el de la etiqueta v2.2.25. SHA-256: ~~{sw['server_sha256']}~~.
- Los metadatos de npm indican gitHead ~~31c3f31904715e4820e76460a7a8beb90e0114e6~~, pero ese commit declara la versión 2.2.24. Por eso la referencia usada aquí es la etiqueta v2.2.25, verificada contra el archivo distribuido.
- La descripción de ctx_execute indica que ejecuta código **en el host como el usuario**. En esta versión, "sandbox" no debe interpretarse como una barrera de seguridad equivalente a una máquina virtual o un contenedor.

## Datos

- data/build-test.log: **{n(d['raw']['lines'])} líneas**, **{pair(d['raw'])}**, semilla **{m['seed']}**.
- SHA-256: ~~{d['raw']['sha256']}~~.
- El ruido es sintético e incluye mensajes informativos, advertencias y menciones benignas de la palabra "error".
- Los dos errores se obtuvieron ejecutando realmente el compilador de TypeScript y una prueba de Python que fallaban. Sus salidas están en data/actual-errors.json y el código en data/fixtures/.
  - Línea **1374**: ~~src/billing.ts(5,61): error TS2322: Type 'string' is not assignable to type 'number'.~~
  - Líneas **3816–3822**: fallo de ~~test_reserve_stock_decrements_exact_quantity~~, con traceback en ~~tests/test_inventory.py~~, línea 7, y ~~AssertionError: 6 != 7~~.

## Reducción de contexto

Tokens medidos con **tiktoken {d['tokenizer']['version']}**, codificación **o200k_base**. Cada componente se tokeniza por separado y luego se suman los conteos. Otros tokenizadores, como el de Claude, pueden dar cifras distintas.

"Devuelto" incluye la confirmación de ctx_index y la primera respuesta de búsqueda. En ctx_batch y ctx_execute es la única respuesta de la llamada. Se cuenta el texto decodificado que recibe el modelo, sin el sobre JSON-RPC.

| Escenario | Devuelto | Reducción bytes / tokens | Devuelto + esquema MCP | Reducción con esquema bytes / tokens | Errores recuperados |
|---|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

### Costo fijo de MCP

- tools/list: **{o['tool_count']} herramientas**, **{pair(o['tools_array_compact'])}**, serializando el array completo result.tools como JSON compacto.
- Respuesta JSON-RPC completa de tools/list: {pair(o['tools_list_full_jsonrpc'])}.
- Solo las definiciones de ctx_index y ctx_search: {pair(o['index_and_search_tools_only'])}. Esto es una medida alternativa; el servidor expuso las nueve.
- Instrucciones del servidor en initialize: {pair(o['initialize_instructions'])}.

Para la búsqueda dirigida ["TS2322", "FAIL"]:

| Concepto | Tamaño | Reducción bytes / tokens |
|---|---:|---:|
| Solo respuesta de búsqueda | {pair(t['search_response_only'])} | {red(t['reduction_percent']['search_response_only'])} |
| Indexado + búsqueda | {pair(t['payload'])} | {red(t['reduction_percent']['payload'])} |
| Anterior + esquema de todas las herramientas | {pair(t['totals']['payload_plus_schema'])} | {red(t['reduction_percent']['payload_plus_schema'])} |
| Anterior + solicitudes + instrucciones de inicialización | {pair(t['totals']['payload_schema_requests_instructions'])} | {red(t['reduction_percent']['payload_schema_requests_instructions'])} |

Las solicitudes se cuentan como los parámetros compactos de cada llamada (name y arguments). El log se indexó por ruta, por lo que su contenido completo no pasó por el contexto. Indexarlo mediante el parámetro content sí habría requerido enviar el texto completo.

El esquema se cuenta una vez. Algunos clientes cargan las herramientas bajo demanda o reutilizan caché; otros añaden instrucciones y skills propios. No se midieron los hooks ni las skills del plugin completo.

## ¿Recuperó los dos errores?

- **Búsqueda dirigida ["TS2322", "FAIL"]: sí.** Devolvió exactamente el error de TypeScript con archivo, línea y columna, y las 7 líneas completas del fallo de prueba, incluido el traceback y la diferencia 6 != 7. También incluyó líneas posteriores, pero omitió la línea inmediatamente anterior a cada error. El contexto fue suficiente para diagnosticar ambos fallos.
- **["TS2322", "AssertionError"]:** devolvió ambos diagnósticos, pero omitió la cabecera ~~FAIL: test_reserve_stock...~~. El nombre de la prueba seguía apareciendo en el traceback.
- **["error"]:** no devolvió ninguno de los dos errores en la primera página.
- **["error", "FAIL"], ctx_batch y ctx_execute genéricos:** devolvieron el fallo de prueba, pero no el error de compilación.
- **Lenguaje natural:** no devolvió ninguno de los dos.
- Las respuestas fueron idénticas en las 5 repeticiones de cada escenario.

Los identificadores como ~~build-test.log #30~~ son números de fragmento, **no números de línea del log**. Los errores conservaron las ubicaciones de sus propios archivos fuente.

### Paginación y control

- Se recorrieron las **{len(pg['pages'])} páginas** disponibles de la búsqueda ["error"], hasta que el servidor dejó de ofrecer otra página. Acumuló **{pair(pg['payload'])}** y no mostró ninguno de los dos errores. Una inspección de la base SQLite de una ejecución exploratoria confirmó que ambos errores sí estaban almacenados.
- Control adicional: se eliminaron las menciones benignas relacionadas con errores de **{n(c['changed_lines'])} líneas** de ruido, conservando los errores reales. Archivo: data/control-without-benign-error-words.log, SHA-256 ~~{c['sha256']}~~.
  - ["error"] encontró el error de compilación y la línea AssertionError, pero no el traceback de esa aserción.
  - ["TS2322", "FAIL"] encontró el error de compilación, pero cortó el segundo error en ~~Traceback (most recent call~~, sin mostrar el archivo ni la diferencia de la aserción.
  - Esto muestra que la recuperación depende tanto de la consulta como de dónde quedan los límites de los fragmentos.

## Tiempos

Cada escenario se ejecutó **5 veces**, cada vez con un servidor nuevo, un HOME temporal y una base vacía. No se limpió la caché del sistema operativo. Los tiempos MCP son de ida y vuelta medidos por el cliente. Las búsquedas repetidas son 5 llamadas adicionales dentro de la primera sesión de cada escenario.

| Escenario | Indexado MCP, mediana ms | Primera búsqueda o llamada combinada, mediana ms | Búsqueda repetida, mediana ms |
|---|---:|---:|---:|
{chr(10).join(timing)}

- Mediana global de indexado en 25 sesiones: **{f(d['timing']['index_all_fresh_sessions_ms']['median'])} ms** (mín. {f(d['timing']['index_all_fresh_sessions_ms']['min'])}, máx. {f(d['timing']['index_all_fresh_sessions_ms']['max'])}).
- Arranque del servidor + initialize: mediana **{f(d['timing']['server_start_and_initialize_ms']['median'])} ms**.
- El servidor guardó el log en **110 fragmentos**, con índices FTS5 de palabras y de trigramas; se verificó la existencia de las tablas virtuales fts5.

En **5 sesiones separadas** se instrumentó node:sqlite para medir las sentencias SQL. Estas mediciones no se mezclan con las anteriores:

- Inserciones FTS5: mediana **{f(sql['index']['fts_insert_ms']['median'])} ms**, 220 inserciones.
- Sentencias FTS5 durante la búsqueda dirigida: mediana **{f(sql['search']['fts_statement_ms']['median'])} ms**, 6 sentencias.
- La suma excluye preparación de sentencias, división en fragmentos, commits y escrituras del registro en otro hilo. El tiempo MCP completo es la cifra adecuada para el usuario.

## Comparación con ripgrep y archivo pequeño

- ~~rg -n -A 6 -e 'error TS[0-9]+' -e '^FAIL:' data/build-test.log~~: **{pair(rg)}**, reducción **{red(rg['reduction_percent'])}**, mediana **{f(rg['elapsed_ms']['median'])} ms**. Recuperó ambos errores completos. También es una consulta dirigida que supone conocer el formato de los errores.
- Un rg genérico de error o FAIL con contexto devolvió **{pair(d['baselines']['rg_generic'])}**.
- Archivo pequeño de 8 líneas que contiene solo los dos errores: original **{pair(small['raw'])}**; context-mode devolvió **{pair(small['payload'])}**, y con el esquema MCP llegó a **{pair(small['totals']['payload_plus_schema'])}**. En este caso aumentó el consumo.

## Conclusión y límites

La reducción de 98–99,4% es alcanzable en este log grande si solo se cuentan las respuestas. Con el esquema MCP incluido, la búsqueda dirigida redujo **{f(t['reduction_percent']['payload_plus_schema']['tokens'])}% de tokens** y **{f(t['reduction_percent']['payload_plus_schema']['bytes'])}% de bytes**. Una reducción alta no garantiza que la respuesta contenga todos los errores.

El README del proyecto presenta el 99,4% como la **mediana de bytes de salida ahorrados en 36 casos** de su propio benchmark del 1 de noviembre de 2026, con otra versión. Esta prueba usa un solo log y no reproduce todo ese conjunto.

No se ejecutó un modelo de lenguaje: las consultas fueron elegidas de antemano. Las consultas dirigidas conocen códigos o marcadores concretos, algo que un agente no siempre sabe antes de leer el log. No se probaron integraciones con hooks de Claude Code u otros agentes. La máquina compartía recursos con otras tareas, por lo que los tiempos pueden variar.

## Cierre

Se cerraron las **{d['shutdown']['sessions']} sesiones** cerrando stdin. No quedaron procesos del benchmark. El proceso devolvió código **1** al cerrar stdin; se observó el mismo código en todas las sesiones, después de completar correctamente las llamadas.

## Reproducción

~~~bash
cd /workspace/backlog-bench/context-mode
bash scripts/setup.sh
.venv/bin/python scripts/generate_data.py
.venv/bin/python scripts/run_benchmark.py
.venv/bin/python scripts/verify_results.py
.venv/bin/python scripts/write_report.py
.venv/bin/python scripts/render_images.py
~~~

La ejecución registrada usó el entorno Python existente de otro benchmark, con las mismas versiones fijadas en requirements.txt. El renderizado usa Playwright si está disponible (variable PLAYWRIGHT_MODULE) o, en su defecto, Chromium/Chrome headless.

## Archivos

- results/summary.json: métricas y definiciones.
- results/environment.txt: entorno.
- results/mcp/*.wire.jsonl: solicitudes y respuestas JSON-RPC literales, guardadas en el campo raw.
- results/mcp/*.sql.jsonl: trazas SQL de las sesiones instrumentadas.
- results/*.txt: respuestas decodificadas y salidas de ripgrep.
- results/tools-list.json: definiciones MCP.
- context-mode-chart.png y context-mode-terminal.png: imágenes de 1600 × 1000. La terminal es una recreación visual; los comandos y sus salidas exactas están en results/terminal-capture.json.
"""
text = text.replace("~~~", chr(96) * 3).replace("~~", chr(96))
(ROOT / "README.generated.md").write_text(text, encoding="utf-8")
print(ROOT / "README.generated.md")
