#!/usr/bin/env python3
import os, sys, json, subprocess, html, re, getpass, socket
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WORK = Path(__file__).resolve().parent
TMP = Path("/tmp/blood-check")
TMP.mkdir(exist_ok=True)

env = os.environ.copy()
for k in list(env):
    if k.startswith("BLOOD_") or k in ("CARGO_INCREMENTAL", "CARGO_TARGET_DIR", "RUSTFLAGS", "RIPGREP_CONFIG_PATH", "BGREP_CONFIG_PATH", "RIPGREP_THREADS", "BGREP_CACHE"):
        env.pop(k, None)
env["PATH"] = f"{ROOT}/tools/bin:{Path.home()}/.blood/bin:{Path.home()}/.cargo/bin:" + env.get("PATH", "")
env["LC_ALL"] = "C.UTF-8"

user = getpass.getuser()
cwd = str(ROOT)

search = [
    'export PATH="$PWD/tools/bin:$HOME/.blood/bin:$HOME/.cargo/bin:$PATH" BGREP_NO_CACHE=1',
    'blood --version; bgrep --version; rustc --version; rg --version | sed -n 1p; uname -sr; nproc',
    'python3 show_results.py search',
    "for t in bgrep rg; do for d in log_500mb.log dir_500mb; do\n"
    "  $t --no-config --color=never --no-filename --no-line-number 'ERROR.*timeout=[0-9]{3,4}' data/$d \\\n"
    "    | LC_ALL=C sort > /tmp/blood-check/$t-$d.txt\n"
    "done; done",
    "(cd /tmp/blood-check && sha256sum bgrep-*.txt rg-*.txt && \\\n  cmp bgrep-log_500mb.log.txt rg-log_500mb.log.txt && \\\n  cmp bgrep-dir_500mb.txt rg-dir_500mb.txt && echo 'parity OK')",
]

compile_ = json.loads("[\"export PATH=\\\"$PWD/tools/bin:$HOME/.blood/bin:$HOME/.cargo/bin:$PATH\\\"\",\"blood --version; rustc --version; cargo --version\",\"python3 show_results.py compile\",\"for b in blood-app rust/release/app rust_incremental/release/app; do\\n  compiler-cache/$b 42 > /tmp/blood-check/${b%%/*}.out\\ndone\",\"(cd /tmp/blood-check && for f in blood-app.out rust.out rust_incremental.out; do\\n  printf '%-21s %s  ' \\\"$f\\\" \\\"$(cat $f)\\\"; sha256sum < \\\"$f\\\" | cut -d ' ' -f 1\\ndone)\",\"(cd /tmp/blood-check && cmp blood-app.out rust.out && \\\\\\n  cmp blood-app.out rust_incremental.out && echo 'parity OK')\"]")

