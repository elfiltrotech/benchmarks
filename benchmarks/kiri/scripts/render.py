import json, subprocess, html, shutil, tempfile
from pathlib import Path
B=Path(__file__).resolve().parents[1]
S=json.loads((B/"results/summary.json").read_text())
W=S["warm"]; C=S["cold"]; M=S["memory_mib"]
def n(x,d=1):
 return f"{x:.{d}f}".replace(".",",")
wm=(B/"assets/filtro-digital-watermark.png").as_uri()

rows=[
 ("API · sin red","30 ejecuciones en caliente",W["api_none"]["median"],"#5eead4"),
 ("CLI · sin red","15 ejecuciones en caliente",W["cli_none"]["median"],"#5eead4"),
 ("API · red predeterminada","30 ejecuciones en caliente",W["api_bridge"]["median"],"#fbbf24"),
 ("CLI · red predeterminada","15 ejecuciones en caliente",W["cli_bridge"]["median"],"#fbbf24"),
 ("Frío · daemon + contenedor","5 reinicios del daemon · API",C["api"]["daemon_plus_first_container_ms"]["median"],"#a5b4fc"),
]
bars=""
for label,sub,val,col in rows:
 bars+=f'<div class="row"><div class="label"><b>{label}</b><span>{sub}</span></div><div class="track"><div class="bar" style="width:{val/100*100:.2f}%;background:{col}"></div></div><div class="value">{n(val)} ms</div></div>'

def memrow(label,m):
 return f'<div class="mem"><span>{label}</span><b>{n(m["VmRSS_kb"],2)}</b><b>{n(m["smaps_Pss_kb"],2)}</b></div>'

