from kiri_common import *
import datetime

ENV["DOCKER_CONFIG"]=str(RT/"docker-config")
ENV["DOCKER_HOST"]="unix://"+SOCK
R={"started_at":datetime.datetime.now().astimezone().isoformat(),"loadavg_before":os.getloadavg(),
"definitions":{
 "cold":"Daemon stopped and restarted for each run; image already present; OS page cache not dropped (shared machine).",
 "warm":"Repeated containers on the same already-running daemon after 5 warm-up runs.",
 "api_lifecycle":"Persistent Unix-socket HTTP connection: POST create + POST start + POST wait + DELETE. No CLI.",
 "cli":"New kiri process per run, which invokes Docker CLI: kiri run --rm alpine ...; includes process startup and output."
},"cold":[],"memory":{},"warm":{},"functional":{}}

def save():
 (BASE/"results/benchmark-raw.json").write_text(json.dumps(R,indent=2)+"\n")

def cli(args,check=True,timeout=60):
 t=time.perf_counter_ns()
 p=subprocess.run([BIN]+args,env=ENV,capture_output=True,text=True,timeout=timeout)
 d={"command":["kiri"]+args,"ms":ms(t),"exit_code":p.returncode,"stdout":p.stdout,"stderr":p.stderr}
 if check and p.returncode: raise RuntimeError(json.dumps(d))
 return d

def sample(label,n=5):
 samples=[]
 for i in range(n):
  m=memory()
  samples.append(m)
  if i==0:
   with open(BASE/f"logs/memory-{label}.txt","w") as f:
    for d in m:
     p=d["pid"]
     f.write(f"=== PID {p} {d['exe']} ===\n")
     for name in ["status","smaps_rollup"]:
      f.write(f"--- /proc/{p}/{name} ---\n"+Path(f"/proc/{p}/{name}").read_text()+"\n")
  time.sleep(1)
 names=sorted(set(d["Name"] for s in samples for d in s))
 summary={}
 for name in names:
  summary[name]={}
  for k in ["VmRSS_kb","smaps_Pss_kb","RssAnon_kb","RssFile_kb"]:
   vals=[sum(d.get(k,0) for d in s if d["Name"]==name) for s in samples]
   summary[name][k]=stats(vals)
 for k in ["VmRSS_kb","smaps_Pss_kb"]:
  summary.setdefault("total",{})[k]=stats([sum(d.get(k,0) for d in s) for s in samples])
 R["memory"][label]={"samples":samples,"summary":summary}
 print("memory",label,json.dumps({n:{k:v["median"] for k,v in x.items()} for n,x in summary.items()}),flush=True)
 save()

def demux(raw):
 out=bytearray(); i=0
 while i+8<=len(raw) and raw[i] in (0,1,2) and raw[i+1:i+4]==b"\0\0\0":
  n=int.from_bytes(raw[i+4:i+8],"big")
  out+=raw[i+8:i+8+n]; i+=8+n
 return bytes(out if i else raw).decode(errors="replace")

try:
 assert os.geteuid()==0
 R=json.loads((BASE/"results/benchmark-raw-part1.json").read_text())
 R["interruption"]="The controlling benchmark process was terminated by the tool runner during the final idle wait. The original daemon remained running. resume.py sampled that same daemon after more than 70 seconds idle, completed functional checks, and stopped it."
 last=datetime.datetime(2026,12,28,17,14,16,tzinfo=datetime.timezone.utc)
 R["resumed_idle_seconds_approx"]=(datetime.datetime.now(datetime.timezone.utc)-last).total_seconds()
 sample("idle_after_workload_70s")

 # Functional checks.
 F=R["functional"]
 F["echo"]=cli(["run","--rm","alpine:latest","echo","ok"],check=False)
 F["nonzero_exit"]=cli(["run","--rm","alpine:latest","sh","-c","exit 7"],check=False)
 bind=RT/"bind"; bind.mkdir(exist_ok=True)
 (bind/"hello.txt").write_text("bind-ok\n")
 F["bind_mount"]=cli(["run","--rm","-v",f"{bind}:/mnt:ro","alpine:latest","cat","/mnt/hello.txt"],check=False)
 F["detached_start"]=cli(["run","-d","--name","kiri-bench-check","alpine:latest","sleep","120"],check=False)
 F["exec"]=cli(["exec","kiri-bench-check","sh","-c","cat /etc/alpine-release; uname -r; cat /proc/1/cgroup; grep -E 'CapEff|NoNewPrivs|Seccomp' /proc/self/status"],check=False)
 F["dns"]=cli(["exec","kiri-bench-check","nslookup","example.com"],check=False)
 F["network_http"]=cli(["exec","kiri-bench-check","wget","-q","-T","10","-O","/dev/null","http://example.com"],check=False)
 F["memory_limit"]=cli(["run","--rm","--memory","64m","alpine:latest","cat","/sys/fs/cgroup/memory.max"],check=False)
 time.sleep(1)
 R["memory"]["running_container"]={"samples":[memory()]}
 F["stop"]=cli(["stop","-t","1","kiri-bench-check"],check=False)
 F["remove"]=cli(["rm","-f","kiri-bench-check"],check=False)
 F["published_port_start"]=cli(["run","-d","--name","kiri-bench-port","-p","127.0.0.1:18781:8080","alpine:latest","sh","-c","echo port-ok > /tmp/index.html; exec httpd -f -p 8080 -h /tmp"],check=False)
 try:
  import urllib.request
  last=None
  for _ in range(20):
   try:
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open("http://127.0.0.1:18781/",timeout=2) as resp:
     F["published_port"]={"ok":True,"body":resp.read().decode()}
     break
   except Exception as e:
    last=repr(e);time.sleep(.2)
  else: F["published_port"]={"ok":False,"error":last}
 finally:
  F["published_port_remove"]=cli(["rm","-f","kiri-bench-port"],check=False)
 F["build_cli_help"]=cli(["bench","--help"],check=False)
 F["remaining_containers"]=json.loads(api("GET","/containers/json?all=true")[1])
 R["image"]=json.loads(api("GET","/images/alpine:latest/json")[1])
 R["image"]={k:R["image"].get(k) for k in ["Id","RepoTags","RepoDigests","Architecture","Os","Size"]}
 R["version"]=json.loads(api("GET","/version")[1])
 for k,v in F.items(): print("functional",k,json.dumps(v),flush=True)
finally:
 stop()
 R["remaining_processes"]=processes()
 R["finished_at"]=datetime.datetime.now().astimezone().isoformat()
 R["loadavg_after"]=os.getloadavg()
 save()
 print("remaining processes",R["remaining_processes"],flush=True)
