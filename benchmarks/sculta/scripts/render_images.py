#!/usr/bin/env python3
import json, subprocess, html, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/"results/summary.json").read_text())
m=d["measurements"]
def f(x,n=1):
 return f"{x:,.{n}f}".replace(",","X").replace(".",",").replace("X",".")
def t(k): return m[k]["time_ms"]["median"]
def ram(k): return m[k]["rss_kib"]["median"]/1024
s=d["sculta"]; b=d["blender"]
sm=s["binaries"]["sculta"]["MB"]; bm=b["distribution_apparent_bytes"]/1e6
ratio=d["comparison"]["blender_manifold_over_sculta_time"]
mcp=d["mcp"]["persistent_eval_export_ms"]["median"]
bp=d["blender_persistent"]["time_ms"]["median"]

def row(label,value,maxv,text,cls):
 width=max(0.6,100*value/maxv)
 return f'<div class="row"><div class="label">{label}</div><div class="track"><div class="bar {cls}" style="width:{width:.3f}%"></div></div><div class="value {cls}t">{text}</div></div>'

def panel(title,a,bb,unit,n1,n2):
 mx=max(a,bb)
 return f'<section class="panel"><h2>{title}</h2>'+row("Sculta",a,mx,f(a,n1)+" "+unit,"s")+row("Blender",bb,mx,f(bb,n2)+" "+unit,"b")+'</section>'

