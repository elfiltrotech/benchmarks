#!/usr/bin/env python3
import html, json, os, subprocess, sys, tempfile
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/"results/summary.json").read_text())
wm=ROOT/"assets/filtro-digital-watermark.png"
brand=(f'<img src="assets/{wm.name}" alt="Filtro Digital · @elfiltrotech">' if wm.exists()
       else '<div class="brand">Filtro Digital <span>@elfiltrotech</span></div>')

def n(v,d=2): return f"{v:.{d}f}".replace(".",",")

def screenshot(src,dst,w,h):
 with tempfile.TemporaryDirectory(prefix="monty-chrome-") as profile:
  subprocess.run(["google-chrome","--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars",
   "--force-device-scale-factor=1",f"--window-size={w},{h}",
   f"--screenshot={dst}",src.as_uri()],check=True,capture_output=True,timeout=60)
 print(dst,struct.unpack('>II',Path(dst).read_bytes()[16:24]))

ws=["fibonacci","json_lists","strings"]
rows=[
 ("monty_warm_same_session","Monty caliente","Misma sesión · estado persistente","warm"),
 ("monty_warm_fresh_session","Monty caliente","Sesión nueva · pool ya abierto","warm"),
 ("monty_cli","Monty CLI","Proceso nuevo en cada ejecución","cli"),
 ("python3_subprocess","Python 3.13.5","Subproceso nuevo · sin aislamiento","py"),
 ("monty_fresh_python_host","Monty desde Python nuevo","Incluye arrancar Python e importar Monty","slow"),
]
body=""
for k,title,sub,cls in rows:
 cells=""
 for w in ws:
  v=s["timing"]["workloads"][w]["modes"][k]["median_ms"]
  width=max(1.5,v/80*100)
  cells+=f'<td><div class="val">{n(v)} <small>ms</small></div></td>'
 body+=f'<tr class="{cls}"><th>{title}<span>{sub}</span></th>{cells}</tr>'

mem=s["memory"]["workloads"]["fibonacci"]
mc=mem["monty_cli"]["median_max_rss_kib"]/1024
pc=mem["python3_subprocess"]["median_max_rss_kib"]/1024
bc=mem["monty_bindings_single"]["median_combined_rss_kib"]/1024

