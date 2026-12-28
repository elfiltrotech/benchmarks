#!/usr/bin/env python3
import html, json, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
s = json.loads((ROOT / "results/summary.json").read_text())
assets = ROOT / "assets"
assets.mkdir(exist_ok=True)
wm = assets / "filtro-digital-watermark.png"
if not wm.exists():
    shutil.copy(Path(__file__).resolve().parents[3] / "docs/assets/filtro-digital-watermark.png", wm)

def num(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")

names = {
 "tinyasr": ("TinyASR", "INT4 · Rust"),
 "whisper-tiny": ("Whisper tiny", "int8 · faster-whisper"),
 "whisper-base": ("Whisper base", "int8 · faster-whisper"),
 "whisper-small": ("Whisper small", "int8 · faster-whisper"),
}
clips = ["01_clean", "02_human", "03_technical", "04_clean_noisy", "05_technical_noisy"]
models = s["models"]

def values(m):
 d = models[m]; o = d["overall"]
 return [d["disk_mb"], o["peak_rss_mib"], o["rtf_wall"]] + [d["clips"][c]["all_runs"]["wer"]*100 for c in clips]

best = [min(values(m)[i] for m in models) for i in range(8)]
rows = ""
for m in models:
 d = models[m]
 cells = ""
 for i, v in enumerate(values(m)):
   if i == 0: txt = num(v, 1)
   elif i == 1: txt = num(v, 0)
   elif i == 2: txt = num(v, 3)
   else: txt = num(v, 1) + "%"
   cls = "best" if abs(v-best[i]) < 1e-9 else ""
   if i == 3: cls += " sep"
   cells += f'<td class="{cls}">{txt}</td>'
 n, sub = names[m]
 rows += f'<tr class="{"main" if m=="tinyasr" else ""}"><th class="model">{n}<span>{sub}</span></th>{cells}</tr>'

t = models["tinyasr"]["clips"]
doc = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1600px; height:1000px; overflow:hidden;
 background:radial-gradient(circle at 12% 10%, #151e31 0%, #0b0f17 55%, #070a10 100%);
 color:#f1f5f9; font-family:Inter,"DejaVu Sans","Liberation Sans",sans-serif;
 padding:34px 52px 28px; display:flex; flex-direction:column; }}
.badge {{ align-self:flex-start; background:rgba(245,158,11,.12); border:1px solid rgba(245,158,11,.35);
 color:#fbbf24; font-size:17px; font-weight:700; letter-spacing:.08em; padding:6px 15px; border-radius:999px; }}
h1 {{ font-size:48px; line-height:1.1; letter-spacing:-.025em; margin-top:12px; font-weight:800; }}
.subtitle {{ color:#a8b5c7; font-size:22px; margin-top:10px; }}
table {{ width:100%; border-collapse:separate; border-spacing:0 6px; margin-top:12px; table-layout:fixed; }}
col.model {{ width:270px; }}
thead th {{ color:#cbd5e1; font-size:20px; line-height:1.2; font-weight:650; padding:0 5px 5px; text-align:center; vertical-align:bottom; }}
thead th small {{ display:block; color:#94a3b8; font-size:17px; font-weight:500; margin-top:4px; }}
thead .group {{ color:#fbbf24; font-size:18px; letter-spacing:.08em; text-transform:uppercase; padding-bottom:10px; }}
tbody tr {{ background:#111827; }}
tbody td, tbody .model {{ height:78px; text-align:center; font-size:27px; font-weight:600;
 border-top:1px solid #263244; border-bottom:1px solid #263244; font-variant-numeric:tabular-nums; }}
tbody .model {{ text-align:left; padding-left:20px; font-size:26px; border-left:1px solid #263244; border-radius:12px 0 0 12px; }}
tbody td:last-child {{ border-right:1px solid #263244; border-radius:0 12px 12px 0; }}
.model span {{ display:block; font-size:17px; color:#94a3b8; font-weight:500; margin-top:4px; }}
tbody tr.main {{ background:#102b2b; }}
tbody tr.main td, tbody tr.main .model {{ border-color:#23685e; }}
td.best {{ color:#6ee7b7; font-weight:800; }}
td.sep {{ border-left:1px solid #334155; }}
.examples {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; margin-top:12px; }}
.example {{ background:rgba(15,23,42,.86); border:1px solid #263244; border-radius:14px; padding:15px 22px; }}
.example h2 {{ font-size:21px; margin-bottom:10px; }}
.good {{ color:#6ee7b7; }} .bad {{ color:#fbbf24; }}
.example p {{ font-size:22px; line-height:1.36; color:#e2e8f0; }}
.example b {{ color:#fff; }}
.note {{ color:#a8b5c7; font-size:18px; line-height:1.4; margin-top:12px; }}
footer {{ margin-top:auto; display:flex; align-items:center; justify-content:space-between;
 border-top:1px solid rgba(148,163,184,.2); padding-top:14px; }}
footer .source {{ font-size:17px; color:#94a3b8; line-height:1.4; }}
footer img {{ height:54px; width:auto; object-fit:contain; }}
</style></head>
<body>
<div class="badge">PRUEBA LOCAL · VOZ A TEXTO EN ESPAÑOL</div>
<h1>TinyASR vs. Whisper: rápido y ligero, no perfecto</h1>
<div class="subtitle">5 audios · 77,1 segundos · 3 repeticiones por modelo · CPU Linux, 4 hilos, sin conexión</div>
<table>
<colgroup><col class="model"><col><col><col><col><col><col><col><col></colgroup>
<thead>
<tr><th></th><th colspan="3" class="group">Recursos y velocidad</th><th colspan="5" class="group">WER: palabras con error</th></tr>
<tr><th style="text-align:left;padding-left:20px">Modelo</th>
<th>Disco<small>MB</small></th><th>RAM pico<small>MiB</small></th><th>RTF<small>tiempo / audio</small></th>
<th>Cotidiano<small>voz sintética</small></th><th>Humana<small>FLEURS</small></th><th>Técnico<small>sin ruido</small></th>
<th>Cotidiano<small>con ruido</small></th><th>Técnico<small>con ruido</small></th></tr>
</thead>
<tbody>{rows}</tbody>
</table>
<div class="examples">
<div class="example"><h2 class="good">TinyASR: voz humana, 0% de error</h2>
<p>“{html.escape(t["02_human"]["transcript"])}”</p></div>
<div class="example"><h2 class="bad">TinyASR: errores en términos técnicos</h2>
<p>ripgrep → <b>“recrept”</b><br>SHA-256 → <b>“SAR 256”</b><br>parque → <b>“partido”</b> (con ruido)</p></div>
</div>
<div class="note">En verde, el mejor valor de cada columna (menos es mejor). RTF incluye el arranque y la carga del modelo.<br>
Ruido real de lluvia y teclado a 5 dB SNR. Muestra pequeña: 4 de los 5 audios usan voz sintética. No se probó Whisper Large.</div>
<footer><div class="source">TinyASR 0.1.0 (en-es-it-pt) · faster-whisper 1.2.1 · Intel Xeon, 8 vCPU<br>Prueba propia del 28 de diciembre de 2026</div>
<img src="assets/filtro-digital-watermark.png" alt="Filtro Digital · @elfiltrotech"></footer>
</body></html>
"""
out = ROOT / "tinyasr-spanish-chart.html"
out.write_text(doc)
png = ROOT / "tinyasr-spanish-chart.png"
subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=1", "--window-size=1600,1000",
                f"--screenshot={png}", out.as_uri()], check=True, capture_output=True)
print(png)
