#!/usr/bin/env python3
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "results/search.json").read_text())
C = json.loads((ROOT / "results/compile.json").read_text())
WM = Path(__file__).resolve().parents[3] / "docs/assets/filtro-digital-watermark.png"

K = 2
W, H = 1200, 1600
BG = "#0B0F17"
CARD = "#161E2E"
BORDER = "#243047"
WHITE = "#F8FAFC"
MUTED = "#AAB6C8"
RED = "#EF4444"
CYAN = "#38BDF8"
ORANGE = "#F97316"

img = Image.new("RGB", (W*K, H*K), BG)
d = ImageDraw.Draw(img)
FONT = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
fonts = {}
def font(size, weight="Regular"):
    key = (size, weight)
    if key not in fonts:
        f = ImageFont.truetype(FONT, int(size*K))
        f.set_variation_by_name(weight)
        fonts[key] = f
    return fonts[key]

boxes = []
def text(x, y, s, size=18, color=WHITE, weight="Regular", anchor="lt"):
    f = font(size, weight)
    d.text((x*K, y*K), s, font=f, fill=color, anchor=anchor)
    bb = d.textbbox((x*K, y*K), s, font=f, anchor=anchor)
    boxes.append((s, tuple(v/K for v in bb)))

def rect(x, y, w, h, fill, radius=0, outline=None):
    d.rounded_rectangle((x*K,y*K,(x+w)*K,(y+h)*K), radius=radius*K, fill=fill, outline=outline, width=K if outline else 1)

def num(v, digits):
    return f"{v:.{digits}f}".replace(".", ",")

def fmt(ms):
    if ms >= 1000:
        return num(ms/1000, 2) + " s"
    if ms < 10:
        return num(ms, 2) + " ms"
    if ms < 100:
        return num(ms, 1) + " ms"
    return num(ms, 0) + " ms"

def winner(items):
    ordered = sorted(items, key=lambda x: x[1])
    best, second = ordered[0], ordered[1]
    ratio = second[1] / best[1]
    if ratio < 1.05:
        return "Empate técnico", MUTED
    return f"Gana {best[3]} · {num(ratio, 2)}×", best[2]

def card(x, y, w, h, title, items, subtitle=None):
    rect(x, y, w, h, CARD, 14, BORDER)
    text(x+20, y+16, title, 20, WHITE, "Bold")
    win, col = winner(items)
    text(x+w-20, y+18, win, 16, col, "SemiBold", "rt")
    top = y + 52
    if subtitle:
        text(x+20, y+43, subtitle, 14, MUTED)
        top = y + 68
    maxv = max(it[1] for it in items)
    label_w = 142 if w < 700 else 230
    value_w = 86
    bx = x + 20 + label_w
    bw = w - 40 - label_w - value_w
    step = (h - (top-y) - 10) / len(items)
    for i, (label, val, color, _) in enumerate(items):
        cy = top + step*i + step/2
        text(x+20, cy, label, 16, "#DCE4F0", "Medium", "lm")
        bh = 20
        rect(bx, cy-bh/2, bw, bh, "#0F1521", 5)
        rect(bx, cy-bh/2, max(4, bw*val/maxv), bh, color, 5)
        text(x+w-20, cy, fmt(val), 16, WHITE, "Bold", "rm")

def search_items(tid):
    r = S["tests"][tid]["results"]
    return [
        ("bgrep", r["bgrep"]["median_ms"], RED, "Blood"),
        ("ripgrep 16", r["rg16"]["median_ms"], CYAN, "Rust"),
    ]

def comp_items(tid):
    r = C["results"][tid]
    items = [
        ("Blood", r["blood"]["median_ms"], RED, "Blood"),
        ("Rust", r["rust"]["median_ms"], CYAN, "Rust"),
    ]
    return items

# Header
text(44, 32, "FILTRO DIGITAL  /  EXPERIMENTO REPRODUCIBLE", 15, "#94A3B8", "Bold")
text(44, 60, "BLOOD vs RUST · PRUEBA REAL EN LINUX", 46, WHITE, "ExtraBold")
text(44, 122, "Blood 0.0.25 · bgrep 0.1.9   |   Rust 1.101.0 · ripgrep 16.0.0", 19, "#DCE4F0", "Medium")
text(44, 151, "Intel Xeon · 8 vCPU con AVX2 · 15 GB RAM · Debian 13", 17, MUTED)

# Legend
ly = 187
for x, col, label in [(44, RED, "Blood"), (160, CYAN, "Rust (predeterminado)"), (414, ORANGE, "Rust con CARGO_INCREMENTAL=1")]:
    rect(x, ly+2, 16, 16, col, 4)
    text(x+25, ly+10, label, 16, WHITE, "Medium", "lm")
text(1156, ly+10, "Mediana · menos tiempo es mejor", 16, MUTED, "Medium", "rm")

# Search
y = 226
text(44, y, "A. Búsqueda de errores en logs", 27, WHITE, "Bold")
text(1156, y+6, "9 ejecuciones por herramienta · caché de disco caliente", 15, MUTED, "Regular", "rt")

