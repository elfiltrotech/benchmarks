#!/usr/bin/env python3
"""Generate a Spanish report from recorded results."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results" / "summary.json").read_text())
b, s, t, ds = d["baselines"], d["scenarios"], d["tools"], d["dataset"]
main = s["mcp_targeted_query_skill"]
parts = []

def n(x):
    return f"{x:,}".replace(",", ".")

def p(x):
    return f"{x:.2f}".replace(".", ",")

def add(text):
    parts.append(text.strip("\n"))

def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    add("\n".join(lines))

def metrics(label, m):
    return [label, n(m["o200k_base"]), n(m["cl100k_base"]), n(m["chars"]), n(m["bytes"])]

H = ["Medición", "Tokens o200k_base", "Tokens cl100k_base", "Caracteres", "Bytes UTF-8"]

add("""
# VictoriaMetrics MCP y Agent Skills: benchmark de tokens

Prueba local del 28 de diciembre de 2026 con datos sintéticos y binarios oficiales.
Referencia: https://docs.victoriametrics.com/ai-tools/

## Conclusión
""")
add(f"""
Las 11 consultas dirigidas devolvieron **{n(main['response_content']['o200k_base'])} tokens**.
Incluyendo herramientas MCP, instrucciones del servidor, la skill `victorialogs-query` y las llamadas,
el total fue **{n(main['context_total']['o200k_base'])} tokens**, frente a
**{n(b['incident_window']['output']['o200k_base'])}** de los logs de la ventana del incidente:
**{p(main['reduction_percent']['incident_window']['o200k_base'])}% menos**.

El ahorro proviene de filtrar y agregar en VictoriaLogs. La API HTTP directa permite hacer las mismas
consultas sin cargar las definiciones de MCP. Para una búsqueda pequeña, grep local consume menos.
**No se ejecutó un LLM**: no se midieron costos facturados, calidad de respuestas ni la reducción de "slop".
""")

add("""
## Reproducir

Requisitos: Linux x86_64, Python 3, curl, git, jq, grep y bash.

```bash
cd /workspace/victoriametrics-mcp-bench
bash scripts/setup.sh   # opcional: reinstala las versiones fijadas
.venv/bin/python scripts/run_benchmark.py
.venv/bin/python scripts/write_report.py
.venv/bin/python scripts/render_chart.py
```

`setup.sh` verifica los checksums de los binarios y fija los commits de los repositorios.
El benchmark elige un puerto libre en `127.0.0.1`, usa almacenamiento temporal y detiene sus procesos
en un bloque `finally`. Usa `-retentionPeriod=100y` para poder repetir el dataset con fechas fijas.
tiktoken puede necesitar descargar sus vocabularios la primera vez.
El gráfico usa Playwright para Node si está disponible (`PLAYWRIGHT_MODULE` permite indicar su ruta);
si no, intenta Chrome/Chromium headless.

## Entorno e instalación

Detalles en `results/environment.txt`.
""")
table(["Binario Linux amd64", "Versión", "Descarga .tar.gz (bytes)", "Binario extraído (bytes)"],
 [[k,v["version"],n(v["archive_bytes"]),n(v["binary_bytes"])] for k,v in d["versions"]["binaries"].items()])
add("""
- Los binarios precompilados no necesitan Docker ni Go. Compilar los servidores MCP desde código requiere Go 1.26+.
- `mcp-victorialogs` necesita una instancia de VictoriaLogs indicada con `VL_INSTANCE_ENTRYPOINT`, o configuración de VictoriaMetrics Cloud. El transporte predeterminado es stdio.
- `mcp-victoriametrics` necesita `VM_INSTANCE_ENTRYPOINT` y `VM_INSTANCE_TYPE` (aquí `single`). Solo se inicializó para medir sus herramientas; no se consultaron métricas.
- Instalación de skills: `npx skills add VictoriaMetrics/skills`, o una sola con `--skill victorialogs-query`.
- Los MCP incluyen documentación vectorial. Su README indica que esto consume recursos y permite desactivarla con `MCP_DISABLED_TOOLS=documentation`.

## Dataset e ingesta
""")
add(f"""
- Semilla: {ds['seed']}.
- {n(ds['lines'])} líneas JSON, {n(b['full_dataset']['output']['bytes'])} bytes.
- SHA-256: `{ds['sha256']}`.
- Servicios: {', '.join(ds['services'])}.
- Periodo completo: 28 dic 2026, 14:00–15:00 UTC (09:00–10:00 EST).
- Incidente: 14:30–14:40 UTC (09:30–09:40 EST), {n(ds['incident_lines'])} líneas.
- Healthchecks: {n(ds['healthchecks'])} en total y {n(ds['incident_healthchecks'])} durante el incidente.
- Causa plantada: payments v2.4.1 reduce el pool de PostgreSQL de 50 a 5 conexiones. Aparecen consultas lentas, agotamiento del pool y errores propagados a checkout y gateway. Hay además errores de fondo en auth e inventory.
- Ingesta verificada: {n(ds['ingested_lines'])} líneas. Los conteos por servicio y nivel coinciden con el archivo original, tanto en el dataset completo como en la ventana del incidente.

