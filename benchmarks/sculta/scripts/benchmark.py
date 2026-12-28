#!/usr/bin/env python3
import os, sys, json, subprocess, time, statistics, tempfile, shutil, re, platform
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import verify, sha
from mcp_check import start

ROOT=Path(__file__).resolve().parents[1]
S=str(ROOT/"binaries/sculta")
B=os.environ.get("BLENDER_BIN") or shutil.which("blender") or "/tmp/sculta-blender/blender-5.3.0-linux-x64/blender"
N=11
ENV=dict(os.environ,LC_ALL="C",LANG="C")
TMP=Path(tempfile.mkdtemp(prefix="sculta-bench-"))

def stats(a):
    return {"n":len(a),"median":statistics.median(a),"min":min(a),"max":max(a),"mean":statistics.mean(a)}

def run(cmd):
    t=time.perf_counter_ns()
    p=subprocess.run(cmd,cwd=ROOT,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=120)
    ms=(time.perf_counter_ns()-t)/1e6
    if p.returncode: raise RuntimeError(f"{cmd}\n{p.stdout}\n{p.stderr}")
    return ms,p.stdout,p.stderr

def blender_cmd(out,mode="flange",solver="MANIFOLD"):
    return [B,"--background","--factory-startup","--offline-mode","--python-exit-code","1",
            "--python",str(ROOT/"scripts/blender_flange.py"),"--",str(out),mode,solver]

def sculta(fmt,model="flange",render=False):
    c=[S,"eval","--strict","--out",str(TMP/f"sculta-{model}.{fmt}")]
    if render: c += ["--render",str(TMP/"preview.png"),"--view","iso","--size","512"]
    return c+[str(ROOT/f"artifacts/{model}.sculta")]