cw = (1112-16)/2
ch = 146
gap = 12
start = 270
ordered = [
 ("startup","Arranque · archivo de 1 KB"),
 ("dir_500mb_default","Carpeta 500 MB · automático"),
 ("50mb_1t","Log de 50 MB · 1 hilo"),
 ("50mb_default","50 MB · hilos automáticos"),
 ("500mb_1t","Log de 500 MB · 1 hilo"),
 ("500mb_default","500 MB · hilos automáticos"),
]
ordered = [ordered[2], ordered[3], ordered[4], ordered[5], ordered[0], ordered[1]]
for i,(tid,title) in enumerate(ordered):
    x = 44 + (i%2)*(cw+16)
    yy = start + (i//2)*(ch+gap)
    card(x, yy, cw, ch, title, search_items(tid))

note_y = start + 3*(ch+gap) + 2
text(44, note_y, "En un solo archivo, ripgrep usa 1 hilo incluso en modo automático; bgrep puede repartir el trabajo.", 15, MUTED)
text(44, note_y+23, "La carpeta contiene los mismos 500 MB divididos en 50 archivos. Todas las búsquedas dieron resultados idénticos.", 15, MUTED)

# Compilation
y = note_y + 62
text(44, y, "B. Compilación de un proyecto equivalente", 27, WHITE, "Bold")
text(1156, y+6, "5 ejecuciones · 10 módulos · 2.500 funciones", 15, MUTED, "Regular", "rt")
text(44, y+39, "Unas 50.000 líneas por lenguaje, sin dependencias externas. Cada prueba inicial parte de una caché vacía.", 16, MUTED)

cy = y + 72
comp_cards = [
 ("cold_check","Verificación inicial (check)"),
 ("cold_release","Compilación release inicial"),
]
for i,(tid,title) in enumerate(comp_cards):
    card(44+i*(cw+16), cy, cw, ch, title, comp_items(tid))

cy2 = cy + ch + gap
card(44, cy2, cw, ch, "Verificación tras editar 1 línea", comp_items("warm_check"))

# Right-hand card: explain what incremental compilation changed.
rx = 44 + cw + 16
rect(rx, cy2, cw, ch, CARD, 14, BORDER)
text(rx+20, cy2+18, "El detalle de la recompilación", 20, WHITE, "Bold")
base = C["results"]["warm_release"]["rust"]["median_ms"]
inc = C["results"]["warm_release"]["rust_incremental"]["median_ms"]
text(rx+20, cy2+55, "Activar CARGO_INCREMENTAL=1 acelera", 17, "#DCE4F0")
text(rx+20, cy2+80, "la recompilación release de Rust en esta prueba.", 17, "#DCE4F0")
text(rx+20, cy2+110, f"{fmt(base)}  →  {fmt(inc)}   ({num(base/inc, 2)}× más rápido)", 19, ORANGE, "Bold")

cy3 = cy2 + ch + gap
warm = [
 ("Blood", C["results"]["warm_release"]["blood"]["median_ms"], RED, "Blood"),
 ("Rust predeterminado", base, CYAN, "Rust"),
 ("Rust incremental", inc, ORANGE, "Rust incremental"),
]
card(44, cy3, 1112, 174, "Recompilación release tras editar 1 línea", warm)
end = cy3 + 174
print("content end", end)

# Footer
fy = 1430
d.line((44*K,fy*K,1156*K,fy*K), fill=BORDER, width=K)
text(600, fy+18, "Pruebas sintéticas en una máquina virtual compartida. Cada tarjeta tiene su propia escala.", 15, MUTED, anchor="mt")

# Extract watermark foreground from its opaque dark background.
wm = Image.open(WM).convert("RGB")
a = np.asarray(wm).astype(np.float32)
# Estimate background independently for each column from the top and bottom edges.
topbg = np.median(a[:3,:,:], axis=0)
botbg = np.median(a[-3:,:,:], axis=0)
t = np.linspace(0,1,a.shape[0])[:,None,None]
bg = topbg[None,:,:]*(1-t) + botbg[None,:,:]*t
diff = np.max(a-bg, axis=2)
alpha = np.clip((diff-24)/(210-24), 0, 1)
# Remove faint grid lines.
alpha[diff < 24] = 0
# Recover foreground color.
safe = np.maximum(alpha[:,:,None], 1e-6)
fg = np.clip((a-bg*(1-alpha[:,:,None]))/safe, 0, 255)
# Use a brighter alpha curve while retaining antialiasing.
alpha2 = np.clip((diff-24)/115, 0, 1)
safe2 = np.maximum(alpha2[:,:,None], 1e-6)
fg = np.where(alpha2[:,:,None] > 0, np.clip((a - bg*(1-alpha2[:,:,None])) / safe2, 0, 255), 0)
rgba = np.dstack([fg, alpha2*255]).astype(np.uint8)
mark = Image.fromarray(rgba, "RGBA")
bbox = mark.getchannel("A").point(lambda p: 255 if p > 12 else 0).getbbox()
if bbox:
    mark = mark.crop(bbox)
target_w = 410
target_h = round(mark.height * target_w / mark.width)
mark = mark.resize((target_w*K, target_h*K), Image.Resampling.LANCZOS)
mark.save(ROOT / "results/watermark-transparent.png")
img = img.convert("RGBA")
img.alpha_composite(mark, ((W*K-mark.width)//2, int(1500*K)))
img = img.convert("RGB")
img.save(ROOT / "blood-vs-rust-chart.png", dpi=(192,192))
img.resize((W,H), Image.Resampling.LANCZOS).save(ROOT / "results/chart-preview.png")

# Detect text collisions and clipping.
for i,(s,b) in enumerate(boxes):
    if b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > H:
        print("CLIP",s,b)
    for s2,b2 in boxes[i+1:]:
        if min(b[2],b2[2])-max(b[0],b2[0]) > 1 and min(b[3],b2[3])-max(b[1],b2[1]) > 1:
            print("OVERLAP",repr(s),repr(s2))