def run_session(name, commands):
    # Run all commands in one persistent shell so exports carry over.
    marker = "__BLOOD_CAPTURE_BOUNDARY_7f31__"
    script = "set -o pipefail\n"
    for i, cmd in enumerate(commands):
        script += cmd + "\n"
        script += f'rc=$?\nprintf "\\n{marker}%s:%s\\n" {i} "$rc"\n'
    p = subprocess.run(["bash", "--noprofile", "--norc", "-c", script], cwd=ROOT, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    chunks = p.stdout.split(marker)
    entries = []
    for i, cmd in enumerate(commands):
        raw = chunks[i]
        if i > 0:
            _, raw = raw.split("\n", 1)
        # Remove the newline added by the marker printf.
        if raw.endswith("\n"):
            raw = raw[:-1]
        status = chunks[i+1].split("\n", 1)[0]
        entries.append({"command": cmd, "output": raw, "status": status})
    (WORK / f"{name}-session.json").write_text(json.dumps(entries, indent=2, ensure_ascii=False))
    return entries


from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2
W = 1440
FONT = "/usr/share/fonts/truetype/sand-box/google/JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf"
def font(size, weight="Regular", path=FONT):
    f = ImageFont.truetype(path, int(size*S))
    f.set_variation_by_name(weight)
    return f

SIZE = 16
regular = font(SIZE)
bold = font(SIZE, "Bold")
titlefont = font(14, "SemiBold", "/usr/share/fonts/truetype/sand-box/google/IBM Plex Sans/IBMPlexSans-VariableFont_wdth,wght.ttf")
CW = regular.getlength("M") / S
LH = 24

FG = (216,220,229)
WHITE = (242,243,245)
GREEN = (166,227,161)
CYAN = (137,220,235)
YELLOW = (249,226,175)
BLUE = (137,180,250)
GRAY = (147,153,178)

def prompt():
    return [(user,GREEN,True),(":",GRAY,False),(cwd,BLUE,True),("$ ",WHITE,False)]

def command(line):
    parts = re.split(r"('[^']*'|\"[^\"]*\")", line)
    return [(p, YELLOW if i%2 else WHITE, False) for i,p in enumerate(parts) if p]

def output(line):
    if "\x1b" in line:
        result=[]; pos=0; color=FG; b=False
        for m in re.finditer(r"\x1b\[([0-9;]*)m",line):
            if m.start()>pos: result.append((line[pos:m.start()],color,b))
            code=m.group(1)
            if code.startswith("38;2;"):
                color=tuple(map(int,code.split(";")[2:])); b=False
            elif code=="1":
                color=WHITE; b=True
            else:
                color=FG; b=False
            pos=m.end()
        if pos<len(line): result.append((line[pos:],color,b))
        return result
    result=[]; pos=0
    for m in re.finditer(r"\b[0-9a-f]{64}\b|\bOK$",line):
        if m.start()>pos: result.append((line[pos:m.start()],FG,False))
        result.append((m.group(), GREEN if m.group()=="OK" else CYAN, m.group()=="OK"))
        pos=m.end()
    if pos<len(line): result.append((line[pos:],FG,False))
    return result

def build(name, entries, outname):
    lines=[]
    for i,e in enumerate(entries):
        if not e["status"].endswith(":0"):
            raise RuntimeError(e)
        if i: lines.append(("gap",None))
        for j,cl in enumerate(e["command"].split("\n")):
            lines.append(("text",(prompt() if j==0 else [("> ",GRAY,False)])+command(cl)))
        if e["output"]:
            for ol in e["output"].splitlines():
                lines.append(("text",output(ol)))
    lines.append(("gap",None))
    lines.append(("cursor",prompt()))

    margin=32; title_h=44; pad_x=28; pad_top=22; pad_bottom=24
    content_h=sum(10 if k=="gap" else LH for k,_ in lines)
    H=margin*2+title_h+pad_top+content_h+pad_bottom
    im=Image.new("RGB",(W*S,H*S),(16,18,24))
    d=ImageDraw.Draw(im)
    for y in range(H*S):
        t=y/(H*S-1)
        col=tuple(round(a+(b-a)*t) for a,b in zip((29,32,42),(15,17,22)))
        d.line([(0,y),(W*S,y)],fill=col)

    def box(x0,y0,x1,y1): return tuple(round(v*S) for v in (x0,y0,x1,y1))
    x0,y0,x1,y1=margin,margin,W-margin,H-margin
    shadow=Image.new("L",im.size,0)
    ImageDraw.Draw(shadow).rounded_rectangle(box(x0,y0+10,x1,y1+12),radius=12*S,fill=170)
    shadow=shadow.filter(ImageFilter.GaussianBlur(13*S))
    im.paste((0,0,0),(0,0),shadow)

    win=Image.new("RGB",im.size,(17,19,24))
    wd=ImageDraw.Draw(win)
    wd.rectangle(box(x0,y0,x1,y0+title_h),fill=(29,32,40))
    wd.line(box(x0,y0+title_h,x1,y0+title_h),fill=(43,47,58),width=S)
    wd.text((W*S/2,(y0+title_h/2)*S),f"{user}: {cwd}",font=titlefont,fill=(194,199,210),anchor="mm")
    for idx in range(3):
        cx=x1-86+idx*32; cy=y0+title_h/2
        wd.ellipse(box(cx-12,cy-12,cx+12,cy+12),fill=(43,47,58))
        ic=(184,189,201); lw=round(1.3*S)
        if idx==0:
            wd.line(box(cx-4,cy+2,cx+4,cy+2),fill=ic,width=lw)
        elif idx==1:
            wd.rectangle(box(cx-4,cy-4,cx+4,cy+4),outline=ic,width=lw)
        else:
            wd.line(box(cx-4,cy-4,cx+4,cy+4),fill=ic,width=lw)
            wd.line(box(cx-4,cy+4,cx+4,cy-4),fill=ic,width=lw)

    y=y0+title_h+pad_top
    plain=[]
    maxcols=int((x1-x0-2*pad_x)/CW)
    for kind,segs in lines:
        if kind=="gap":
            y+=10; continue
        col=0; text=""
        for txt,color,b in segs:
            f=bold if b else regular
            for ch in txt:
                if ch!=" ":
                    wd.text(((x0+pad_x+col*CW)*S,(y+18)*S),ch,font=f,fill=color,anchor="ls")
                col+=1
            text+=txt
        if kind=="cursor":
            wd.rectangle(box(x0+pad_x+col*CW,y+3,x0+pad_x+(col+1)*CW-1,y+21),fill=(205,214,244))
        if col>maxcols:
            raise RuntimeError(f"Line too long ({col}>{maxcols}): {text}")
        plain.append(text)
        y+=LH

    mask=Image.new("L",im.size,0)
    ImageDraw.Draw(mask).rounded_rectangle(box(x0,y0,x1,y1),radius=12*S,fill=255)
    im.paste(win,(0,0),mask)
    ImageDraw.Draw(im).rounded_rectangle(box(x0,y0,x1,y1),radius=12*S,outline=(55,60,73),width=S)
    out=ROOT/outname
    im.save(out,dpi=(192,192))
    print(name,im.size,"max columns:",max(map(len,plain)),"/",maxcols)
    print("\n".join(plain))

if __name__=="__main__":
    for name,cmds,out in [("search",search,"terminal-01-search.png"),("compile",compile_,"terminal-02-compile.png")]:
        build(name,run_session(name,cmds),out)
