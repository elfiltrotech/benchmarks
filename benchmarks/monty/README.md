# Monty: sandbox de Python en Linux

Corrimos esta prueba el 28 de diciembre de 2026 para Filtro Digital ([@elfiltrotech](https://x.com/elfiltrotech)).

## Resumen

Monty 1.7.0 ejecutó tres scripts cortos más rápido que un subproceso nuevo de CPython cuando reutilizó el worker. Un sandbox, aquí, es un entorno aislado para correr código. Con una sesión nueva en un pool ya abierto, las medianas fueron **0,584 ms**, **0,527 ms** y **0,453 ms**, frente a **11,981 ms**, **19,432 ms** y **11,335 ms** de `python3 -c`.

En estos scripts, Monty usó más memoria que CPython. El aislamiento bloqueó archivos, red y subprocesos en las pruebas realizadas, siempre que se configuraron límites. Docker no estaba disponible en esta máquina de pruebas; no hay medición local de contenedores.

![Gráfica Monty](monty-chart.png)

![Consola Monty](monty-terminal.png)

## Instalación

- Paquetes: `pydantic-monty`, `pydantic-monty-client` y `pydantic-monty-runtime` **1.7.0**, wheels de PyPI instalados con `uv`
- Commit de la etiqueta `v1.7.0`: `46a2daa8a6273216bd3969d23576bfcfa998b460`
- Licencia: MIT en el repositorio y en `pydantic-monty`. `pydantic-monty-runtime` declara `MIT AND Python-2.0.1 AND Apache-2.0`
- Binario `monty`: 36.355.056 bytes. SHA-256: `8b82cdca3d0caf1be04df071f4fa349e7d033cff83393cc7fc850ac2b59fd4ba`
- Descarga de los tres wheels Linux x86_64 / Python 3.13: 21.959.190 bytes
- Instalación en disco: 48.583.848 bytes, sin `__pycache__`

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU. Python 3.13.5. Detalle en [`results/environment.txt`](results/environment.txt).

## Tiempos

Cargas **sintéticas**: Fibonacci (9 líneas), JSON y listas (12) y análisis de texto (14). Cada ejecución comprobó que la salida coincidiera con CPython. **30 mediciones** por modo y script, tras 3 calentamientos. Medianas en milisegundos.

| Modo | Fibonacci | JSON y listas | Análisis de texto |
|---|---:|---:|---:|
| Monty caliente: misma sesión | 0,453 | 0,450 | 0,370 |
| Monty caliente: sesión nueva en pool existente | 0,584 | 0,527 | 0,453 |
| Monty: crear y cerrar un pool nuevo | 2,740 | 3,078 | 2,708 |
| Monty CLI: proceso nuevo | 2,240 | 2,547 | 2,207 |
| Python 3.13.5: subproceso nuevo | 11,981 | 19,432 | 11,335 |
| Python 3.13.5 del venv: subproceso nuevo | 11,725 | 19,805 | 11,101 |
| Monty: proceso Python nuevo + import + ejecución | 78,469 | 79,262 | 79,720 |

Valores exactos en [`results/summary.json`](results/summary.json): sesión nueva Fibonacci `0.583677` ms; Python Fibonacci `11.981478` ms.

La comparación justa para código independiente es la sesión nueva en un pool ya abierto. La misma sesión reutiliza estado y no equivale a un sandbox nuevo para cada usuario.

«Frío» significa proceso nuevo. No vaciamos las cachés del sistema.

### Prueba mínima `1 + 1`

- Sesión nueva, 30 ejecuciones: **0,093 ms**
- Tras 1 segundo de inactividad, 20 ejecuciones: **0,554 ms**

## Docker y la cifra publicada

Docker, Podman, nerdctl, ctr y runc no estaban disponibles. No medimos ningún contenedor.

La [documentación de v1.7.0](https://github.com/pydantic/monty/blob/v1.7.0/docs/index.md) publica 1,20 ms para Monty y unos 900 ms para Docker. Esas cifras suman la creación de un sandbox y diez comandos, con supuestos concretos de pool y de `docker exec`. Esta prueba no las reproduce ni las contradice con una medición local de Docker.

## Memoria

Mediana de 5 ejecuciones con `/usr/bin/time -v`. Valores en MiB. RSS es la memoria residente del proceso. PSS reparte la memoria compartida entre procesos.

| Modo | Fibonacci | JSON y listas | Análisis de texto |
|---|---:|---:|---:|
| Monty CLI, RSS máximo | 10,97 | 11,92 | 11,60 |
| Python, RSS máximo | 8,25 | 10,00 | 8,31 |
| Bindings, 1 ejecución, RSS GNU time | 26,91 | 26,82 | 26,86 |
| Bindings: suma RSS host + worker | 37,20 | 37,52 | 37,50 |
| Bindings: suma PSS host + worker | 27,19 | 27,64 | 27,68 |

## Aislamiento

Configuración: 16 MiB de heap, 0,5 s por ejecución, profundidad de recursión 100, sin montajes ni funciones del host.

En las pruebas, Monty rechazó leer `/etc/passwd`, listar `/etc`, escribir un archivo temporal, importar `socket`/`urllib`/`subprocess` y usar `os.system`. Un bucle infinito terminó por timeout. Una asignación grande terminó por `MemoryError`. El host registró 0 conexiones desde el sandbox.

**Sin límites configurados**, un bucle infinito siguió hasta que un supervisor externo lo detuvo a los 8 segundos. Hay que fijar tiempo y memoria de forma explícita.

Monty es un sandbox a nivel de lenguaje: no usa contenedor, seccomp ni máquina virtual. Estas pruebas no son una auditoría exhaustiva.

## Bibliotecas

Importan y funcionan en las operaciones básicas probadas: `json`, `math`, `re`, `datetime`, `collections`, `itertools`, `typing`, `sys`.

Importan con acceso restringido o parcial: `os` y `pathlib`.

No disponibles: `sqlite3`, `urllib`, `requests`, `numpy`, `pydantic`, `socket`, `http.client`, `subprocess`.

Monty 1.7.0 implementa un subconjunto de Python y se identifica como `3.14.0 (Monty)`.

## Limitaciones

- Scripts muy cortos. El resultado está dominado por el arranque.
- CPython ejecuta Python completo y, como subproceso normal, no aísla el código. Monty ejecuta un subconjunto aislado.
- Máquina compartida. Carga media de 1 minuto: 1,84 al inicio y 2,17 al final.
- Los tiempos incluyen una comprobación de la salida.
- La imagen de consola es una recreación visual de comandos reales.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/monty
bash scripts/run_all.sh
```

`scripts/run_all.sh` llama a `scripts/report.py`. Ese script escribe `README.generated.md` y deja este README como está.

## Verificación

```bash
sha256sum -c SHA256SUMS
```

El listado original de la corrida se conserva en [`SHA256SUMS.original`](SHA256SUMS.original).

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/timings.json`](results/timings.json)
- [`results/memory.json`](results/memory.json)
- [`results/isolation_libraries.json`](results/isolation_libraries.json)
- [`workloads/`](workloads/)
- [`scripts/`](scripts/)
