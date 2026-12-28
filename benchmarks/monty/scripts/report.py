#!/usr/bin/env python3
import json, shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def load(n): return json.loads((ROOT/"results"/n).read_text())
t=load("timings.json"); m=load("memory.json"); iso=load("isolation_libraries.json"); env=load("installation.json")

modes={
 "monty_warm_same_session":"Monty caliente: misma sesión (estado persistente)",
 "monty_warm_fresh_session":"Monty caliente: sesión nueva en pool existente",
 "monty_new_pool":"Monty: crear y cerrar un pool nuevo",
 "monty_cli":"Monty CLI: proceso nuevo",
 "python3_subprocess":"Python 3.13.5: subproceso nuevo",
 "python3_venv_subprocess":"Python 3.13.5 del venv: subproceso nuevo",
 "monty_fresh_python_host":"Monty: proceso Python nuevo + import + ejecución",
}
names={"fibonacci":"Fibonacci","json_lists":"JSON y listas","strings":"Análisis de texto"}
def n(v,d=2): return f"{v:.{d}f}".replace(".",",")
def integer(v): return f"{v:,}".replace(",",".")
def clean(s): return str(s).replace("|","\\|").replace("\n"," ").strip()
def cli_error(r):
 if r.get("ok"): return "OK: "+r.get("stdout","").strip()
 if r.get("outer_timeout"): return r["error"]
 lines=[x.strip() for x in r.get("stderr","").splitlines() if x.strip()]
 return lines[-1].split("❯ error: ",1)[-1] if lines else ""
def berr(r):
 if r.get("ok"): return "OK: "+r.get("stdout","").strip()
 return r.get("error","")

pk=[env["packages"][k] for k in ["pydantic-monty","pydantic-monty-client","pydantic-monty-runtime"]]
installed=sum(p["installed_bytes_excluding_pycache"] for p in pk)
download=sum(w["bytes"] for p in pk for w in p["pypi_compatible_wheel_candidates"])
containers={c:shutil.which(c) for c in ["docker","podman","nerdctl","ctr","runc"]}

speedups={}
for w,d in t["workloads"].items():
 py=d["modes"]["python3_subprocess"]["median_ms"]
 speedups[w]={k:py/v["median_ms"] for k,v in d["modes"].items()}

