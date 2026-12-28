# VictoriaLogs MCP y Agent Skills: tokens en un incidente simulado

28 de diciembre de 2026 · [Filtro Digital](https://x.com/elfiltrotech)  
Referencia: [docs.victoriametrics.com/ai-tools](https://docs.victoriametrics.com/ai-tools/).

## Resumen

Montamos un **incidente simulado** de 10 minutos y le hicimos 11 consultas dirigidas a VictoriaLogs. Las respuestas sumaron **1.295 tokens**. Si además contamos las herramientas MCP, las instrucciones del servidor, la skill `victorialogs-query` y cada llamada, el contexto quedó en **10.191 tokens**. Los logs crudos de esa ventana ocupaban **1.318.153**: **−99,23 %**.

Con solo 5 herramientas (`MCP_DISABLED_TOOLS`) el total bajó a **7.575 tokens** (**−99,43 %**). En esos 1.295 tokens de respuesta ya se veía la causa plantada, `payments v2.4.1`: el pool de PostgreSQL pasó de 50 a 5 conexiones y payments acumuló 2.112 errores de agotamiento.

El ahorro viene de pedir a VictoriaLogs que filtre y agrupe, en vez de devolver línea por línea. No pasamos esas respuestas por un modelo de lenguaje, así que aquí no hay factura ni nota de calidad.

![Gráfica VictoriaLogs MCP](victorialogs-mcp-chart.png)

![Consola VictoriaLogs MCP](victorialogs-mcp-terminal.png)

La imagen de consola recrea comandos y salidas reales. No es una captura del escritorio.

## Versiones

| Binario Linux amd64 | Versión | Archivo .tar.gz (bytes) | Binario (bytes) | SHA-256 del binario |
|---|---|---:|---:|---|
| victoria-logs-prod | v1.57.0 | 13.146.821 | 25.216.656 | `f23e007c9ef0c844573ab9e5c6dbf95e2690787a05a00309d7a0067904f34987` |
| mcp-victorialogs | v1.12.0 | 20.607.888 | 36.071.898 | `ed5444646cf26a4cba91a35455a42abd8cb0929af1d6f5de61146080b24dbea2` |
| mcp-victoriametrics | v1.23.0 | 56.619.321 | 92.427.946 | `c058c2dbb00fe025d804bf8252258c25a2539a8ac853e9bc8d7403554e510338` |

Commits: mcp-victorialogs `5fa859b5ee9f4055a0341d559232dd63e817624c`, mcp-victoriametrics `e8003cb922dccdc81b0aa6c1ad2fec10aa05215f`, skills `e8b8e13b00b425036b74272f6906a5c3cd823991`.

Arrancamos `mcp-victoriametrics` solo para medir el tamaño de sus herramientas. No consultamos métricas.

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU. Python 3.13.5, tiktoken 0.14.0. El detalle está en [`results/environment.txt`](results/environment.txt).

## Dataset: incidente simulado

La carga es **sintética**. La generamos con semilla `20261228`.

- 75.000 líneas JSON, 22.276.322 bytes.
- SHA-256: `33c37f1a0b356ee5a1c6566579d8972187cfcb564ca552ac8fd535b17ff22aa9`.
- Servicios: auth, checkout, gateway, inventory, orders, payments.
- Periodo completo: 28 dic 2026, 14:00–15:00 UTC.
- Incidente simulado: 14:30–14:40 UTC, **12.501** líneas.
- Healthchecks: 20.704 en total y 1.812 durante el incidente.
- Causa plantada: payments v2.4.1 reduce el pool de PostgreSQL de 50 a 5 conexiones.
- Ingesta verificada: 75.000 líneas. Los conteos por servicio y nivel coinciden con el archivo original. La ingesta tardó 0,487 s.

Las consultas sacaron el despliegue, los 2.112 errores de agotamiento del pool en payments, los errores que llegaron a checkout y gateway, y una traza de cuatro eventos (`trace_id` `f77492323b1dc8d4`).

## Método de conteo

Contamos tokens con tiktoken: `o200k_base` como medida principal y `cl100k_base` como secundaria. Cada bloque de contenido se cuenta por separado. Un token, en estas tablas, es la unidad con la que partimos el texto para medirlo.

El **total de contexto estimado** suma las definiciones de herramientas, las instrucciones del servidor, los archivos de skills, el texto de las respuestas y el nombre y los argumentos de cada llamada.

En el escenario principal: 4.814 (definiciones) + 189 (instrucciones) + 3.150 (skill) + 743 (llamadas) + 1.295 (respuestas) = **10.191 tokens**.

## Baselines

| Medición | Tokens o200k_base | Tokens cl100k_base | Bytes UTF-8 |
|---|---:|---:|---:|
| Dataset completo (75.000 líneas) | 7.541.841 | 7.484.363 | 22.276.322 |
| Ventana del incidente, JSONL original (12.501 líneas) | 1.318.153 | 1.314.406 | 4.000.009 |
| grep de todos los errores del incidente (6.439 líneas) | 677.548 | 677.351 | 2.097.651 |
| grep de los primeros 100 errores | 10.574 | 10.571 | 32.579 |
| grep de una traza (4 líneas) | 437 | 437 | 1.345 |
| CLI: conteo por servicio y nivel | 112 | 112 | 363 |
| CLI: principales errores agrupados | 92 | 92 | 372 |
| CLI: eventos de despliegue | 89 | 89 | 286 |
| curl directo: conteo por servicio y nivel | 225 | 225 | 870 |

Los tres comandos locales que agrupan conteos suman **403 tokens**. Cubren menos pasos que las 11 consultas MCP y dan por hecho que ya tienes el archivo de la ventana del incidente.

Frente a un grep de todos los errores, el escenario principal baja un 98,50 %. Un grep de los primeros 100 errores usa 10.574 tokens, una cifra parecida, y no trae los conteos completos.

## Costo fijo de MCP

| Medición | Tokens o200k_base |
|---|---:|
| mcp-victorialogs: tools/list (13 herramientas) | 5.375 |
| mcp-victorialogs reducido: tools/list (5 herramientas) | 2.450 |
| mcp-victoriametrics: tools/list (16 herramientas) | 4.819 |
| mcp-victorialogs: definiciones para el modelo | 4.814 |
| mcp-victorialogs: instrucciones de initialize | 189 |

La variante reducida deja `query`, `hits`, `stream_field_names`, `stream_field_values` y `field_names`.

## Escenarios (o200k_base)

| Escenario | Contenido de respuestas | Skills | Total de contexto estimado | Total JSON-RPC + skills |
|---|---:|---:|---:|---:|
| MCP dirigido, sin skill | 1.295 | 0 | 7.041 | 8.353 |
| MCP dirigido + victorialogs-query | 1.295 | 3.150 | **10.191** | 11.503 |
| MCP + facets + 2 skills + agente de descubrimiento | 2.226 | 9.214 | 17.235 | 18.702 |
| Anterior + referencia API de VictoriaLogs | 2.226 | 12.675 | 20.696 | 22.163 |
| MCP con 5 herramientas + victorialogs-query | 1.295 | 3.150 | **7.575** | 8.578 |
| Solo una traza vía MCP, sin skill | 193 | 0 | 5.279 | 6.024 |
| Solo una traza vía MCP + skill | 193 | 3.150 | 8.429 | 9.174 |
| MCP query por defecto (1.000 líneas), sin skill | 148.590 | 0 | 153.636 | 163.373 |

Tener MCP no basta para ahorrar. La consulta por defecto devolvió 1.000 líneas y 148.590 tokens.

## Cuándo conviene cada opción

- **MCP + skill:** cuando hay miles de logs y el agente todavía no conoce el esquema. Conviene cargar solo las skills que hagan falta y apagar las herramientas que no se usen.
- **curl directo:** da las mismas agrupaciones si el agente ya conoce LogsQL o carga la skill de consulta.
- **grep/jq local:** sirve para una traza conocida o un archivo pequeño. El grep de la traza devolvió 437 tokens.

## Limitaciones

- Un solo incidente simulado, con mensajes repetitivos y una causa raíz clara.
- Las consultas iban programadas siguiendo las skills. No comparamos agentes autónomos en A/B.
- Los baselines crudos cuentan solo el contenido, sin prompts comunes ni instrucciones del sistema.
- Agrupar los logs en conteos oculta el detalle de cada línea. Por eso el flujo también recupera el primer error de payments y los cuatro logs de esa misma petición.
- Los tiempos de esta corrida no sirven como benchmark de latencia.
- No probamos métricas, trazas distribuidas ni VictoriaMetrics Cloud.
- Claude, Gemini y otros modelos pueden usar tokenizadores distintos de tiktoken.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/victorialogs-mcp
bash scripts/setup.sh
.venv/bin/python scripts/run_benchmark.py
.venv/bin/python scripts/write_report.py
.venv/bin/python scripts/render_chart.py
```

`setup.sh` verifica los checksums de los binarios y fija los commits. El dataset se regenera con `scripts/generate_data.py` y debe coincidir con el SHA-256 publicado. `scripts/write_report.py` escribe `README.generated.md` y deja este README como está.

## Verificación

```bash
sha256sum -c SHA256SUMS
```

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/environment.txt`](results/environment.txt)
- [`results/captures/`](results/captures/)
- [`results/baselines/`](results/baselines/)
- [`scripts/`](scripts/)