doc=f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1600px;height:1000px;overflow:hidden;background:radial-gradient(circle at 12% 10%,#151e31 0%,#0b0f17 55%,#070a10 100%);color:#f1f5f9;font-family:Inter,sans-serif;padding:36px 52px 26px;display:flex;flex-direction:column}}
.badge{{align-self:flex-start;background:rgba(245,158,11,.12);border:1px solid rgba(245,158,11,.4);color:#fbbf24;font-size:17px;font-weight:700;letter-spacing:.08em;padding:6px 15px;border-radius:999px}}
h1{{font-size:51px;line-height:1.1;letter-spacing:-.025em;margin-top:13px;font-weight:800}}
.subtitle{{color:#b0bdce;font-size:23px;margin-top:10px}}
table{{width:100%;border-collapse:separate;border-spacing:0 6px;margin-top:15px;table-layout:fixed}}
thead th{{font-size:23px;text-align:left;padding:0 18px 3px;color:#cbd5e1}}
tbody tr{{background:#111827}}
tbody th,tbody td{{height:86px;padding:10px 18px;border-top:1px solid #263244;border-bottom:1px solid #263244;text-align:left}}
tbody th{{font-size:29px;border-left:1px solid #263244;border-radius:12px 0 0 12px}}
tbody td:last-child{{border-right:1px solid #263244;border-radius:0 12px 12px 0}}
tbody th span{{display:block;color:#a8b5c7;font-size:18px;font-weight:500;margin-top:4px}}
.val{{font-size:36px;font-weight:750;font-variant-numeric:tabular-nums;line-height:1.1}}
.val small{{font-size:19px;font-weight:500;color:#a8b5c7}}
.track{{height:7px;background:#263244;border-radius:8px;margin-top:8px;overflow:hidden}}
.bar{{height:100%;border-radius:8px;background:#94a3b8}}
.warm{{background:#102b2b!important}}.warm .val{{color:#6ee7b7}}.warm .bar{{background:#34d399}}
.cli .val{{color:#7dd3fc}}.cli .bar{{background:#38bdf8}}
.slow .val{{color:#fcd34d}}.slow .bar{{background:#f59e0b}}
.cards{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:12px}}
.card{{background:#0f172a;border:1px solid #263244;border-radius:14px;padding:15px 22px}}
.card h2{{font-size:23px;margin-bottom:8px}}
.card p{{font-size:21px;line-height:1.38;color:#dbe3ee}}
.note{{margin-bottom:16px;color:#a8b5c7;font-size:18px;line-height:1.4;margin-top:13px}}
footer{{margin-top:auto;padding-bottom:0;display:flex;align-items:center;justify-content:space-between;border-top:1px solid rgba(148,163,184,.2);padding-top:12px}}
footer{{margin-top:auto}}
footer .source{{font-size:17px;color:#94a3b8;line-height:1.4}}
footer img{{height:54px;width:auto}}
.brand{{font-size:27px;font-weight:800}}.brand span{{font-size:20px;color:#94a3b8;font-weight:500;margin-left:8px}}
</style></head><body>
<div class="badge">PRUEBA LOCAL EN LINUX · MONTY 1.7.0</div>
<h1>Monty vs. Python: rápido si reutilizas el sandbox</h1>
<div class="subtitle">Mediana de 30 ejecuciones · 3 scripts cortos con la misma salida · menos tiempo es mejor</div>
<table><colgroup><col style="width:490px"><col><col><col></colgroup>
<thead><tr><th>Modo de ejecución</th><th>Fibonacci</th><th>JSON y listas</th><th>Análisis de texto</th></tr></thead>
<tbody>{body}</tbody></table>
<div class="cards">
<div class="card"><h2>RAM en Fibonacci</h2><p>Monty CLI: <b>{n(mc,1)} MiB</b> · Python: <b>{n(pc,1)} MiB</b><br>Bindings: <b>{n(bc,1)} MiB</b> sumando host y worker</p></div>
<div class="card"><h2>Aislamiento y compatibilidad</h2><p>Bloqueó archivos, red y subprocesos en las pruebas.<br>No importa sqlite3, requests, numpy ni pydantic.</p></div>
</div>
<div class="note">Docker no estaba disponible: no se midió. Los límites de tiempo y memoria de Monty deben activarse.<br>CLI y Python: RAM máxima con GNU time. Bindings: lectura de /proc tras ejecutar.</div>
<footer><div class="source">pydantic-monty 1.7.0 (MIT) · Debian 13 · Intel Xeon, 8 vCPU<br>Prueba propia del 28 de diciembre de 2026</div>{brand}</footer>
</body></html>"""
src=ROOT/"monty-chart.html"
src.write_text(doc)
screenshot(src,ROOT/"monty-chart.png",1600,1000)

# Capture actual terminal commands. Reuse saved transcript when --reuse-terminal is passed.
tp=ROOT/"results/terminal-transcript.json"
commands=[
 "monty --version",
 "python show_results.py".replace("python show_results.py","python scripts/show_results.py"),
 """monty -c "print(open('/etc/passwd').read())" 2>&1""",
 """monty -c "import socket" 2>&1 | tail -n 1""",
 """monty -c "import subprocess" 2>&1 | tail -n 1""",
 """monty --max-feed-duration 0.5 -c $'while True:\\n pass' 2>&1""",
 """monty --max-memory 16MB -c "x = [0] * 100_000_000" 2>&1 | tail -n 1""",
]
if "--reuse-terminal" in sys.argv and tp.exists():
 transcript=json.loads(tp.read_text())
else:
 env=dict(os.environ)
 env["PATH"]=str(Path(sys.executable).parent)+os.pathsep+env["PATH"]
 transcript=[]
 for c in commands:
  p=subprocess.run(["bash","-o","pipefail","-c",c],cwd=ROOT,env=env,text=True,
                   stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15)
  transcript.append({"command":c,"output":p.stdout,"exit_code":p.returncode})
 tp.write_text(json.dumps(transcript,indent=2,ensure_ascii=False)+"\n")

prompt='<span class="p">box</span>:<span class="path">/workspace/backlog-bench/monty</span>$ '
content=""
linecount=0
for item in transcript:
 content+=prompt+f'<span class="cmd">{html.escape(item["command"])}</span>\n'
 linecount+=1
 for line in item["output"].rstrip("\n").splitlines():
  cls=""
  if "Error" in line: cls="err"
  elif line.startswith("MODO"): cls="hdr"
  content+=(f'<span class="{cls}">{html.escape(line)}</span>' if cls else html.escape(line))+"\n"
  linecount+=1
 content+="\n"
 linecount+=1
content+=prompt+'<span class="dim">_</span>'
linecount+=1

term=f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1600px;height:1000px;overflow:hidden;background:#090d14;padding:28px 36px 18px;font-family:"JetBrains Mono","DejaVu Sans Mono",monospace;display:flex;flex-direction:column}}
.window{{flex:1;background:#0d1117;border:1px solid #30363d;border-radius:14px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.65)}}
.titlebar{{height:44px;background:#161b22;border-bottom:1px solid #21262d;display:flex;align-items:center;padding:0 18px;position:relative}}
.dots{{display:flex;gap:9px}}.dot{{width:13px;height:13px;border-radius:50%}}
.red{{background:#ff5f56}}.yellow{{background:#ffbd2e}}.green{{background:#23a94a}}
.title{{position:absolute;left:50%;transform:translateX(-50%);color:#8b949e;font-size:15px}}
.body{{padding:20px 28px;color:#e6edf3;font-size:19px;line-height:28px;white-space:pre}}
.p{{color:#3fb950;font-weight:700}}.path{{color:#58a6ff;font-weight:700}}.cmd{{color:#f0f6fc}}
.dim{{color:#8b949e}}.err{{color:#ff7b72}}.hdr{{color:#79c0ff;font-weight:700}}
footer{{height:54px;display:flex;align-items:center;justify-content:space-between;padding:8px 4px 0;color:#8b949e;font:16px Inter,sans-serif}}
footer img{{height:42px;width:auto}}.brand{{font:700 22px Inter,sans-serif;color:#e6edf3}}.brand span{{font-weight:500;color:#8b949e;font-size:17px}}
</style></head><body><div class="window"><div class="titlebar"><div class="dots"><span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span></div><div class="title">box — /workspace/backlog-bench/monty — bash</div></div><div class="body">{content}</div></div>
<footer><div>Salida real de la prueba local · 28 de diciembre de 2026</div>{brand}</footer></body></html>"""
src=ROOT/"monty-terminal.html"
src.write_text(term)
screenshot(src,ROOT/"monty-terminal.png",1600,1000)
for item in transcript:
 print("$",item["command"])
 print(item["output"],end="")
print("terminal lines",linecount)
