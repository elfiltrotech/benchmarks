# Sculta frente a Blender: modelado de una placa en Linux

Corrimos esta prueba el 28 de diciembre de 2026, entre las 12:14 y las 12:15 (hora de Nueva York), para Filtro Digital ([@elfiltrotech](https://x.com/elfiltrotech)).

## Resumen

Sculta 0.5.1 tardó **6,200 ms** en iniciar un proceso nuevo, generar una placa con cinco agujeros y exportarla a GLB. GLB es un formato de malla 3D. Blender 5.3.0, con el solucionador MANIFOLD, tardó **675,239 ms**. La relación medida es **108,91×**. La RAM pico fue 5,26 MiB frente a 302,32 MiB.

El CLI de Sculta ocupa **7,346 MB**. El anuncio viral habla de unos 1,2–5 MB. Sculta no sustituye el render fotorrealista, el esculpido orgánico ni la animación de Blender.

![Gráfica Sculta](sculta-chart.png)

![Consola Sculta](sculta-terminal.png)

![Vista previa de la placa](flange-preview.png)

## Versiones, tamaños y licencia

- Sculta **v0.5.1**, commit **`6b63c235f32a2a57ebeb0b914f04cd6b4e669208`**, publicado el 25 de diciembre de 2026
- Binarios oficiales `sculta-linux-x86_64-musl`
- Licencia: **GPL-3.0-or-later**
- SHA-256 del archivo descargado: `21dab1a66b001a521b266c1b82877d50501f5e684f0ff15185d5ae989104d10d`
- Archivo comprimido: 6.748.125 bytes

| Binario | Bytes | MB | SHA-256 |
|---|---:|---:|---|
| `sculta` | 7.346.184 | 7,346 | `d3bc1158380f010875fdbbeee04011630f69a3f8369b557be520b28473fac797` |
| `sculta-mcp` | 7.104.552 | 7,105 | `c771a2962128d35d452a2ceef003aed8840d7ad2ab6606b237b83002280774d4` |
| `sculta-server` | 6.830.056 | 6,830 | `98bceb8e4a5f3aafa445ae738e06ad2eacbc70f1b00d600180a88f70da8a8fce` |

CLI + MCP: 14.450.736 bytes. MCP es el protocolo con el que un agente llama herramientas.

Blender **5.3.0**, build `02f0899d78e3`, distribución oficial portable Linux x86_64.

- Descarga: 406.944.100 bytes. SHA-256: `dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05`
- Distribución extraída: 1.304.768.707 bytes
- Ejecutable: 196.737.184 bytes

La comparación de disco enfrenta un ejecutable especializado con una suite 3D completa.

## Entorno

Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU. Carga media de 1 minuto: 1,84 al inicio y 2,22 al final. Detalle en [`results/environment.txt`](results/environment.txt).

## Pieza y método

Carga **sintética**, tomada del ejemplo del README de Sculta: placa de **4 × 2 × 0,4 m**, agujero central de radio 0,5 m y cuatro agujeros de radio 0,25 m. Cilindros de 32 segmentos.

Segunda carga, solo en Sculta: brida con 73 agujeros, 4.928 vértices únicos y 10.144 triángulos. Script: [`artifacts/flange72.sculta`](artifacts/flange72.sculta).

- 11 ejecuciones medidas, 1 de calentamiento, orden intercalado
- El tiempo incluye crear el proceso, generar la pieza y escribir el archivo
- RAM en otras 11 ejecuciones con `/usr/bin/time -v`
- No vaciamos las cachés del sistema
- Todas las salidas repetidas de cada caso tuvieron el mismo SHA-256

## Resultados

| Caso | Mediana (ms) | Mín.–máx. (ms) | RAM pico (MiB) |
|---|---:|---:|---:|
| Sculta → GLB | 6,200 | 5,919–8,312 | 5,26 |
| Sculta → STL | 4,973 | 4,736–7,787 | 5,00 |
| Sculta → OBJ | 5,367 | 5,081–6,210 | 5,01 |
| Sculta → STEP | 5,181 | 4,928–6,458 | 5,25 |
| Sculta → 3MF | 5,170 | 4,766–6,533 | 5,01 |
| Sculta → GLB + vista previa PNG 512 px | 11,010 | 10,384–14,810 | 7,50 |
| Sculta → GLB, brida de 73 agujeros | 95,616 | 88,471–126,600 | 17,19 |
| Blender → GLB, MANIFOLD | 675,239 | 626,757–776,147 | 302,32 |
| Blender → GLB, EXACT | 761,444 | 687,060–866,041 | 307,43 |
| Solo `sculta --version` | 0,728 | 0,549–1,458 | 1,08 |
| Solo `blender --version` | 118,956 | 114,256–140,424 | 167,18 |

Con MANIFOLD, Blender usó 57,5 veces la RAM de Sculta. Con EXACT, la relación de tiempo fue 122,81×.

### Procesos persistentes

| Caso | Mediana (ms) |
|---|---:|
| Sculta MCP persistente: eval + exportación GLB | 1,406 |
| Blender persistente: reiniciar escena + generar + exportar GLB | 68,600 |

La relación fue **48,8×**. La comparación no es perfectamente simétrica: en MCP, el reinicio de la escena quedó fuera del tiempo medido.

## Verificación de mallas

GLB, STL, OBJ y 3MF de Sculta son mallas cerradas, con orientación consistente, sin triángulos degenerados y con característica de Euler −8. Dimensiones: 4 × 2 × 0,4 m. Volumen: **2,575711 m³**. El volumen ideal con cilindros circulares es 2,571681 m³.

Hashes de los archivos exportados en la corrida original (los binarios GLB/STL no se redistribuyen aquí):

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| `flange.glb` | 24.804 | `c624e68a2e13f70000c0df88966bf343da0a9dd0eab7163145a7b31c96c63282` |
| `flange.stl` | 33.684 | `a9b3d840b541943c02f972e8a2cb14bd98b8bbfee3be8fa197aefdb5bfbc5b8d` |
| `flange.obj` | 26.573 | `6dadda5f8286b917c051b5b8529b92a37b346a8a108b8f86e883a8b3f95a750e` |
| `flange.step` | 14.461 | `36796b16cf82f1cc6b4fa5f12f84f95bdb0edfbd76298ffe0972605ccbf097ff` |
| `flange.3mf` | 42.251 | `0fc9f00c6ea23100fbc6d270175f4023134358e7f23b414c82fe22772a3870e1` |
| `blender-MANIFOLD.glb` | 28.452 | `b2995353444eda13a2ed9b5f835c3b12c526cda2dead81d612d7886feea6f33e` |
| `flange-preview.png` | — | `1b6174846d103936737742059c718d5d5bf5883fbfc6ce524031ee4e960d4944` |

Blender importó el GLB de Sculta con 0 aristas no manifold. El STEP contiene un sólido B-rep; solo revisamos su estructura.

## MCP

`sculta-mcp` devolvió 4 herramientas: `eval`, `inspect`, `tx` y `export`. El GLB generado por MCP es idéntico byte a byte al del CLI.

## Limitaciones

- Una pieza sencilla y una brida. No medimos escenas grandes ni renderizado final.
- Cada medición lanza un proceso nuevo. Reutilizar Blender reduce mucho su tiempo.
- El tamaño del CLI (7,346 MB) supera el rango 1,2–5 MB del anuncio viral y también el rango 5,7–7,2 MB del README de v0.5.1.
- Sculta no ofrece editor interactivo, Cycles, Eevee, esculpido, rigging ni animación.
- Exportar `.blend` requiere Blender.
- La brida de 73 agujeros no la medimos en Blender.
- La imagen de consola es una recreación visual de salidas reales.

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks
cd benchmarks/sculta
# Descarga los binarios oficiales de Sculta v0.5.1 y verifica el SHA-256
# Colócalos en binaries/
bash scripts/reproduce.sh
```

Si Blender está en otra ruta, define `BLENDER_BIN`. `scripts/reproduce.sh` llama a `scripts/make_readme.py`. Ese script escribe `README.generated.md` y deja este README como está.

## Verificación

```bash
sha256sum -c SHA256SUMS
```

El listado original, que incluye binarios y mallas exportadas, se conserva en [`SHA256SUMS.original`](SHA256SUMS.original).

## Archivos

- [`results/summary.json`](results/summary.json)
- [`results/benchmark.json`](results/benchmark.json)
- [`results/artifacts.json`](results/artifacts.json)
- [`artifacts/flange.sculta`](artifacts/flange.sculta)
- [`scripts/`](scripts/)
