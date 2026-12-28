#!/usr/bin/env python3
import html, json, os, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / "results/summary.json").read_text())
S = d["scenarios"]

def n(x):
    return f"{x:,}".replace(",", ".")

def f(x, digits=2):
    return f"{x:.{digits}f}".replace(".", ",")

def esc(x):
    return html.escape(str(x))

watermark = (ROOT / "assets/filtro-digital-watermark.png").as_uri()
raw = d["raw"]
target = S["targeted"]

rows = [
    ("Log completo", "Lectura directa del archivo", raw, None, "2 de 2", "good", "#94a3b8"),
    ("Búsqueda genérica", 'ctx_search: "error" + "FAIL"', S["generic_pair"]["totals"]["payload_plus_schema"],
     S["generic_pair"], "1 de 2", "bad", "#fbbf24"),
    ("Búsqueda dirigida", 'ctx_search: "TS2322" + "FAIL"', target["totals"]["payload_plus_schema"],
     target, "2 de 2", "good", "#34d399"),
    ("ripgrep dirigido", "Sin servidor MCP", d["baselines"]["rg_diagnostic"],
     d["baselines"]["rg_diagnostic"], "2 de 2", "good", "#60a5fa"),
]
table = ""
for title, sub, val, sc, found, cls, color in rows:
    if sc is None:
        red1 = red2 = "—"
        payload = n(raw["tokens"])
    elif title == "ripgrep dirigido":
        red1 = f(sc["reduction_percent"]["tokens"]) + "%"
        red2 = "—"
        payload = n(sc["tokens"])
    else:
        red1 = f(sc["reduction_percent"]["payload"]["tokens"]) + "%"
        red2 = f(sc["reduction_percent"]["payload_plus_schema"]["tokens"]) + "%"
        payload = n(sc["payload"]["tokens"])
    table += f"""<div class="tr">
      <div><strong style="color:{color}">{title}</strong><small>{esc(sub)}</small></div>
      <div class="num">{payload}</div><div class="num">{red1}</div>
      <div class="num">{red2}</div><div class="num {cls}">{found}</div>
    </div>"""

