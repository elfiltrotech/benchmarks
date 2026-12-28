# Plantilla de prueba: Filtro Digital

Copia esta plantilla a `benchmarks/<slug>/README.md` y completa cada sección con datos medidos. No publiques una cifra que no esté en `results/summary.json` o en un archivo de resultados citado.

Sustituye los marcadores entre corchetes. Borra las notas en cursiva antes de publicar.

Escribe como si le contaras la prueba a otro desarrollador: qué corriste, qué salió y de qué hay que cuidarse. Usa primera persona del plural cuando hables de la prueba. Si un término técnico hace falta, mételo en la frase con pocas palabras llanas, o explícalo una sola vez en la sección que corresponda. No dejes definiciones sueltas en tablas, tarjetas ni en mitad de un resultado. Conserva cada número, versión, hash, comando y limitación.

---

# [Nombre de la herramienta]: [pregunta que responde la prueba]

[día] de [mes] de [año] · [Filtro Digital](https://x.com/elfiltrotech)

## Resumen

[Tres a seis frases. Primera: la cifra principal. Segunda: el escenario exacto. Tercera: la limitación que más cambia cómo se lee el resultado.]

Hallazgo principal: **[cifra]**.
Limitación principal: **[limitación]**.

## Proyecto, versión y licencia

- Repositorio: [URL]
- Versión: **[versión]**
- Commit o digest: `[hash completo]`
- Licencia: **[SPDX]**
- Artefacto usado: [nombre del binario, wheel o paquete]
- SHA-256 del artefacto: `[hash]`
- Comparación: [herramienta y versión de referencia, si aplica]

## Entorno

Linux x86_64 de Filtro Digital: Debian GNU/Linux 13, kernel 6.12.115, Intel Xeon 8 vCPU, 15 GiB de RAM, solo CPU.

Detalle capturado: [`results/environment.txt`](results/environment.txt).

## Carga de trabajo

Di con claridad si cada carga es **sintética** o **real**.

| Elemento | Tipo | Tamaño | Semilla / origen | SHA-256 |
|---|---|---|---|---|
| [dataset] | sintético / real | [n] | [semilla o fuente] | `[hash]` |

## Método

- Calentamientos: [n]
- Mediciones: [n]
- Estadístico publicado: mediana
- Qué incluye el tiempo o el conteo: [arranque, carga de modelo, JSON-RPC, etc.]
- Tokenizador, si aplica: [tiktoken y codificación]
- Qué no se midió: [lista]

## Resultados

### [Tabla principal]

| Caso | [Métrica A] | [Métrica B] | [Notas] |
|---|---:|---:|---|
| [caso] | [valor exacto] | [valor exacto] | [nota] |

Publica también el rango mínimo–máximo cuando haya tiempos.

## Qué se conserva y qué se pierde

[Si la herramienta recorta, resume, indexa o aísla, muestra un ejemplo literal y una tabla de retención.]

## Limitaciones

- [Limitación 1, concreta]
- [Limitación 2, concreta]
- [Qué no se puede generalizar]

## Reproducir

```bash
git clone https://github.com/elfiltrotech/benchmarks.git
cd benchmarks/benchmarks/<slug>
[comandos con rutas relativas]
```

Los binarios y modelos de terceros se descargan desde la fuente oficial y se verifican con el SHA-256 de esta página.

## Verificación SHA-256

```bash
sha256sum -c SHA256SUMS
```

Hashes de artefactos externos:

- `[archivo]`: `[hash]`

## Archivos

- [`results/summary.json`](results/summary.json): mediciones estructuradas
- [`results/environment.txt`](results/environment.txt): entorno
- [`scripts/`](scripts/): scripts de la prueba
- `[slug]-chart.png`: gráfica
- `[slug]-terminal.png`: recreación de consola con salidas reales, no una captura del escritorio

## Imágenes

![Gráfica de la prueba]([slug]-chart.png)

![Consola de la prueba]([slug]-terminal.png)

---

## Lista de comprobación antes de publicar

- [ ] Cada número del README aparece en un JSON o TXT de `results/`.
- [ ] Versión, commit, licencia y SHA-256 están completos.
- [ ] Las cargas sintéticas están etiquetadas como sintéticas.
- [ ] Las limitaciones incluyen lo que la herramienta recorta, omite o no aísla.
- [ ] Las rutas de reproducción son relativas al repositorio.
- [ ] No hay nombres internos de máquina, usuarios locales ni rutas `/workspace` o `/home/...` en el README.
- [ ] `SHA256SUMS` cubre README, PNG, scripts y resultados publicados.
- [ ] La gráfica y la consola están enlazadas con rutas relativas.
- [ ] La prosa cuenta la prueba; no deja definiciones de diccionario en tablas ni tarjetas.
- [ ] Si un script genera el informe, escribe a un archivo aparte y no pisa este README.