Las consultas recuperaron el despliegue, 2.112 errores de agotamiento del pool en payments,
los errores propagados y una traza de cuatro eventos.
""")

add("""
## Método de conteo

Se tokeniza cada contenido con tiktoken `o200k_base` (principal) y `cl100k_base` (secundario),
incluyendo los saltos de línea. Los totales suman contenidos tokenizados por separado.
Claude, Gemini y otros modelos pueden usar tokenizadores diferentes.

El **total de contexto estimado** suma las definiciones de herramientas (nombre, descripción e `inputSchema`),
las instrucciones del servidor, los archivos completos de las skills, el texto decodificado de las respuestas
y el nombre y argumentos de cada llamada.

El **total JSON-RPC** suma la solicitud y respuesta de `tools/list`, la respuesta de `initialize`,
todas las solicitudes y respuestas de las consultas y las skills. Incluye envoltura y escape JSON
que normalmente no llegan íntegros al modelo.

Cada cliente decide qué entrega al modelo. Algunos cargan herramientas bajo demanda o usan caché.
No se cuentan respuestas generadas por un modelo, reintentos ni el reenvío del historial en turnos sucesivos.

## Baselines
""")
names = {
"full_dataset":"Dataset completo (75.000 líneas)",
"incident_window":"Ventana del incidente, JSONL original (12.501 líneas)",
"grep_errors":"grep de todos los errores del incidente (6.439 líneas)",
"grep_errors_first_100":"grep de los primeros 100 errores",
"grep_trace":"grep de una traza (4 líneas)",
"cli_service_level":"CLI: conteo por servicio y nivel",
"cli_top_errors":"CLI: principales errores agrupados",
"cli_deployments":"CLI: eventos de despliegue",
"curl_service_level":"curl directo: conteo por servicio y nivel",
}
table(H,[metrics(names[k],v["output"]) for k,v in b.items()])
add(f"""
Los tres comandos locales de agregación suman **{n(d['cli_aggregation_total']['o200k_base'])} tokens**,
incluyendo comandos y salidas. Cubren menos pasos que las 11 consultas MCP y presuponen que ya existe
el archivo extraído de la ventana del incidente. Los comandos exactos están en `results/summary.json`,
sección `baselines`.

## Costo fijo de MCP
""")
tl=t["mcp-victorialogs"]
table(H,
 [metrics(f"{k}: tools/list ({v['tool_count']} herramientas)",v["tools_list_response"]) for k,v in t.items()]
 + [metrics("mcp-victorialogs: definiciones para el modelo",tl["model_tool_definitions"]),
    metrics("mcp-victorialogs: instrucciones de initialize",tl["initialize_instructions"])])
add("""
La variante reducida conserva `query`, `hits`, `stream_field_names`, `stream_field_values` y `field_names`;
las demás se desactivan con `MCP_DISABLED_TOOLS`.

## Escenarios
""")
sn={
"mcp_targeted_no_skill":"MCP dirigido, sin cargar skill",
"mcp_targeted_query_skill":"MCP dirigido + victorialogs-query",
"mcp_targeted_two_skills":"MCP + facets + 2 skills + agente de descubrimiento de logs",
"mcp_targeted_all_relevant_references":"Anterior + referencia API de VictoriaLogs",
"mcp_reduced_query_skill":"MCP con 5 herramientas + victorialogs-query",
"mcp_small_trace_no_skill":"Solo una traza vía MCP, sin skill",
"mcp_small_trace_query_skill":"Solo una traza vía MCP + skill",
"mcp_default_raw_no_skill":"MCP query por defecto (1.000 líneas), sin skill",
}
table(["Escenario (o200k_base)","Contenido de respuestas","Skills","Total de contexto estimado","Total JSON-RPC + skills"],
 [[sn[k]]+[n(v[a]["o200k_base"]) for a in ["response_content","skills_size","context_total","jsonrpc_total"]] for k,v in s.items()])
add(f"""
Desglose del escenario principal: {n(main['tool_definitions']['o200k_base'])} tokens de definiciones
+ {n(main['server_instructions']['o200k_base'])} de instrucciones del servidor
+ {n(main['skills_size']['o200k_base'])} de la skill
+ {n(main['model_tool_calls']['o200k_base'])} de llamadas
+ {n(main['response_content']['o200k_base'])} de respuestas
= **{n(main['context_total']['o200k_base'])} tokens**.

Frente a grep de todos los errores, la reducción es del
{p(main['reduction_percent']['grep_errors']['o200k_base'])}%.
En cambio, grep de los primeros 100 errores usa {n(b['grep_errors_first_100']['output']['o200k_base'])} tokens,
una cantidad similar al escenario principal, pero esa muestra no ofrece conteos completos.