chart = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1600px;height:1000px;overflow:hidden}}
body{{background:#0b1018;color:#f1f5f9;font-family:Inter,"DejaVu Sans",sans-serif;padding:32px 60px 22px;display:flex;flex-direction:column;gap:16px}}
.badge{{color:#fbbf24;font-size:21px;font-weight:800;letter-spacing:.08em;margin-bottom:12px}}
h1{{font-size:49px;line-height:1.08;letter-spacing:-.025em}}
.sub{{font-size:24px;color:#b2bfd0;margin-top:10px}}
.table{{background:#111927;border:1px solid #2a374a;border-radius:20px;padding:10px 28px}}
.th,.tr{{display:grid;grid-template-columns:470px 200px 190px 210px 1fr;align-items:center;gap:12px}}
.th{{font-size:20px;color:#b2bfd0;min-height:58px;border-bottom:1px solid #344155;text-align:right}}
.th div:first-child{{text-align:left}}
.tr{{height:92px;min-height:92px;border-bottom:1px solid #253143}}
.tr:last-child{{border-bottom:0}}
.tr strong{{display:block;font-size:29px}}
.tr small{{display:block;font-size:21px;line-height:1.2;color:#b2bfd0;margin-top:6px}}
.num{{text-align:right;font-size:32px;font-weight:750;font-variant-numeric:tabular-nums}}
.good{{color:#34d399}}.bad{{color:#fb7185}}
.cards{{display:grid;grid-template-columns:1fr 1fr;gap:22px}}
.card{{background:#111927;border:1px solid #2a374a;border-radius:18px;padding:17px 26px}}
.card h2{{font-size:27px;margin-bottom:10px}}
.card p{{font-size:23px;line-height:1.4;color:#cbd5e1}}
.note{{font-size:19px;color:#aebacc;line-height:1.35}}
footer{{margin-top:auto;display:flex;justify-content:space-between;align-items:center;border-top:1px solid #2a374a;padding-top:14px}}
footer img{{height:56px;width:auto}}
body>*{{flex-shrink:0}}
</style></head><body>
<header><div class="badge">PRUEBA REAL EN LINUX · CONTEXT-MODE {esc(d['software']['version'])}</div>
<h1>Menos tokens no siempre significa<br>encontrar todos los errores.</h1>
<div class="sub">Log de prueba de 5.000 líneas con 2 errores reales insertados · Tokens tiktoken o200k_base</div></header>
<section class="table">
<div class="th"><div>Método</div><div>Tokens devueltos</div><div>Reducción</div><div>Con esquema MCP</div><div>Errores recuperados</div></div>
{table}
</section>
<section class="cards">
<div class="card"><h2>Indexado y búsqueda rápidos</h2>
<p>{f(d['timing']['index_all_fresh_sessions_ms']['median'],1)} ms para indexar · {f(target['first_search_or_combined_call_ms']['median'],1)} ms la primera búsqueda dirigida.<br>Medianas de llamadas MCP completas.</p></div>
<div class="card"><h2>El esquema MCP también ocupa espacio</h2>
<p>{n(d['overhead']['tools_array_compact']['tokens'])} tokens para las {d['overhead']['tool_count']} herramientas.<br>En un log pequeño de 139 tokens, usarlo aumentó el costo.</p></div>
</section>
<div class="note">Devuelto = confirmación de indexado + primera búsqueda. Ruido sintético; consultas manuales, sin un modelo de IA.</div>
<footer><div class="note">context-mode {esc(d['software']['version'])} · SQLite FTS5 · Licencia Elastic-2.0</div><img src="{watermark}" alt="Filtro Digital"></footer>
</body></html>"""

commands = [
    "(cd data && sha256sum -c SHA256SUMS)",
    "python3 scripts/show_results.py",
    "sed -n '1,2p;11,16p;18p' results/targeted.txt",
]
terminal = ""
saved = []
for cmd in commands:
    p = subprocess.run(["bash", "-c", cmd], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode:
        raise RuntimeError(f"{cmd}: {p.stdout}")
    saved.append({"command": cmd, "output": p.stdout, "exit_code": p.returncode})
    terminal += f'<span class="prompt">box:/workspace/backlog-bench/context-mode$</span> <span class="cmd">{esc(cmd)}</span>\n'
    terminal += esc(p.stdout)
(ROOT / "results/terminal-capture.json").write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")

term = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1600px;height:1000px;overflow:hidden}}
body{{background:#18202c;padding:30px 34px 18px;display:flex;flex-direction:column;gap:12px;font-family:Inter,"DejaVu Sans",sans-serif}}
.window{{flex:1;min-height:0;background:#11151c;border:1px solid #3b4658;border-radius:14px;overflow:hidden;box-shadow:0 12px 35px #0008}}
.bar{{height:48px;background:#252c38;display:flex;align-items:center;padding:0 20px;position:relative;color:#d5dce7;font-size:19px}}
.controls{{display:flex;gap:10px;z-index:1}}
.controls i{{width:16px;height:16px;border-radius:50%;display:block}}
.title{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}}
pre{{padding:20px 28px;color:#e2e8f0;font:18px/1.38 "DejaVu Sans Mono",monospace;white-space:pre-wrap;overflow-wrap:anywhere;tab-size:4}}
.prompt{{color:#6ee7b7;font-weight:bold}}.cmd{{color:#fff;font-weight:bold}}
footer{{display:flex;justify-content:space-between;align-items:center;color:#b6c2d2;font-size:18px}}
footer img{{height:48px}}
</style></head><body>
<div class="window"><div class="bar"><div class="controls"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div><div class="title">Terminal — context-mode</div></div><pre>{terminal}</pre></div>
<footer><span>Recreación visual de comandos ejecutados y resultados guardados</span><img src="{watermark}" alt="Filtro Digital"></footer>
</body></html>"""

js = r"""
const {chromium}=require(process.argv[1]);
(async()=>{
 const browser=await chromium.launch({executablePath:process.argv[2],headless:true,args:['--no-sandbox','--disable-gpu']});
 try{
  const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1});
  await page.goto(process.argv[3]);
  await page.evaluate(()=>document.fonts.ready);
  const layout=await page.evaluate(()=>{
   const pre=document.querySelector('pre');
   return {height:document.body.scrollHeight,width:document.body.scrollWidth,
    images:[...document.images].every(i=>i.complete&&i.naturalWidth>0),
    pre:pre?{scrollHeight:pre.scrollHeight,clientHeight:pre.clientHeight,scrollWidth:pre.scrollWidth,clientWidth:pre.clientWidth,
      parentHeight:pre.parentElement.clientHeight,bottom:pre.getBoundingClientRect().bottom,parentBottom:pre.parentElement.getBoundingClientRect().bottom}:null,
    children:[...document.body.children].map(e=>{const r=e.getBoundingClientRect();return {tag:e.tagName,top:r.top,bottom:r.bottom,left:r.left,right:r.right}})}
  });
  console.log(JSON.stringify(layout));
  await page.screenshot({path:process.argv[4]});
  if(layout.height>1000 || layout.width>1600 || !layout.images ||
     (layout.pre && (layout.pre.scrollWidth>layout.pre.clientWidth || layout.pre.bottom>layout.pre.parentBottom)))
     throw new Error('Image layout overflow or missing image');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
"""

playwright = next((p for p in [
    os.environ.get("PLAYWRIGHT_MODULE", ""),
    str(ROOT / "runtime/node_modules/playwright"),
    "/workspace/pruebas-ia/02-mcp-tokens/paquetes/node_modules/playwright",
] if p and Path(p).exists()), None)
chrome = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")

for name, content in [("context-mode-chart", chart), ("context-mode-terminal", term)]:
    out = ROOT / f"{name}.html"
    out.write_text(content, encoding="utf-8")
    png = ROOT / f"{name}.png"
    if playwright:
        subprocess.run(["node", "-e", js, playwright, chrome, out.as_uri(), str(png)], check=True, timeout=60)
    else:
        with tempfile.TemporaryDirectory(prefix="cm-chrome-") as profile:
            subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1600,1000",
                            f"--user-data-dir={profile}", f"--screenshot={png}", out.as_uri()],
                           check=True, timeout=60, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    print(png)
