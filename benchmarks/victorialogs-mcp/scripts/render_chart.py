#!/usr/bin/env python3
import json, os, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results" / "summary.json").read_text())

def n(x):
    return f"{x:,}".replace(",", ".")

def tok(x):
    return x["o200k_base"]

b, s, c, t = d["baselines"], d["scenarios"], d["calls"], d["tools"]
main = s["mcp_targeted_query_skill"]
rows = [
    ("Logs completos del incidente", f'{n(d["dataset"]["incident_lines"])} líneas JSON', tok(b["incident_window"]["output"]), "#f87171"),
    ("grep de todos los errores", f'{n(b["grep_errors"]["output"]["lines"])} líneas de error', tok(b["grep_errors"]["output"]), "#fb923c"),
    ("MCP sin agregar resultados", "Consulta por defecto: 1.000 líneas", tok(c["mcp_default_raw_query"]["content"]), "#fbbf24"),
    ("MCP agregado + skill: total", "Incluye herramientas, skill y llamadas", tok(main["context_total"]), "#34d399"),
    ("MCP agregado: solo respuestas", f'{len(main["calls"])} consultas LogsQL', tok(main["response_content"]), "#2dd4bf"),
]
# Linear scale preserves the actual proportions; every row also prints its exact value.
maximum = rows[0][2]
bars = ""
for title, sub, value, color in rows:
    width = value / maximum * 100
    bars += f"""
    <div class="row">
      <div class="label"><strong>{title}</strong><span>{sub}</span></div>
      <div class="track"><div class="bar" style="width:{width:.4f}%;background:{color}"></div></div>
      <div class="value" style="color:{color}">{n(value)}</div>
    </div>"""

reduction = main["reduction_percent"]["incident_window"]["o200k_base"]
red = f"{reduction:.2f}".replace(".", ",")
tools = tok(t["mcp-victorialogs"]["tools_list_response"])
skill = tok(main["skills_size"])
small_grep = tok(b["grep_trace"]["output"])
small_mcp = tok(s["mcp_small_trace_query_skill"]["context_total"])
cli = tok(d["cli_aggregation_total"])

html = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
html,body {{ width:1600px; height:1000px; overflow:hidden; }}
body {{
 background:radial-gradient(circle at 12% 10%,#151e31 0%,#0b0f17 55%,#070a10 100%);
 color:#f1f5f9; font-family:Inter,"DejaVu Sans","Liberation Sans",sans-serif;
 padding:38px 60px 28px; display:flex; flex-direction:column; gap:18px;
}}
.top {{ display:flex; justify-content:space-between; align-items:flex-end; gap:30px; }}
.badge {{ color:#fbbf24; font-size:20px; font-weight:800; letter-spacing:.08em; margin-bottom:10px; }}
h1 {{ font-size:46px; line-height:1.08; letter-spacing:-.025em; }}
.sub {{ margin-top:12px; color:#a8b5c8; font-size:23px; }}
.hero {{ flex:0 0 auto; text-align:right; }}
.hero strong {{ display:block; color:#34d399; font-size:66px; line-height:1; letter-spacing:-.04em; }}
.hero span {{ display:block; color:#cbd5e1; font-size:20px; margin-top:8px; }}
.chart {{ background:rgba(255,255,255,.035); border:1px solid #263244; border-radius:20px; padding:18px 28px 14px; }}
.charthead {{ display:flex; justify-content:space-between; color:#a8b5c8; font-size:19px; margin-bottom:10px; }}
.row {{ display:grid; grid-template-columns:440px 1fr 180px; align-items:center; gap:22px; height:74px; }}
.label strong {{ display:block; font-size:26px; line-height:1.15; }}
.label span {{ display:block; font-size:19px; color:#a8b5c8; margin-top:5px; }}
.track {{ height:30px; background:#182131; border-radius:7px; overflow:hidden; }}
.bar {{ height:100%; border-radius:7px; }}
.value {{ text-align:right; font-size:32px; font-weight:800; font-variant-numeric:tabular-nums; }}
.cards {{ display:grid; grid-template-columns:1fr 1fr; gap:22px; }}
.card {{ border:1px solid #263244; background:#101722; border-radius:18px; padding:20px 25px; }}
.card h2 {{ font-size:25px; margin-bottom:10px; }}
.pair {{ display:flex; justify-content:space-between; gap:15px; font-size:22px; line-height:1.5; color:#cbd5e1; }}
.pair b {{ color:#fff; font-variant-numeric:tabular-nums; }}
.note {{ color:#a8b5c8; font-size:19px; line-height:1.35; }}
footer {{ margin-top:auto; display:flex; align-items:center; justify-content:space-between; gap:24px; border-top:1px solid #263244; padding-top:16px; }}
footer img {{ height:52px; width:auto; object-fit:contain; }}
</style>
</head>
<body>
<header class="top">
 <div>
  <div class="badge">PRUEBA REAL · VICTORIALOGS + MCP</div>
  <h1>Agregar logs ahorra tokens.<br>MCP no elimina todo el costo.</h1>
  <div class="sub">{n(d["dataset"]["lines"])} logs sintéticos · 6 servicios · 10 minutos de incidente</div>
 </div>
 <div class="hero"><strong>−{red}%</strong><span>MCP + skill vs. logs del incidente</span></div>
</header>
<section class="chart">
 <div class="charthead"><span>Tokens de contexto · tiktoken o200k_base</span><span>Barras en escala lineal</span></div>
 {bars}
</section>
<section class="cards">
 <div class="card">
  <h2>El costo fijo también cuenta</h2>
  <div class="pair"><span>Definiciones MCP (tools/list)</span><b>{n(tools)}</b></div>
  <div class="pair"><span>Skill victorialogs-query</span><b>{n(skill)}</b></div>
 </div>
 <div class="card">
  <h2>En consultas pequeñas gana la terminal</h2>
  <div class="pair"><span>Una traza con grep / MCP + skill</span><b>{n(small_grep)} / {n(small_mcp)}</b></div>
  <div class="pair"><span>3 agregaciones locales con jq y grep</span><b>{n(cli)}</b></div>
 </div>
</section>
<div class="note">Consultas guiadas por scripts; no se evaluó la calidad de respuestas de un modelo. Las 3 agregaciones locales cubren menos pasos que el flujo MCP.</div>
<footer>
 <div class="note">VictoriaLogs v1.57.0 · mcp-victorialogs v1.12.0 · Datos y scripts reproducibles</div>
 <img src="{(ROOT / 'assets' / 'filtro-digital-watermark.png').as_uri()}" alt="Filtro Digital">
</footer>
</body>
</html>"""
out = ROOT / "victoriametrics-mcp-chart.html"
out.write_text(html, encoding="utf-8")
png = ROOT / "victoriametrics-mcp-chart.png"
candidates = [
    os.environ.get("PLAYWRIGHT_MODULE", ""),
    str(ROOT / "node_modules" / "playwright"),
    "/workspace/pruebas-ia/02-mcp-tokens/paquetes/node_modules/playwright",
]
playwright = next((p for p in candidates if p and Path(p).exists()), None)
chrome = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
if playwright and shutil.which("node"):
    js = r"""
const {chromium}=require(process.argv[1]);
(async()=>{
 const browser=await chromium.launch({executablePath:process.argv[2],headless:true,args:['--no-sandbox','--disable-gpu']});
 try {
   const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1});
   await page.goto(process.argv[3]);
   await page.evaluate(()=>document.fonts.ready);
   const layout=await page.evaluate(()=>({
     height:document.body.scrollHeight,
     width:document.body.scrollWidth,
     images:[...document.images].every(i=>i.complete && i.naturalWidth>0),
     children:[...document.body.children].map(e=>{const r=e.getBoundingClientRect();return {tag:e.tagName,top:r.top,bottom:r.bottom,left:r.left,right:r.right};})
   }));
   console.log(JSON.stringify(layout));
   if(layout.height>1000 || layout.width>1600 || !layout.images ||
      layout.children.some((r,i,a)=>r.bottom>1000 || r.right>1600 || (i>0 && r.top<a[i-1].bottom)))
      throw new Error('Chart layout overflow or missing image');
   await page.screenshot({path:process.argv[4]});
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
"""
    subprocess.run(["node", "-e", js, playwright, chrome, out.as_uri(), str(png)], check=True, timeout=60)
else:
    with tempfile.TemporaryDirectory(prefix="vm-chart-") as profile:
        subprocess.run([
            chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
            "--hide-scrollbars", "--force-device-scale-factor=1",
            "--window-size=1600,1000", f"--user-data-dir={profile}",
            f"--screenshot={png}", out.as_uri()
        ], check=True, timeout=30, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
print(png)
