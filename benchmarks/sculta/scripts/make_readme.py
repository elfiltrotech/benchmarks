#!/usr/bin/env python3
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
d=json.loads((R/"results/summary.json").read_text())
m=d["measurements"]; c=d["comparison"]
Q=chr(96)
def q(x): return Q+str(x)+Q
def f(x,n=2):
 return f"{x:,.{n}f}".replace(",","X").replace(".",",").replace("X",".")
def n(x): return f"{x:,}".replace(",",".")

labels=[
("sculta_glb","Sculta → GLB"),("sculta_stl","Sculta → STL"),("sculta_obj","Sculta → OBJ"),
("sculta_step","Sculta → STEP"),("sculta_3mf","Sculta → 3MF"),
("sculta_glb_preview","Sculta → GLB + vista previa PNG 512 px"),
("sculta_flange72_glb","Sculta → GLB, brida compleja de 73 agujeros"),
("blender_glb_manifold","Blender → GLB, booleano MANIFOLD"),
("blender_glb_exact","Blender → GLB, booleano EXACT"),
("sculta_version","Solo sculta --version"),("blender_version","Solo blender --version")]
rows=[]
for k,l in labels:
 v=m[k];t=v["time_ms"];r=v["rss_kib"]
 rows.append(f"| {l} | {f(t['median'],3)} | {f(t['min'],3)}–{f(t['max'],3)} | {n(int(r['median']))} | {f(r['median']/1024)} |")
bins=[]
for k,v in d["sculta"]["binaries"].items():
 bins.append(f"| {q(k)} | {n(v['bytes'])} | {f(v['MB'],3)} | {f(v['MiB'],3)} | {q(v['sha256'])} |")
arts=[]
for k,v in d["artifacts"].items():
 arts.append(f"| {q('artifacts/'+k)} | {n(v['bytes'])} | {v.get('unique_vertices','—')} | {v.get('triangles','—')} | {q(v['sha256'])} |")