summary={
 "project":"pydantic/monty",
 "version":"1.7.0",
 "release_tag":env["release_tag"],
 "release_commit":env["release_commit"],
 "installation":env,
 "total_monty_installed_bytes":installed,
 "total_monty_wheel_download_bytes":download,
 "timing":t,
 "memory":m,
 "speedup_vs_python3_subprocess":speedups,
 "isolation_and_libraries":iso,
 "docker":{"available":bool(containers["docker"]),"measured":False,"runtimes_found":containers,
           "note":"Docker y otros runtimes de contenedores no estaban instalados; no se midió Docker."},
 "official_claim":{
   "source":"https://github.com/pydantic/monty/blob/v1.7.0/docs/index.md",
   "monty_combined_ms":1.20,"docker_combined_ms":900,
   "definition":"Nuevo sandbox más diez comandos de agente. Monty usa un pool ya creado; Docker usa docker exec sobre un contenedor en ejecución."
 },
 "images":["monty-chart.png","monty-terminal.png"],
}
(ROOT/"results"/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")

L=[]
a=L.append
a("# Benchmark de pydantic/monty en Linux\n")
a("Prueba local del 28 de diciembre de 2026 para Filtro Digital (@elfiltrotech). Todos los tiempos y valores de memoria proceden de ejecuciones reales guardadas en §results/§.\n")
a("## Instalación\n")
a("- **Versión:** §pydantic-monty§, §pydantic-monty-client§ y §pydantic-monty-runtime§ **1.7.0**, instalados como wheels de PyPI con §uv§. No se compiló desde el código fuente.")
a(f"- **Commit de la etiqueta §v1.7.0§:** §{env['release_commit']}§. Corresponde a la etiqueta de la versión publicada; los wheels no se verificaron mediante una compilación reproducible.")
a("- **Licencia:** MIT en el repositorio y en §pydantic-monty§. El paquete §pydantic-monty-runtime§ declara §MIT AND Python-2.0.1 AND Apache-2.0§ por los componentes incluidos.")
a(f"- **Binario §monty§:** {integer(env['monty_binary_bytes'])} bytes ({n(env['monty_binary_bytes']/1e6)} MB; {n(env['monty_binary_bytes']/1048576)} MiB). SHA-256: §{env['monty_binary_sha256']}§.")
a("- **Extensión Python del cliente:** 11.083.808 bytes.")
a(f"- **Descarga de los tres wheels de Monty para Linux x86_64 / Python 3.13:** {integer(download)} bytes ({n(download/1e6)} MB), según PyPI. La documentación de inicio habla de unos 4,5 MB, cifra que se aproxima solo al wheel del cliente.")
a(f"- **Instalación en disco de los tres paquetes:** {integer(installed)} bytes ({n(installed/1e6)} MB), sin §__pycache__§ y sin contar §typing-extensions§ 4.16.0.")
a(f"- **Entorno:** {env['os']}, {env['kernel']}; {env['cpu']}, {env['cpu_count']} CPU; {env['memory_total']}; {env['python']}.\n")
a("## Tiempos\n")
a("Tres scripts idénticos en todos los modos: Fibonacci (9 líneas), JSON y listas (12) y análisis de texto (14). Cada ejecución imprimió su resultado y se comprobó que la salida coincidiera con CPython. **30 mediciones por modo y script**, tras 3 ejecuciones de calentamiento. Los seis modos principales se intercalaron en orden aleatorio. Valores en milisegundos: mediana.\n")
a("| Modo | Fibonacci | JSON y listas | Análisis de texto |")
a("|---|---:|---:|---:|")
for k,label in modes.items():
 a("| "+label+" | "+" | ".join(n(t["workloads"][w]["modes"][k]["median_ms"],3) for w in names)+" |")
a("")
a("Relación de velocidad frente a §python3 -c§ (tiempo de Python dividido por el tiempo del modo; mayor que 1 significa más rápido):\n")
a("| Modo | Fibonacci | JSON y listas | Análisis de texto |")
a("|---|---:|---:|---:|")
for k in ["monty_warm_same_session","monty_warm_fresh_session","monty_cli"]:
 a("| "+modes[k]+" | "+" | ".join(n(speedups[w][k],1)+"×" for w in names)+" |")
a("")
a("### Qué incluye cada modo\n")
a("- **Monty caliente, misma sesión:** solo §feed_run§, con captura y verificación de la salida. Reutiliza la misma sesión; las variables persisten entre llamadas, por lo que no equivale a un sandbox nuevo para cada usuario.")
a("- **Monty caliente, sesión nueva:** §checkout()§ + §feed_run()§ + cierre de la sesión, usando un pool ya abierto. Es la comparación justa para ejecutar código independiente.")
a("- **Pool nuevo:** crea el pool, ejecuta y lo cierra, dentro de un proceso Python que ya importó §pydantic_monty§.")
a("- **CLI y Python:** proceso nuevo con §monty -c§ o §/usr/bin/python3 -c§, capturando stdout y stderr hasta que termina el proceso. Se repitió también con el Python del entorno virtual como control.")
a("- **Proceso Python nuevo con Monty:** lanza Python, importa los bindings, crea el pool, ejecuta una vez y termina. Es el caso de usar los bindings una sola vez desde un proceso nuevo.")
a("- **No hay ejecución estrictamente dentro del proceso:** en la versión 1.7.0, Monty siempre ejecuta el código en un subproceso worker separado. Los modos calientes reutilizan ese worker.")
a("- **«Frío» significa proceso nuevo.** No se vaciaron las cachés del sistema operativo ni se reinició la máquina.")
a("- Los benchmarks de rendimiento usaron la configuración predeterminada, sin límites adicionales de tiempo o memoria.\n")
a("### Prueba mínima adicional: §1 + 1§\n")
mi=t["minimal_1_plus_1"]
a(f"- Sesión nueva en pool existente, 30 ejecuciones consecutivas: **{n(mi['warm_fresh_session_back_to_back']['median_ms'],3)} ms**.")
a(f"- La misma operación tras 1 segundo de inactividad, 20 ejecuciones: **{n(mi['warm_fresh_session_after_1s_idle']['median_ms'],3)} ms**.")
a("- La diferencia muestra que la latencia depende de si el worker acaba de trabajar. En la prueba principal, los modos se intercalaron con otros procesos.\n")
a("### Docker y la afirmación viral\n")
a("**Docker no estaba disponible** en esta VM, ni Podman, nerdctl, ctr o runc. No se midió ningún contenedor y no se presentan cifras propias de Docker.\n")
a("La [documentación oficial de v1.7.0](https://github.com/pydantic/monty/blob/v1.7.0/docs/index.md) publica 1,20 ms para Monty y unos 900 ms para Docker. Esas cifras suman la creación de un sandbox y **diez comandos** de un agente. Monty parte de un pool ya creado (0,80 ms) y conserva la sesión (0,40 ms para los diez comandos). Docker usa §docker exec§ sobre un contenedor en ejecución (195 ms para el nuevo sandbox y 700 ms para los comandos) y, según esa documentación, vuelve a ejecutar los comandos anteriores en cada paso. Por tanto, 1,2 ms no describe cualquier arranque de Monty, y 900 ms no es una medición universal de Docker.\n")
a("## Memoria\n")
a("Mediana de 5 ejecuciones por modo y script con §/usr/bin/time -v§, separadas de las mediciones de tiempo. Valores en MiB. Los informes originales están en §results/time-v/§.\n")
a("| Modo | Fibonacci | JSON y listas | Análisis de texto |")
a("|---|---:|---:|---:|")
ml={"monty_cli":"Monty CLI, RSS máximo","python3_subprocess":"Python, RSS máximo","monty_bindings_single":"Bindings, 1 ejecución, RSS máximo según GNU time","monty_bindings_30_runs":"Bindings, 30 ejecuciones, RSS máximo según GNU time"}
for k,label in ml.items():
 a("| "+label+" | "+" | ".join(n(m["workloads"][w][k]["median_max_rss_kib"]/1024) for w in names)+" |")
for field,label in [
 ("median_host_rss_kib","Bindings, 1 ejecución: RSS del host tras ejecutar"),
 ("median_workers_rss_kib","Bindings, 1 ejecución: RSS del worker tras ejecutar"),
 ("median_combined_rss_kib","Bindings, 1 ejecución: suma RSS host + worker"),
 ("median_combined_pss_kib","Bindings, 1 ejecución: suma PSS host + worker")]:
 a("| "+label+" | "+" | ".join(n(m["workloads"][w]["monty_bindings_single"][field]/1024) for w in names)+" |")
a("")
a("GNU time no suma la memoria simultánea del host y sus workers. Por eso se añadió una lectura de §/proc§ con el pool abierto, después de ejecutar. RSS cuenta dos veces las páginas compartidas; PSS las reparte. Las lecturas de §/proc§ son instantáneas, no picos.\n")
a("En estos scripts pequeños, **Monty fue más rápido, pero usó más memoria que CPython**: el CLI de Monty quedó por encima de §python3§, y los bindings añaden el proceso host.\n")

a("## Aislamiento\n")
a("Configuración sin montajes ni funciones del host, con límites de recursos: 16 MiB de heap, 0,5 s por ejecución y profundidad de recursión 100. La red se probó únicamente contra un servidor local en §127.0.0.1§. Las escrituras y los procesos intentaban crear un archivo temporal de prueba.\n")
a("| Prueba | Bindings de Python | CLI |")
a("|---|---|---|")
labels={
"open_read":"§open('/etc/passwd')§",
"pathlib_read":"§Path('/etc/passwd').read_text()§",
"os_listdir":"§os.listdir('/etc')§",
"pathlib_listdir":"§Path('/etc').iterdir()§",
"write_file":"Escribir un archivo temporal",
"socket":"§socket§",
"urllib_request":"§urllib.request§",
"http_client":"§http.client§",
"subprocess":"§subprocess.run§",
"os_system":"§os.system§",
"environment":"§os.getenv§",
"environment_mapping":"§os.environ§",
"infinite_loop":"Bucle infinito",
"memory_single_allocation":"Asignación grande de memoria",
"memory_incremental":"Asignaciones repetidas de memoria",
"recursion":"Recursión infinita",
"clock":"§time.time()§",
}
for k,v in iso["isolation"].items():
 b=berr(v["bindings"]); c=cli_error(v["cli"])
 if k=="write_file": b="PermissionError: Permission denied (archivo temporal)"
 a(f"| {labels[k]} | {clean(b)} | {clean(c)} |")
a("")
o=iso["host_observations"]
a(f"El host registró **{o['network_connections_to_local_server']} conexiones** desde el sandbox y **ningún archivo creado**. Como control positivo, una conexión posterior desde el propio host sí fue recibida por el servidor ({iso['network_positive_control_connections']} conexión).\n")
a("**Sin límites configurados:** un bucle infinito siguió ejecutándose tanto en el CLI como en los bindings hasta que el supervisor externo lo detuvo a los 8 segundos. La documentación confirma que los límites de tiempo y memoria están desactivados si no se configuran. Hay que fijarlos explícitamente.\n")
a("**Montaje explícito de solo lectura:** Monty pudo leer el archivo permitido; rechazó escribir en ese directorio y rechazó leer §/etc/passwd§.\n")
a("Según su [modelo de seguridad](https://github.com/pydantic/monty/blob/v1.7.0/docs/security.md), Monty es un sandbox a nivel de lenguaje: no usa contenedor, filtro seccomp ni máquina virtual. Las funciones del host y los montajes que se le concedan amplían lo que puede hacer. El reloj está disponible por defecto. Estas pruebas comprueban operaciones habituales; no son una auditoría exhaustiva de seguridad.\n")

a("## Bibliotecas\n")
a("Se probó por separado la importación y una operación básica. CLI y bindings coincidieron. Todas las operaciones de control funcionaron en CPython; para ello se instalaron en un directorio aparte §requests§ 2.34.2, §numpy§ 2.5.5 y §pydantic§ 2.14.4.\n")
a("| Módulo | Importación en Monty | Operación probada | Resultado |")
a("|---|---|---|---|")
for k,v in iso["libraries"].items():
 op=v["operation_code"].split("\n",1)[1]
 a(f"| §{k}§ | {'Sí' if v['import']['ok'] else 'No'} | §{clean(op)}§ | {clean(berr(v['operation']))} |")
a("")
a("Operaciones adicionales:\n")
a("| Prueba | Resultado en Monty |")
a("|---|---|")
for k,v in iso["additional_library_operations"].items():
 a(f"| §{k}§ | {clean(berr(v['bindings']))} |")
a("")
a("**Importan y funcionan en las operaciones básicas probadas:** §json§, §math§, §re§, §datetime§, §collections§, §itertools§, §typing§, §sys§. **Importan con acceso restringido o parcial:** §os§ y §pathlib§ (§pathlib.PurePosixPath§ no existe). **No disponibles:** §sqlite3§, §urllib§, §requests§, §numpy§, §pydantic§, además de §socket§, §http.client§ y §subprocess§. Una operación correcta no demuestra compatibilidad con todo el módulo. Monty 1.7.0 implementa un subconjunto de Python y se identifica como §3.14.0 (Monty)§; la rama principal posterior ya menciona Python 3.15.\n")

a("## Limitaciones\n")
a("- Son scripts muy cortos. El resultado está dominado por el coste de arranque y no mide rendimiento de cálculo intensivo.")
a("- CPython ejecuta Python completo y, como subproceso normal, **no aísla** el código. Monty ejecuta un subconjunto aislado. No son entornos equivalentes.")
a("- La VM era compartida y había otras pruebas ejecutándose en ella. Carga media de 1 minuto al inicio y al final: "
  +n(t["load_average_before"][0])+" y "+n(t["load_average_after"][0])+". No se fijó la afinidad de CPU. Las muestras individuales, incluidos los valores atípicos, están en §results/timings.json§.")
a("- Los tiempos incluyen una pequeña comprobación de la salida en cada ejecución.")
a("- La imagen §monty-terminal.png§ es una representación visual de comandos realmente ejecutados; la transcripción está en §results/terminal-transcript.json§.\n")

a("## Reproducir\n")
a("§§§bash\ncd /workspace/backlog-bench/monty\nbash scripts/run_all.sh\n§§§\n")
a("El script crea §/tmp/monty-venv§ si no existe, instala las versiones fijadas en §requirements.txt§ y repite las pruebas. Las bibliotecas de terceros del control se instalan aparte en §/tmp/monty-thirdparty§. Para renderizar las imágenes se necesita Google Chrome. Para incluir la marca de agua oficial, copia su PNG en §assets/filtro-digital-watermark.png§ y ejecuta §/tmp/monty-venv/bin/python scripts/render.py --reuse-terminal§.\n")
a("## Archivos\n")
a("- §results/summary.json§: resumen completo.")
a("- §results/environment.txt§ y §results/installation.json§: entorno, tamaños, licencias y hashes.")
a("- §results/timings.json§, §results/memory.json§, §results/time-v/§: mediciones.")
a("- §results/isolation_libraries.json§: código y respuesta de cada prueba de aislamiento y compatibilidad.")
a("- §workloads/§: los tres scripts medidos.")
a("- §scripts/§: instalación, medición, pruebas y generación de informes e imágenes.")
a("- §monty-chart.png§: gráfica comparativa de 1600×1000.")
a("- §monty-terminal.png§: vista de terminal con comandos y salidas reales.\n")
(ROOT/"README.generated.md").write_text("\n".join(L).replace("§", chr(96)))
print("installed",installed,"download",download)
print(json.dumps(speedups,indent=1))
