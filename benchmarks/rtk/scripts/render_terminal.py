#!/usr/bin/env python3
"""Render a terminal-style image from commands that read the saved benchmark results."""
import html, json, os, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
commands = [
    "./bin/rtk --version && python3 scripts/show_summary.py",
    "sed -n '34,41p;50p;52p;55p;58p;78,80p' results/outputs/pytest.raw.txt",
    "cat results/outputs/pytest.rtk.txt",
]
env = dict(os.environ)
env["HOME"] = tempfile.mkdtemp(prefix="rtk-terminal-")
env["PATH"] = f"{ROOT}/.venv/bin:/usr/local/bin:/usr/bin:/bin"

transcript = ""
body = ""
records = []
try:
    for cmd in commands:
        p = subprocess.run(["bash", "-c", cmd], cwd=ROOT, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
        output = p.stdout.decode()
        records.append({"command": cmd, "exit_code": p.returncode, "output": output})
        transcript += f"box:/workspace/backlog-bench/rtk$ {cmd}\n{output}"
        body += f'<div class="line prompt"><span class="p">box:/workspace/backlog-bench/rtk$</span> <span class="c">{html.escape(cmd)}</span></div>'
        for line in output.splitlines():
            cls = "line"
            if "[FAIL]" in line or "KeyError" in line or "!=" in line:
                cls += " err"
            elif line.startswith("TOTAL") or line.startswith("Pytest:") or line.startswith("rtk 1."):
                cls += " ok"
            elif "rtk recall" in line or "more E lines" in line:
                cls += " warn"
            elif line.startswith("command "):
                cls += " dim"
            body += f'<div class="{cls}">{html.escape(line) if line else "&nbsp;"}</div>'
finally:
    shutil.rmtree(env["HOME"], ignore_errors=True)

(ROOT / "results" / "terminal-transcript.txt").write_text(transcript)
(ROOT / "results" / "terminal-transcript.json").write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n")

page = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
html,body {{ width:1600px; }}
body {{ background:radial-gradient(circle at 12% 10%,#151e31 0%,#0b0f17 55%,#070a10 100%); padding:36px 36px 24px; font-family:Inter,"DejaVu Sans",sans-serif; }}
.window {{ border-radius:16px; overflow:hidden; border:1px solid #344155; box-shadow:0 20px 50px rgba(0,0,0,.5); background:#11151d; }}
.title {{ height:52px; background:#222936; display:flex; align-items:center; position:relative; padding:0 20px; border-bottom:1px solid #30394a; color:#cbd5e1; font-size:18px; }}
.controls {{ display:flex; gap:10px; z-index:1; }}
.controls i {{ width:15px; height:15px; border-radius:50%; display:block; }}
.title span {{ position:absolute; inset:0; display:flex; align-items:center; justify-content:center; }}
.term {{ padding:24px 30px 26px; font-family:"JetBrains Mono","DejaVu Sans Mono",monospace; font-size:19px; line-height:27px; color:#d8dee9; font-variant-ligatures:none; }}
.line {{ white-space:pre; }}
.prompt {{ margin-top:15px; }}
.prompt:first-child {{ margin-top:0; }}
.p {{ color:#4ade80; font-weight:700; }}
.c {{ color:#ffffff; font-weight:700; }}
.err {{ color:#fca5a5; }}
.ok {{ color:#6ee7b7; }}
.warn {{ color:#fcd34d; }}
.dim {{ color:#94a3b8; }}
footer {{ display:flex; justify-content:space-between; align-items:center; padding:16px 4px 0; color:#94a3b8; font-size:17px; }}
footer img {{ height:40px; width:auto; }}
</style></head>
<body>
<div class="window">
 <div class="title"><div class="controls"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div><span>box@linux: /workspace/backlog-bench/rtk</span></div>
 <div class="term">{body}</div>
</div>
<footer><div>Salidas guardadas de la prueba real · tokens tiktoken o200k_base · latencia mediana de 9 ejecuciones</div><img src="{(ROOT/'assets'/'filtro-digital-watermark.png').as_uri()}" alt="Filtro Digital"></footer>
</body></html>"""
out = ROOT / "rtk-terminal.html"
out.write_text(page, encoding="utf-8")
png = ROOT / "rtk-terminal.png"

js = r"""
const {chromium}=require(process.argv[1]);
(async()=>{
 const browser=await chromium.launch({executablePath:process.argv[2],headless:true,args:['--no-sandbox','--disable-gpu']});
 try {
  const page=await browser.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1});
  await page.goto(process.argv[3]);
  await page.evaluate(()=>document.fonts.ready);
  const height=await page.evaluate(()=>Math.ceil(document.body.getBoundingClientRect().height));
  await page.setViewportSize({width:1600,height});
  const check=await page.evaluate(()=>{
   const term=document.querySelector('.term').getBoundingClientRect();
   return {
    width:document.documentElement.scrollWidth,
    height:document.body.getBoundingClientRect().height,
    overflow:[...document.querySelectorAll('.line')].filter(e=>e.scrollWidth>e.clientWidth+1 || e.getBoundingClientRect().right>term.right).map(e=>e.textContent),
    images:[...document.images].every(i=>i.complete&&i.naturalWidth>0)
   };
  });
  console.log(JSON.stringify(check));
  if(check.width>1600 || check.overflow.length || !check.images) throw new Error('Terminal layout problem');
  await page.screenshot({path:process.argv[4],fullPage:true});
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
"""
playwright = os.environ.get("PLAYWRIGHT_MODULE", "/workspace/pruebas-ia/02-mcp-tokens/paquetes/node_modules/playwright")
chrome = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
subprocess.run(["node", "-e", js, playwright, chrome, out.as_uri(), str(png)], check=True, timeout=60)
print(png)
