#!/usr/bin/env python3
import json
from pathlib import Path
d=json.loads((Path(__file__).resolve().parents[1]/"results/summary.json").read_text())
print("Exportación GLB (mediana de 11)       tiempo       RAM pico")
for label,k in [
 ("Sculta: placa de 5 agujeros","sculta_glb"),
 ("Blender: placa de 5 agujeros","blender_glb_manifold"),
 ("Sculta: brida de 73 agujeros","sculta_flange72_glb")]:
 v=d["measurements"][k]
 print(f"{label:<34} {v['time_ms']['median']:8.2f} ms {v['rss_kib']['median']/1024:8.2f} MiB")