chart=f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1600px;height:1000px;overflow:hidden;background:#0b1018;color:#f1f5f9;font-family:Inter,"DejaVu Sans",sans-serif;padding:32px 52px 24px;display:flex;flex-direction:column}}
.badge{{color:#5eead4;font-size:19px;font-weight:750;letter-spacing:.08em}}
h1{{font-size:49px;letter-spacing:-.025em;margin-top:10px;line-height:1.1}}
.sub{{font-size:23px;color:#aebbd0;margin-top:12px}}
.claims{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:20px 0 16px}}
.claim{{background:#121b29;border:1px solid #29364a;border-radius:14px;padding:15px 22px;font-size:22px;line-height:1.35}}
.claim b{{color:#fbbf24}}
.main{{display:grid;grid-template-columns:1fr;}}
.panel{{background:#101722;border:1px solid #29364a;border-radius:16px;padding:17px 26px}}
h2{{font-size:27px;margin-bottom:12px}}
h2 small{{float:right;font-size:19px;color:#aebbd0;font-weight:500;margin-top:5px}}
.row{{display:grid;grid-template-columns:400px 1fr 145px;gap:20px;align-items:center;height:55px}}
.label b{{display:block;font-size:24px;line-height:1.1}}
.label span{{display:block;font-size:17px;color:#9eacc0;margin-top:4px}}
.track{{height:27px;background:#1c2738;border-radius:6px;overflow:hidden}}
.bar{{height:100%;border-radius:6px}}
.value{{text-align:right;font-size:29px;font-weight:800;font-variant-numeric:tabular-nums}}
.bottom{{display:grid;grid-template-columns:1.12fr .88fr;gap:18px;margin-top:18px;margin-bottom:16px}}
.mem{{display:grid;grid-template-columns:1fr 100px 100px;gap:10px;font-size:21px;line-height:1.2;padding:7px 0;border-bottom:1px solid #243044}}
.mem:last-child{{border:0}}
.mem b{{text-align:right;font-variant-numeric:tabular-nums}}
.mem.head{{font-size:17px;color:#9eacc0;padding-top:0}}
.mem.head span:not(:first-child){{text-align:right}}
.notes p{{font-size:21px;line-height:1.3;color:#d5deea;margin-bottom:12px}}
.notes p:last-child{{margin:0}}
footer{{margin-top:auto;padding-top:14px;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #29364a}}
footer div{{font-size:17px;color:#9eacc0;line-height:1.4}}
footer img{{height:49px;width:auto}}
</style></head><body>
<header><div class="badge">PRUEBA REAL EN LINUX · KIRI 0.3.4</div>
<h1>Kiri es rápido, pero aquí no arrancó en 2,5 ms</h1>
<div class="sub">Debian 13 · x86-64 · Alpine · sin interfaz gráfica y sin KVM · requiere root</div></header>
<section class="claims">
<div class="claim"><b>Titular viral:</b> 2,5 ms y 80× más rápido.<br>Cifras del proyecto medidas en macOS frente a Docker Desktop.</div>
<div class="claim"><b>Memoria:</b> el daemon sí queda por debajo de 15 MiB.<br>Con su agente activo, la suma supera ligeramente esa cifra.</div>
</section>
<section class="panel"><h2>Ciclo completo de un contenedor <small>Medianas · imagen ya descargada · menos es mejor</small></h2>{bars}</section>
<section class="bottom">
<div class="panel"><h2>Memoria en reposo (MiB)</h2>
<div class="mem head"><span>Proceso y momento</span><span>RSS</span><span>PSS</span></div>
{memrow("Daemon antes del primer contenedor",M["idle_before_first_container"]["kiri"])}
{memrow("Daemon + agente, 10 s después",M["idle_after_workload_10s"]["total"])}
{memrow("Daemon tras apagarse el agente",M.get("idle_after_sleep",M["idle_after_workload_10s"])["kiri"])}
</div>
<div class="panel notes"><h2>Qué tener en cuenta</h2>
<p>En Linux no usa una máquina virtual: comparte el kernel del host.</p>
<p>Fallaron DNS y la salida a Internet con la red predeterminada en este entorno.</p>
<p>No se comparó localmente con Docker.</p>
</div></section>
<footer><div>API: crear + iniciar + esperar + eliminar · CLI: kiri run --rm<br>Frío: reinicio del daemon, sin vaciar la caché del sistema.</div><img src="{wm}" alt="Filtro Digital"></footer>
</body></html>"""
(B/"kiri-chart.html").write_text(chart)

T=json.loads((B/"logs/terminal-transcript.json").read_text()) if (B/"logs/terminal-transcript.json").exists() else []
lines=""
for item in T:
 lines+=f'<div class="cmd"><span class="prompt">box:/workspace/backlog-bench/kiri$</span> {html.escape(item["command"])}</div>'
 out=item["output"].rstrip("\n")
 if out:
  lines+=f'<div class="output">{html.escape(out)}</div>'
terminal=f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1600px;height:1000px;overflow:hidden;background:#111827;padding:28px 32px 20px;display:flex;flex-direction:column;font-family:Inter,sans-serif}}
.window{{flex:1;min-height:0;background:#0d1117;border:1px solid #3b4658;border-radius:14px;overflow:hidden;box-shadow:0 15px 40px #0008}}
.title{{height:54px;background:#252d3a;display:flex;align-items:center;position:relative;padding:0 22px;color:#cbd5e1;font-size:19px}}
.controls{{display:flex;gap:11px;z-index:1}}
.controls i{{width:16px;height:16px;border-radius:50%;display:block}}
.title span{{position:absolute;left:0;right:0;text-align:center}}
.console{{padding:22px 28px;font-family:"DejaVu Sans Mono","Liberation Mono",monospace;font-size:21px;line-height:1.35;color:#e5e7eb}}
.cmd{{white-space:pre-wrap;overflow-wrap:anywhere;color:#fff;margin-top:12px}}
.cmd:first-child{{margin-top:0}}
.prompt{{color:#6ee7b7;font-weight:700}}
.output{{white-space:pre-wrap;overflow-wrap:anywhere;color:#d1d5db}}
footer{{height:64px;display:flex;align-items:center;justify-content:space-between;padding:10px 6px 0;color:#aebbd0;font-size:18px}}
footer img{{height:43px}}
</style></head><body>
<div class="window"><div class="title"><div class="controls"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div><span>box: /workspace/backlog-bench/kiri — bash</span></div>
<div class="console">{lines}<div class="cmd"><span class="prompt">box:/workspace/backlog-bench/kiri$</span> █</div></div></div>
<footer><div>Reproducción visual de comandos y salidas reales guardadas</div><img src="{wm}" alt="Filtro Digital"></footer>
</body></html>"""
(B/"kiri-terminal.html").write_text(terminal)

js=r"""
const {chromium}=require(process.argv[1]);
(async()=>{
const browser=await chromium.launch({executablePath:process.argv[2],headless:true,args:['--no-sandbox','--disable-gpu']});
try{
for(const name of ['kiri-chart','kiri-terminal']){
 const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1});
 await page.goto('file:///workspace/backlog-bench/kiri/'+name+'.html');
 await page.evaluate(()=>document.fonts.ready);
 const info=await page.evaluate(()=>{
  const c=document.querySelector('.console'), w=document.querySelector('.window');
  return {height:document.body.scrollHeight,width:document.body.scrollWidth,
   images:[...document.images].every(i=>i.complete&&i.naturalWidth>0),
   console:c?{scroll:c.scrollHeight,client:c.clientHeight,bottom:c.getBoundingClientRect().bottom,window:w.getBoundingClientRect().bottom}:null,
   children:[...document.body.children].map(e=>{let r=e.getBoundingClientRect();return [e.tagName,Math.round(r.top),Math.round(r.bottom)]})};
 });
 console.log(name,JSON.stringify(info));
 await page.screenshot({path:'/workspace/backlog-bench/kiri/'+name+'.png'});
 await page.close();
}
}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
"""
pw="/workspace/pruebas-ia/02-mcp-tokens/paquetes/node_modules/playwright"
subprocess.run(["node","-e",js,pw,shutil.which("google-chrome")],check=True,timeout=60)