text=f"""# Prueba de Sculta frente a Blender en Linux

Prueba realizada el 28 de diciembre de 2026, entre las 12:14 y las 12:15 (EST), para Filtro Digital. Contenido guardado para publicar más adelante; no se publicó nada.

## Conclusión

Sculta fue **{f(c['blender_manifold_over_sculta_time'],1)}× más rápido** que Blender 5.3.0 al iniciar un proceso nuevo, generar una placa sencilla con cinco agujeros y exportarla a GLB: **{f(m['sculta_glb']['time_ms']['median'])} ms frente a {f(m['blender_glb_manifold']['time_ms']['median'])} ms**. En esta pieza, la ventaja supera el rango viral de 77–89×, pero depende de la pieza y de reiniciar el proceso en cada operación.

El tamaño anunciado no coincide con la versión actual de Linux: el CLI ocupa **7,346 MB**, y el servidor MCP es otro binario de **7,105 MB**. El anuncio viral habla de unos 1,2–5 MB.

## Versiones, tamaños y licencia

- Sculta **v0.5.1**, commit **{d['sculta']['commit']}**, publicado el 25 de diciembre de 2026. Se usaron los binarios oficiales ~sculta-linux-x86_64-musl~, sin compilar desde el código fuente.
- Licencia: **GNU GPL v3.0 o posterior (GPL-3.0-or-later)**, según ~repo/LICENSE~ y ~repo/Cargo.toml~. Es una licencia copyleft.
- El SHA-256 del archivo descargado coincide con el publicado en la release y con el digest de GitHub: ~{d['sculta']['release_archive']['sha256']}~. El archivo comprimido contiene CLI y MCP y ocupa {n(d['sculta']['release_archive']['bytes'])} bytes.
- Los tres binarios son ejecutables x86_64 estáticos (static-pie), sin símbolos.

| Binario | Bytes | MB (1.000.000 B) | MiB (1.048.576 B) | SHA-256 |
|---|---:|---:|---:|---|
{chr(10).join(bins)}

CLI + MCP suman **{n(d['sculta']['cli_plus_mcp_bytes'])} bytes ({f(d['sculta']['cli_plus_mcp_bytes']/1e6,3)} MB)**. ~sculta-server~ es un servidor HTTP opcional.

La descripción del repositorio en GitHub todavía dice «1.2 MB». El README de v0.5.1, en cambio, indica **5,7–7,2 MB** aproximadamente para los binarios nativos y 2,96 MB para WASM. El CLI medido también supera ligeramente ese rango del README. El roadmap menciona otras cifras (1,7–1,8 MB), que tampoco corresponden a estos ejecutables.

Blender no estaba instalado. Se descargó la distribución oficial portable de **Blender 5.3.0** para Linux x86_64 (build ~02f0899d78e3~), la misma versión usada por el proyecto Sculta, y se verificó su SHA-256. No se modificaron paquetes del sistema.

- Descarga: {n(d['blender']['archive_bytes'])} bytes ({f(d['blender']['archive_bytes']/1e6)} MB).
- Distribución extraída: {n(d['blender']['distribution_apparent_bytes'])} bytes (**{f(d['blender']['distribution_apparent_bytes']/1e6)} MB**).
- Solo el ejecutable de Blender: {n(d['blender']['executable']['bytes'])} bytes (**{f(d['blender']['executable']['MB'])} MB**).
- Los 953 MB del anuncio corresponden al paquete completo de Blender para macOS, según ~repo/docs/PHASE1_ARCHITECTURE_AUDIT.md~.
- Blender también es software libre bajo GPL. La comparación de disco enfrenta un ejecutable especializado con una suite 3D completa.

## Pieza y metodología

La pieza principal es el ejemplo del README de Sculta: una placa de **4 × 2 × 0,4 m**, con un agujero central de radio 0,5 m y cuatro agujeros de radio 0,25 m. Ambos motores usaron cilindros de 32 segmentos y asignaron el mismo material. Blender restó los cinco cilindros en una sola operación booleana y exportó GLB con eje Y hacia arriba, igual que Sculta.

Como segunda carga, solo en Sculta, se ejecutó ~bench/csg/flange72_batch.sculta~: una brida con un agujero central y 72 agujeros adicionales (73 en total), de 4.928 vértices únicos y 10.144 triángulos.

- 11 ejecuciones medidas por caso, después de 1 ejecución de calentamiento.
- Orden intercalado entre casos.
- Tiempo de pared medido con ~time.perf_counter_ns()~: incluye crear el proceso, generar la pieza y escribir el archivo. La salida se escribió en ~/tmp~, en ext4.
- RAM medida en otras 11 ejecuciones separadas por caso con GNU ~/usr/bin/time -v~. La tabla muestra la mediana de los máximos.
- Cada medición lanza un proceso nuevo, pero **no se vaciaron las cachés del sistema operativo**. No es un arranque en frío tras reiniciar la máquina.
- VM compartida con otros agentes: Debian 13, Intel Xeon, 8 vCPU, 16 GB de RAM. Carga media de 1 minuto: {f(d['load_average_start'][0])} al inicio y {f(d['load_average_end'][0])} al final. Detalles en ~results/environment.txt~.
- Todas las salidas repetidas de cada caso tuvieron el mismo SHA-256.

## Resultados

| Caso | Mediana (ms) | Mín.–máx. (ms) | RAM pico (KiB) | RAM pico (MiB) |
|---|---:|---:|---:|---:|
{chr(10).join(rows)}

Con el solucionador MANIFOLD, Blender tardó {f(c['blender_manifold_over_sculta_time'])} veces lo que Sculta y usó {f(c['blender_manifold_over_sculta_rss'],1)} veces su RAM. Con EXACT, la relación de tiempo fue {f(c['blender_exact_over_sculta_time'])}×.

### Procesos persistentes

| Caso | Mediana (ms) |
|---|---:|
| Sculta MCP persistente: eval + exportación GLB | {f(d['mcp']['persistent_eval_export_ms']['median'],3)} |
| Blender persistente: reiniciar escena + generar + exportar GLB | {f(d['blender_persistent']['time_ms']['median'],3)} |

La relación entre estos dos procesos persistentes fue **{f(c['blender_persistent_over_sculta_mcp_time'],1)}×**. No es una comparación perfectamente simétrica: en MCP, el reinicio de la escena quedó fuera del tiempo medido; en Blender, ~read_factory_settings(use_empty=True)~ quedó dentro. Sirve para mostrar que reutilizar Blender reduce mucho su tiempo. El servidor MCP registró un máximo de {n(d['mcp']['memory_kib_after_runs']['VmHWM'])} KiB (~VmHWM~).

La cifra de 1.306,8 ms que usa el README de Sculta para Blender procede de un estudio anterior del propio proyecto (v0.1). Aquí Blender tardó bastante menos, y aun así Sculta fue mucho más rápido.

## Archivos exportados y verificación

| Archivo | Bytes | Vértices únicos | Triángulos | SHA-256 |
|---|---:|---:|---:|---|
{chr(10).join(arts)}

~scripts/verify.py~ analiza los archivos de forma independiente. GLB, STL, OBJ y 3MF de Sculta son mallas cerradas, con orientación consistente, sin triángulos degenerados y con característica de Euler −8, correspondiente a cinco agujeros pasantes. Dimensiones: 4 × 2 × 0,4 m.

- El GLB de Sculta almacena 664 vértices porque duplica posiciones para normales; al unir posiciones iguales quedan 328. El STL almacena 2.016 vértices, tres por triángulo.
- Blender con MANIFOLD produjo también 328 vértices únicos y 672 triángulos. Con EXACT produjo 336 y 688, con el mismo volumen.
- Volumen de ambas mallas: **2,575711 m³**. El volumen ideal con cilindros perfectamente circulares es {f(d['model']['analytic_volume_m3'],6)} m³; la diferencia se debe a la aproximación poligonal.
- Blender importó correctamente el GLB de Sculta: 0 aristas no manifold.
- El STEP contiene un sólido B-rep con 6 planos y 5 superficies cilíndricas. Solo se revisó su estructura; no se validó con otro núcleo CAD.
- Exportar ~.blend~ sin Blender falló con código 1 (~results/blend-without-blender.txt~). Con ~BLENDER_BIN~ apuntando a Blender sí funcionó.

## MCP

El servidor incluido ~sculta-mcp~ se inició por stdio. ~tools/list~ devolvió **4 herramientas**:

1. ~eval~: ejecuta Sculta-Pipe y puede exportar archivos.
2. ~inspect~: consulta la escena, revisa errores geométricos y devuelve documentación.
3. ~tx~: crea puntos de control, deshace cambios o reinicia la escena.
4. ~export~: exporta la pieza.

Se generó y exportó la misma pieza mediante MCP; el GLB es idéntico byte a byte al del CLI. Esquemas y registro en ~results/mcp-tools.json~ y ~results/mcp-session.json~.

## Capacidades y límites frente a Blender

Sculta es un motor sin interfaz gráfica para modelado procedural de sólidos y mallas, dirigido a scripts y agentes de IA. Usa su propio lenguaje, Sculta-Pipe. Admite primitivas, operaciones booleanas CSG, biseles, vaciado, extrusión, barrido, subdivisión, remallado, decimación, UV y comprobaciones de geometría. Genera vistas previas PNG por rasterización en CPU y planos SVG. Exporta, entre otros, GLB, glTF, STL, OBJ, 3MF, PLY, USD y STEP.

Según la documentación de v0.5.1 (~repo/docs/reference/language-and-formats.md~ y ~repo/ROADMAP.md~), hay que pasar a Blender o a herramientas complementarias para:

- Renderizado final con trazado de rayos, como Cycles, o renderizado de producción como Eevee.
- Esculpido orgánico y pintura de texturas.
- Rigging, skinning y animación por fotogramas clave. Al importar GLB descarta esqueletos, pesos, morph targets, animaciones, cámaras y luces.
- Abrir o editar escenas ~.blend~ existentes de forma autónoma. Exportar ~.blend~ y FBX requiere Blender.
- Importar STEP requiere el complemento separado ~sculta-cad~.

Tampoco ofrece el editor interactivo, la edición de video ni el ecosistema de complementos de Blender. Otros proyectos del mismo autor cubren parte de estas funciones, pero no forman parte de estos binarios.

Límites declarados: 200.000 caras por pieza, 4.096 instrucciones por evaluación e importaciones de hasta 32 MB. Sin ~--scene~, el CLI exporta solo la última pieza modificada. La brida compleja tardó {f(m['sculta_flange72_glb']['time_ms']['median'])} ms, unas {f(m['sculta_flange72_glb']['time_ms']['median']/m['sculta_glb']['time_ms']['median'],1)} veces más que la placa sencilla; esa brida no se midió en Blender.

Esta prueba no midió renderizado final, escenas grandes ni la calidad de modelos generados por agentes de IA.

## Reproducir

Desde ~/workspace/backlog-bench/sculta~:

~~~bash
bash scripts/reproduce.sh
~~~

Si Blender está en otra ruta, define ~BLENDER_BIN=/ruta/a/blender~. El script descarga Blender 5.3.0 en ~/tmp/sculta-blender~ si no lo encuentra. Requiere Python 3.12 o posterior, GNU time y Google Chrome. Los binarios de Sculta ya están guardados en ~binaries/~.

## Archivos

- ~results/summary.json~: resumen consolidado.
- ~results/benchmark.json~: todas las mediciones individuales.
- ~results/time/~: salida de ~/usr/bin/time -v~.
- ~results/environment.txt~: entorno.
- ~results/artifacts.json~: verificación de archivos.
- ~scripts/~: scripts de medición, verificación y generación de imágenes.
- ~sculta-chart.png~: gráfica comparativa de 1600 × 1000.
- ~sculta-terminal.png~: representación visual de una terminal con la salida real guardada en ~results/terminal-transcript.txt~. No es una captura de un emulador de terminal del sistema.
- ~SHA256SUMS~: hashes de los archivos de la prueba.
"""
(R/"README.generated.md").write_text(text.replace("~",Q))
print("README.generated.md written")