chart=f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1600px;height:1000px;overflow:hidden}}
body{{background:#0b1220;color:#f1f5f9;font-family:'Albert Sans','Inter',sans-serif;padding:38px 52px 26px;display:flex;flex-direction:column}}
.badge{{color:#6ee7b7;font-size:21px;font-weight:700;letter-spacing:1.5px}}
header{{display:flex;justify-content:space-between;align-items:center;margin-bottom:22px}}
h1{{font-size:59px;line-height:1.05;margin:10px 0 12px;letter-spacing:-1.4px}}
.sub{{font-size:25px;color:#b8c5d6}}
.model{{display:flex;align-items:center;gap:12px}}
.model img{{width:145px;height:145px;object-fit:contain;border-radius:16px}}
.model div{{font-size:20px;color:#cbd5e1;line-height:1.35;width:180px}}
.panels{{display:flex;flex-direction:column;gap:13px}}
.panel{{background:#131e30;border:1px solid #29384e;border-radius:16px;padding:15px 25px 17px}}
h2{{font-size:26px;margin-bottom:11px;font-weight:650}}
.row{{display:grid;grid-template-columns:125px 1fr 190px;align-items:center;gap:18px;height:43px}}
.label{{font-size:26px;font-weight:600}}
.track{{height:25px;background:#223047;border-radius:6px;overflow:hidden}}
.bar{{height:100%;border-radius:6px}}
.s{{background:#34d399}}.b{{background:#f59e0b}}
.value{{font-size:29px;font-weight:750;text-align:right;font-variant-numeric:tabular-nums}}
.st{{color:#6ee7b7}}.bt{{color:#fcd34d}}
.notes{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:16px}}
.note{{background:#131e30;border:1px solid #29384e;border-radius:14px;padding:16px 22px}}
.note h3{{font-size:25px;margin-bottom:7px}}
.note p{{font-size:22px;line-height:1.3;color:#cbd5e1}}
footer{{margin-top:auto;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #29384e;padding-top:12px}}
footer .source{{font-size:19px;color:#a8b5c7;line-height:1.4}}
footer img{{height:54px;width:auto}}
</style></head><body>
<header><div><div class="badge">PRUEBA LOCAL · MODELADO 3D EN LINUX</div>
<h1>Sculta exportó esta pieza {f(ratio,0)}× más rápido</h1>
<div class="sub">Una placa con 5 agujeros → GLB · mediana de 11 procesos nuevos</div></div>
<div class="model"><img src="artifacts/flange-preview.png" alt="Vista previa real de Sculta"><div><b>328 vértices</b><br>672 triángulos<br>Malla cerrada</div></div></header>
<div class="panels">
{panel("Tiempo de generación y exportación",t("sculta_glb"),t("blender_glb_manifold"),"ms",2,2)}
{panel("RAM máxima",ram("sculta_glb"),ram("blender_glb_manifold"),"MiB",2,2)}
{panel("Espacio en disco: binario CLI de Sculta vs. distribución completa de Blender",sm,bm,"MB",2,0)}
</div>
<div class="notes">
<div class="note"><h3>El binario pesa más de lo anunciado</h3><p>{f(sm,2)} MB el CLI + {f(s["binaries"]["sculta-mcp"]["MB"],2)} MB el servidor MCP. El anuncio viral habla de 1,2–5 MB.</p></div>
<div class="note"><h3>No reemplaza todo Blender</h3><p>Modelado procedural y vistas previas. No incluye render fotorrealista, esculpido orgánico ni animación.</p></div>
</div>
<footer><div class="source">Sculta 0.5.1 · Blender 5.3.0 · Linux x86_64 · 28 dic 2026<br>Menos es mejor. El tiempo incluye el arranque de cada proceso; no se midió renderizado.</div>
<img src="assets/filtro-digital-watermark.png" alt="Filtro Digital · @elfiltrotech"></footer>
</body></html>"""

records=json.loads((ROOT/"results/terminal-transcript.json").read_text())
lines=[]
for r in records:
 lines.append('<div><span class="prompt">box:/workspace/backlog-bench/sculta$</span> <span class="cmd">'+html.escape(r["command"])+'</span></div>')
 for line in r["output"].rstrip("\n").splitlines():
  lines.append('<div class="out">'+html.escape(line)+'</div>')
lines.append('<div><span class="prompt">box:/workspace/backlog-bench/sculta$</span> <span class="cursor"></span></div>')

terminal=f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1600px;height:1000px;overflow:hidden}}
body{{background:linear-gradient(135deg,#172033,#0b1220);font-family:'Albert Sans',sans-serif;padding:28px 36px 18px;display:flex;flex-direction:column}}
.window{{flex:1;background:#11151c;border:1px solid #3a4658;border-radius:15px;overflow:hidden;box-shadow:0 20px 50px #0008;display:flex;flex-direction:column}}
.title{{height:54px;background:#252c38;display:flex;align-items:center;position:relative;padding:0 22px;border-bottom:1px solid #394252;flex:none}}
.controls{{display:flex;gap:11px;z-index:1}}
.controls i{{width:16px;height:16px;border-radius:50%;display:block}}
.title span{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#d1d5db;font-size:21px}}
pre{{padding:23px 28px;color:#e5e7eb;font-family:'DejaVu Sans Mono','JetBrains Mono',monospace;font-size:19px;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}}
.prompt{{color:#6ee7b7;font-weight:700}}.cmd{{color:#fff;font-weight:700}}.out{{color:#cbd5e1}}
.cursor{{display:inline-block;width:10px;height:20px;background:#cbd5e1;vertical-align:-3px}}
footer{{display:flex;align-items:center;justify-content:space-between;padding-top:12px;color:#a8b5c7;font-size:18px;flex:none}}
footer img{{height:48px}}
</style></head><body>
<div class="window"><div class="title"><div class="controls"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div><span>box@linux: /workspace/backlog-bench/sculta</span></div>
<pre>{''.join(lines)}</pre></div>
<footer><div>Salida real de los comandos · Sculta 0.5.1 · Linux x86_64</div><img src="assets/filtro-digital-watermark.png" alt="Filtro Digital · @elfiltrotech"></footer>
</body></html>"""

for name,doc in [("sculta-chart",chart),("sculta-terminal",terminal)]:
 p=ROOT/(name+".html"); p.write_text(doc)
 with tempfile.TemporaryDirectory(prefix="sculta-chrome-") as tmp:
  subprocess.run(["google-chrome","--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars",
   "--allow-file-access-from-files",
   "--force-device-scale-factor=1","--window-size=1600,1000",
   f"--screenshot={ROOT/(name+'.png')}",p.as_uri()],check=True,capture_output=True,timeout=60)
 print(ROOT/(name+".png"))
