#!/usr/bin/env python3
import json, os, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results" / "summary.json").read_text())

def n(x):
    return f"{x:,}".replace(",", ".")

def f(x, digits=1):
    return f"{x:.{digits}f}".replace(".", ",")

def signed(x):
    return ("+" if x >= 0 else "−") + f(abs(x)) + " ms"

rows = ""
labels = {"git_status":"git status", "git_log":"git log -20", "ls_la":"ls -la", "pytest":"pytest"}
for key, c in d["commands"].items():
    a = c["raw"]["canonical"]["o200k_base"]
    b = c["rtk"]["canonical"]["o200k_base"]
    rows += f"""
    <div class="row">
      <div class="cmd"><code>{labels[key]}</code></div>
      <div class="tokens">
        <div class="nums"><span class="before">{n(a)}</span><span class="arrow">→</span><span class="after">{n(b)}</span></div>
        <div class="track"><div class="bar" style="width:{b/a*100:.2f}%"></div></div>
      </div>
      <div class="red">−{f(c['reduction_percent']['o200k_base'],2)}%</div>
      <div class="lat">{signed(c['median_latency_overhead_ms'])}</div>
    </div>"""

t = d["totals"]["o200k_base"]
native = d["supplementary"]["native_compact_total_o200k_base"]
recall = d["recall"]["full"]["o200k_base"]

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
 padding:44px 64px 32px; display:flex; flex-direction:column; gap:22px;
}}
.top {{ display:flex; justify-content:space-between; align-items:center; gap:30px; }}
.badge {{ display:inline-flex; align-items:center; gap:10px; background:rgba(245,158,11,.12); border:1px solid rgba(245,158,11,.35); color:#fbbf24; font-size:17px; font-weight:700; letter-spacing:.08em; padding:7px 16px; border-radius:999px; margin-bottom:14px; }}
.dot {{ width:9px; height:9px; border-radius:50%; background:#fbbf24; }}
h1 {{ font-size:49px; line-height:1.1; letter-spacing:-.025em; font-weight:800; }}
.sub {{ margin-top:12px; color:#a8b5c8; font-size:23px; }}
.hero {{ flex:0 0 auto; text-align:right; }}
.hero strong {{ display:block; color:#34d399; font-size:88px; line-height:1; letter-spacing:-.04em; }}
.hero span {{ display:block; color:#cbd5e1; font-size:23px; margin-top:10px; }}
.table {{ display:flex; flex-direction:column; gap:12px; }}
.head,.row {{ display:grid; grid-template-columns:285px 1fr 235px 235px; align-items:center; gap:24px; padding:0 28px; }}
.head {{ color:#a8b5c8; font-size:18px; font-weight:700; letter-spacing:.05em; text-transform:uppercase; }}
.head div:nth-child(n+3) {{ text-align:right; }}
.row {{ height:91px; border-radius:16px; background:rgba(15,23,42,.86); border:1px solid #263244; }}
code {{ font-family:"JetBrains Mono","DejaVu Sans Mono",monospace; font-size:28px; font-weight:700; color:#f8fafc; }}
.nums {{ display:flex; align-items:baseline; gap:16px; font-size:30px; font-weight:700; margin-bottom:9px; font-variant-numeric:tabular-nums; }}
.before {{ color:#fca5a5; }} .arrow {{ color:#94a3b8; font-weight:400; }} .after {{ color:#34d399; }}
.track {{ height:10px; background:rgba(248,113,113,.45); border-radius:7px; overflow:hidden; }}
.bar {{ height:100%; background:#34d399; border-radius:7px 0 0 7px; }}
.red {{ text-align:right; font-size:34px; font-weight:800; color:#34d399; font-variant-numeric:tabular-nums; }}
.lat {{ text-align:right; font-size:29px; font-weight:600; color:#e2e8f0; font-variant-numeric:tabular-nums; }}
.cards {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; }}
.card {{ border:1px solid #263244; background:#101722; border-radius:16px; padding:19px 25px; }}
.card.warn {{ border-color:rgba(251,191,36,.4); }}
.card h2 {{ font-size:26px; margin-bottom:9px; }}
.card.warn h2 {{ color:#fbbf24; }}
.card p {{ font-size:22px; line-height:1.36; color:#cbd5e1; }}
.card p code {{ font-size:20px; font-weight:500; background:rgba(148,163,184,.14); padding:1px 5px; border-radius:5px; }}
.note {{ color:#a8b5c8; font-size:18px; line-height:1.35; }}
footer {{ margin-top:auto; display:flex; align-items:center; justify-content:space-between; gap:24px; border-top:1px solid rgba(148,163,184,.18); padding-top:16px; }}
footer img {{ height:48px; width:auto; object-fit:contain; opacity:.95; }}
</style>
</head>
<body>
<header class="top">
 <div>
  <div class="badge"><span class="dot"></span>PRUEBA REAL · RTK {d['tool']['release'].lstrip('v')} EN LINUX</div>
  <h1>rtk ahorra tokens, pero recorta detalles</h1>
  <div class="sub">4 comandos en un repositorio Python local · 9 ejecuciones por variante</div>
 </div>
 <div class="hero"><strong>−{f(t['reduction_percent'],2)}%</strong><span>{n(t['raw'])} → {n(t['rtk'])} tokens en total</span></div>
</header>
<section class="table">
 <div class="head"><div>Comando</div><div>Tokens: sin rtk → con rtk</div><div>Reducción</div><div>Latencia extra</div></div>
 {rows}
</section>
<section class="cards">
 <div class="card warn">
  <h2>En pytest se pierde información</h2>
  <p>Conserva el archivo y la línea del fallo, pero omitió una de las dos diferencias de la aserción y 3 de los 5 niveles de la traza.</p>
 </div>
 <div class="card">
  <h2>Los comandos nativos también comprimen</h2>
  <p>Con opciones compactas nativas, los cuatro comandos sumaron <strong>{n(native)} tokens</strong>, mostrando menos información en el historial y el listado.</p>
 </div>
</section>
<div class="note">Tokens: tiktoken o200k_base. Latencia: diferencia entre medianas; en pytest, la variación entre ejecuciones supera esa diferencia.</div>
<footer>
 <div class="note">Prueba propia · 28 dic 2026 · Solo se midió la salida de los comandos, no el costo total de un agente</div>
 <img src="{(ROOT / 'assets' / 'filtro-digital-watermark.png').as_uri()}" alt="Filtro Digital">
</footer>
</body>
</html>"""
out = ROOT / "rtk-chart.html"
out.write_text(html, encoding="utf-8")
png = ROOT / "rtk-chart.png"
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
