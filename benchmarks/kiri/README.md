# Kiri en Linux: arranque de contenedores y memoria

Corrimos esta prueba el 28 de diciembre de 2026 (hora de Nueva York) para Filtro Digital ([@elfiltrotech](https://x.com/elfiltrotech)).

## Resumen

Kiri 0.3.4 funciona en Linux x86_64 sin macOS, sin interfaz gráfica y sin KVM. KVM es la virtualización por hardware de Linux. En este entorno **no se reprodujeron los 2,5 ms** del titular. Con la red bridge predeterminada, el ciclo completo por API en caliente midió **60,600 ms**. Sin red, midió **5,604 ms**.

El daemon solo ocupó 9,582 MiB RSS antes del primer contenedor. RSS es la memoria residente del proceso. Tras la carga, daemon + agente sumaron **16,066 MiB**. Cuando el agente se detuvo, el daemon quedó en 12,738 MiB.

![Gráfica Kiri](kiri-chart.png)

![Consola Kiri](kiri-terminal.png)

## Proyecto y versión

- Repositorio: [libracoder/kiri](https://github.com/libracoder/kiri)
- Versión: **0.3.4**, etiqueta `v0.3.4`, commit **`f0b14c35c073338eaefcde98697ff5bb312d182f`**
- Licencia: **Apache-2.0**. El kernel invitado de macOS es Linux (GPL-2.0)
- Paquete: **kiri-lite_0.3.4_amd64.deb**, extraído sin instalarlo en el sistema
- SHA-256: `f0fa753df65a348c59eee21121c4ca5844a915e56b1891a2a877fe8efb84bcbb`, verificado contra el `SHA256SUMS` de la publicación

## Arquitectura

En Linux, Kiri no usa máquina virtual. El daemon habla por un socket Unix con `kiri-init`, que crea contenedores sobre el kernel del host con `clone3`, namespaces, cgroups v2, overlayfs, `pivot_root` y seccomp. Requiere root. El acceso al socket equivale a permisos de root, igual que con Docker.

En macOS, los contenedores comparten una VM Linux. En Windows usa WSL 2.

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, cgroups v2. No existía `/dev/kvm`. Detalle en [`results/environment.txt`](results/environment.txt).

Imagen: Alpine 3.25.1, `alpine@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e`. La descarga inicial tardó 1.653 ms y no está incluida en las mediciones.

Para los comandos CLI añadimos Docker CLI 29.10.2. No ejecutamos el daemon de Docker.

Sin root, el daemon terminó con código 1 e indicó que en Linux necesita root.

## Tiempos

Medianas. Datos individuales en [`results/benchmark-raw.json`](results/benchmark-raw.json).

**API:** crear + iniciar + esperar + eliminar, `alpine true`.
**CLI:** `kiri run --rm alpine:latest echo ok`.

| Prueba | n | Mediana (ms) | Mínimo–máximo (ms) |
|---|---:|---:|---:|
| Frío: daemon hasta `/_ping` | 5 | 7,453 | 6,622–13,092 |
| Frío: primer contenedor por API, bridge | 5 | 76,062 | 65,277–105,426 |
| Frío: daemon + primer contenedor por API | 5 | 88,343 | 72,730–112,047 |
| Frío: primer contenedor por CLI, bridge | 5 | 94,562 | 83,534–102,397 |
| Frío: daemon + primer contenedor por CLI | 5 | 104,832 | 90,911–109,954 |
| Caliente: API, bridge | 30 | 60,600 | 21,209–89,287 |
| Caliente: API, sin red | 30 | 5,604 | 4,538–14,786 |
| Caliente: CLI, bridge | 15 | 66,822 | 26,527–105,978 |
| Caliente: CLI, sin red | 15 | 25,541 | 22,451–30,297 |
| Caliente: solo `POST /start`, bridge | 10 | 69,988 | 57,765–85,686 |
| Diagnóstico: API, red host | 10 | 4,571 | 3,866–8,641 |

«Frío» reinicia el daemon en cada ejecución, con la imagen ya descargada. No vaciamos la caché de páginas.

En la API con bridge, la mayor parte del tiempo estuvo en `start` (mediana 58,539 ms). Sin red, esa llamada tuvo mediana 3,662 ms.

## Memoria en reposo

| Estado | Proceso | RSS (MiB) | PSS (MiB) |
|---|---|---:|---:|
| Daemon recién iniciado | kiri | 9,582 | 9,578 |
| 10 s después de la carga | kiri | 13,547 | 13,543 |
| 10 s después de la carga | kiri-init | 2,520 | 2,516 |
| 10 s después de la carga | total | 16,066 | 16,059 |
| Tras detenerse el agente | kiri | 12,738 | 12,734 |

PSS reparte la memoria compartida entre procesos. Los ~15 MB del README de Kiri se refieren al daemon de macOS cuando su VM está detenida.

## Comparación con el titular

El README de Kiri 0.3.4 dice: «a container starts and exits in about 2.5 ms through the Docker API. That's around 80 times faster than Docker Desktop.»

Según `src/kiri/bench/results.json` del proyecto, esas cifras son del 24 de octubre de 2026 en un Mac con Apple Silicon: Kiri 2,55 ms y Docker Desktop 213,4 ms por API con bridge.

Esta prueba mide Linux x86_64. No hicimos una comparación local con Docker Engine ni con Docker Desktop.

## Funciones comprobadas

Funcionaron: descarga de Alpine, `echo ok`, código de salida 7, montaje bind de solo lectura, contenedor en segundo plano, `exec`, `stop`, `rm`, límite `--memory 64m`, seccomp activo, puerto publicado en `127.0.0.1:18781` y DNS con `--network host`.

Fallaron o quedaron limitados:

- Con la red bridge predeterminada, DNS y HTTP hacia Internet fallaron en este entorno. No determinamos si la causa es Kiri o la red de la máquina de pruebas.
- SELinux estaba activo sin la política de contenedores.
- `kiri bench --help` no es compatible con esta versión de Linux.
- No probamos Compose, Kubernetes, GPU ni la interfaz gráfica.

## Limitaciones

- Una imagen Alpine y un comando corto.
- Sin comparación local con Docker.
- Red bridge sin salida a Internet en este entorno.
- Máquina compartida.
- El proceso controlador se interrumpió durante la espera final de inactividad, después de guardar las mediciones de tiempo. `scripts/resume.py` completó las pruebas funcionales. Los datos parciales están en [`results/benchmark-raw-part1.json`](results/benchmark-raw-part1.json).
- La imagen de consola es una recreación visual de comandos reales.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/kiri
mkdir -p artifacts
cd artifacts
curl -fsSLO https://github.com/libracoder/kiri/releases/download/v0.3.4/SHA256SUMS
curl -fsSLO https://github.com/libracoder/kiri/releases/download/v0.3.4/kiri-lite_0.3.4_amd64.deb
grep ' kiri-lite_0.3.4_amd64.deb$' SHA256SUMS | sha256sum -c -
dpkg-deb -x kiri-lite_0.3.4_amd64.deb lite
cd ..
sudo python3 -B scripts/smoke.py
sudo python3 -B scripts/benchmark.py
sudo python3 -B scripts/diagnostics.py
python3 -B scripts/summarize.py
```

Los scripts de Kiri se escribieron para ejecutarse desde la raíz de la carpeta de la prueba. Si un script busca `artifacts/` o `logs/` junto a sí mismo, ejecútalo desde `benchmarks/kiri` o ajusta la ruta base al directorio clonado.

## Verificación

```bash
sha256sum -c SHA256SUMS
```

El `SHA256SUMS` de la release se conserva en [`results/release-SHA256SUMS`](results/release-SHA256SUMS). El listado original de la corrida está en [`SHA256SUMS.original`](SHA256SUMS.original).

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/environment.txt`](results/environment.txt)
- [`results/diagnostics.json`](results/diagnostics.json)
- [`logs/`](logs/)
- [`scripts/`](scripts/)