## Llamadas MCP capturadas
""")
table(["Llamada","Herramienta","Tokens solicitud JSON-RPC","Tokens respuesta JSON-RPC","Tokens contenido","Caracteres respuesta","Bytes respuesta"],
 [[f"`{k}`",f"`{v['tool']}`",n(v["request"]["o200k_base"]),n(v["response"]["o200k_base"]),n(v["content"]["o200k_base"]),n(v["response"]["chars"]),n(v["response"]["bytes"])] for k,v in d["calls"].items()])
add(f"""
`stats_query` devuelve formato Prometheus y ocupa más que la misma agregación mediante `query`.
Las respuestas HTTP directas de las 11 consultas principales suman
**{n(d['direct_http_workflow_responses']['o200k_base'])} tokens**.
Algunas respuestas difieren únicamente en el orden de los resultados.
MCP aplica un límite predeterminado de 1.000 líneas a `query`; la API HTTP directa sin `limit`
puede devolver más datos.

## Skills
""")
table(H,[metrics("`"+k.removeprefix("plugins/")+"`",v["full"]) for k,v in d["skills"].items()
 if k.endswith("/SKILL.md") or "logs-discovery.md" in k or "victorialogs-query/references" in k])
add(f"""
El frontmatter de todos los `SKILL.md` suma {n(d['all_skill_frontmatter']['o200k_base'])} tokens o200k_base.
Es una aproximación al costo inicial de un cliente que solo mantiene metadatos hasta activar una skill.

Las skills revisadas están escritas para **curl y la API HTTP**, no específicamente para MCP.
El benchmark adaptó sus recomendaciones a las herramientas MCP.

Reglas concretas:
- Descubrir campos de stream y nombres reales antes de consultar.
- Enviar siempre un intervalo temporal, mediante `start`/`end` o `_time`, sin combinar ambos métodos.
- Usar filtros de stream, filtrar primero por palabras o frases y seleccionar columnas con `fields`.
- Agregar con `stats` y agrupar mensajes repetidos con `collapse_nums`.
- Probar una hipótesis a la vez; detenerse después de tres hipótesis fallidas.
- No interpretar un resultado vacío como prueba de que no existe un problema.
- Correlacionar al menos dos tipos de señales antes de confirmar la causa raíz. Esta prueba solo contiene logs y no completa esa correlación.
- MetricsQL: descubrir métricas y etiquetas, limitar las series y agregar, por ejemplo con `sum(rate(...))`. La investigación recomienda consultas instantáneas antes que consultas de rango. La skill de métricas es principalmente una referencia de endpoints curl.

## Cuándo conviene cada opción

- **MCP + skill:** investigar miles de logs cuando el agente no conoce el esquema. Conviene cargar solo las skills necesarias y desactivar herramientas que no se usen.
- **MCP sin agregar:** MCP no garantiza ahorro por sí solo. La consulta predeterminada devolvió 1.000 líneas y {n(d['calls']['mcp_default_raw_query']['content']['o200k_base'])} tokens.
- **curl directo:** ofrece las mismas agregaciones si el agente conoce LogsQL o carga la skill de consulta.
- **grep/jq local:** conviene para una traza conocida o un archivo pequeño. grep de la traza devolvió {n(b['grep_trace']['output']['o200k_base'])} tokens; MCP con skill usó {n(s['mcp_small_trace_query_skill']['context_total']['o200k_base'])}. Si MCP ya está cargado, su costo fijo se reparte entre más consultas.

## Limitaciones

- Un solo incidente sintético, con mensajes repetitivos y una causa raíz clara.
- Consultas programadas siguiendo las skills; no hubo una comparación A/B entre agentes autónomos con y sin skills.
- Los baselines crudos cuentan solo el contenido, sin prompts comunes ni instrucciones del sistema.
- Agrupar los logs en conteos oculta el detalle de cada línea. Por eso el flujo también recupera el primer error de payments y los cuatro logs de esa misma petición.
- Los tiempos registrados corresponden a una sola ejecución local y no son un benchmark de latencia.
- No se probaron datos de métricas, trazas distribuidas ni VictoriaMetrics Cloud.

## Archivos

- `scripts/`: generación, cliente MCP, benchmark, instalación, informe y gráfico.
- `data/logs.jsonl`: dataset generado.
- `results/summary.json`: todas las mediciones.
- `results/environment.txt`: entorno, versiones, hashes y cierre de procesos.
- `results/captures/*.wire.jsonl`: cada mensaje JSON-RPC enviado y recibido, conservado literalmente en el campo `raw`.
- `results/captures/content/` y `results/captures/direct_http/`: contenido MCP decodificado y respuestas HTTP directas.
- `results/baselines/`: salidas de los baselines.
- `victoriametrics-mcp-chart.html` y `victoriametrics-mcp-chart.png`: gráfico de 1600×1000.

## Consultas ejecutadas
""")
for k,v in d["calls"].items():
    add(f"**{k}** — `{v['tool']}`\n\n```\n{json.dumps(v['arguments'],ensure_ascii=False)}\n```")

(ROOT/"README.generated.md").write_text("\n\n".join(parts)+"\n",encoding="utf-8")
print(ROOT/"README.generated.md")