def main():
    started=datetime.now(ZoneInfo("America/New_York")).isoformat()
    load0=os.getloadavg()
    cases={
      "sculta_glb":(sculta("glb"),TMP/"sculta-flange.glb"),
      "sculta_stl":(sculta("stl"),TMP/"sculta-flange.stl"),
      "sculta_obj":(sculta("obj"),TMP/"sculta-flange.obj"),
      "sculta_step":(sculta("step"),TMP/"sculta-flange.step"),
      "sculta_3mf":(sculta("3mf"),TMP/"sculta-flange.3mf"),
      "sculta_glb_preview":(sculta("glb",render=True),TMP/"sculta-flange.glb"),
      "sculta_flange72_glb":(sculta("glb","flange72"),TMP/"sculta-flange72.glb"),
    }
    has_b=Path(B).is_file()
    if has_b:
        cases["blender_glb_manifold"]=(blender_cmd(TMP/"blender-MANIFOLD.glb"),TMP/"blender-MANIFOLD.glb")
        cases["blender_glb_exact"]=(blender_cmd(TMP/"blender-EXACT.glb","flange","EXACT"),TMP/"blender-EXACT.glb")
        cases["blender_version"] = ([B,"--version"],None)
    cases["sculta_version"]=([S,"--version"],None)

    data={k:{"command":c,"wall_ms":[],"peak_rss_kib":[],"sha256":[],"internal_ms":[]} for k,(c,o) in cases.items()}
    def execute(k,record):
        c,o=cases[k]
        if o and o.exists(): o.unlink()
        ms,out,err=run(c)
        if o: assert o.is_file() and o.stat().st_size>0
        if record:
            d=data[k]; d["wall_ms"].append(ms)
            if o: d["sha256"].append(sha(o))
            m=re.search(r"INTERNAL_MS=([0-9.]+)",out)
            if m: d["internal_ms"].append(float(m.group(1)))

    for k in cases: execute(k,False)
    names=list(cases)
    for i in range(N):
        order=names[i%len(names):]+names[:i%len(names)]
        if i%2: order=order[::-1]
        for k in order: execute(k,True)
        print(f"timing round {i+1}/{N}",flush=True)

    (ROOT/"results/time").mkdir(exist_ok=True)
    for k,(c,o) in cases.items():
        for i in range(N):
            report=TMP/"time.txt"
            run(["/usr/bin/time","-v","-o",str(report)]+c)
            txt=report.read_text()
            rss=int(re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",txt).group(1))
            data[k]["peak_rss_kib"].append(rss)
            if i==0: (ROOT/f"results/time/{k}.txt").write_text(txt)
    print("memory done",flush=True)

    for k,d in data.items():
        d["time_ms"]=stats(d["wall_ms"])
        d["rss_kib"]=stats(d["peak_rss_kib"])
        if d["internal_ms"]: d["internal_time_ms"]=stats(d["internal_ms"])
        if d["sha256"]: d["deterministic_output"]=len(set(d["sha256"]))==1
        o=cases[k][1]
        if o:
            run(cases[k][0])
            d["output_verification"]=verify(o)

    # Persistent MCP session: one server, repeated generation and export.
    code=(ROOT/"artifacts/flange.sculta").read_text()
    t=time.perf_counter_ns()
    m,init=start()
    init_ms=(time.perf_counter_ns()-t)/1e6
    tools=m.call("tools/list",{})["result"]["tools"]
    mcp_times=[]
    mcp_out=ROOT/"artifacts/flange-mcp.glb"
    for i in range(N+1):
        m.call("tools/call",{"name":"tx","arguments":{"action":"reset"}})
        if mcp_out.exists(): mcp_out.unlink()
        t=time.perf_counter_ns()
        r=m.call("tools/call",{"name":"eval","arguments":{"code":code,"strict":True,"inline":False,"out":[str(mcp_out)]}})
        ms=(time.perf_counter_ns()-t)/1e6
        assert "error" not in r and not r.get("result",{}).get("isError"),r
        assert mcp_out.exists() and mcp_out.stat().st_size>0
        if i: mcp_times.append(ms)
    mem={}
    for line in Path(f"/proc/{m.p.pid}/status").read_text().splitlines():
        if line.startswith(("VmRSS:","VmHWM:")):
            mem[line.split(":")[0]]=int(line.split()[1])
    inspect=m.call("tools/call",{"name":"inspect","arguments":{}})
    (ROOT/"results/mcp-session.json").write_text(json.dumps(m.log,indent=2,ensure_ascii=False))
    m.close()

    result={
      "started_at":started,
      "methodology":{"runs":N,"warmup_runs":1,
        "timing":"Wall time of a fresh process, including startup, generation and writing output. OS filesystem caches were not dropped.",
        "memory":"Separate runs under GNU /usr/bin/time -v; maximum resident set size.",
        "order":"Interleaved, rotating and alternating order."},
      "cases":data,
      "mcp":{"server":init.get("result",{}).get("serverInfo"),"tool_count":len(tools),
             "tools":[t["name"] for t in tools],
             "tools_json_compact_bytes":len(json.dumps(tools,separators=(",",":"),ensure_ascii=False).encode()),
             "initialize_ms":init_ms,"persistent_eval_export_ms":stats(mcp_times),
             "runs_ms":mcp_times,"memory_kib_after_runs":mem},
    }
    if has_b:
        _,out,err=run(blender_cmd(TMP/"persistent.glb","persistent"))
        persistent=json.loads(next(l.split("=",1)[1] for l in out.splitlines() if l.startswith("PERSISTENT_RESULT=")))
        persistent["time_ms"]=stats(persistent["runs_ms"])
        result["blender_persistent"]=persistent
        _,out,err=run(blender_cmd(ROOT/"artifacts/flange.glb","import"))
        result["blender_import_sculta_glb"]=json.loads(next(l.split("=",1)[1] for l in out.splitlines() if l.startswith("IMPORT_RESULT=")))
        sm=data["sculta_glb"]["time_ms"]["median"]
        result["comparison"]={
          "blender_manifold_over_sculta_time":data["blender_glb_manifold"]["time_ms"]["median"]/sm,
          "blender_exact_over_sculta_time":data["blender_glb_exact"]["time_ms"]["median"]/sm,
          "blender_manifold_over_sculta_rss":data["blender_glb_manifold"]["rss_kib"]["median"]/data["sculta_glb"]["rss_kib"]["median"],
          "blender_persistent_over_sculta_mcp_time":persistent["time_ms"]["median"]/statistics.median(mcp_times)
        }
    result["load_average_start"]=load0
    result["load_average_end"]=os.getloadavg()
    result["finished_at"]=datetime.now(ZoneInfo("America/New_York")).isoformat()
    (ROOT/"results/benchmark.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    shutil.rmtree(TMP)
    for k,d in data.items():
        print(k,round(d["time_ms"]["median"],3),"ms",d["rss_kib"]["median"],"KiB",d.get("deterministic_output"))
    print(json.dumps({k:v for k,v in result.items() if k in ["mcp","blender_persistent","comparison","blender_import_sculta_glb"]},indent=2))

if __name__=="__main__": main()
