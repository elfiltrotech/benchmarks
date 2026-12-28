import os, sys, time, json, subprocess, signal, socket, http.client, statistics
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
BIN = str(BASE / "artifacts/lite/usr/bin/kiri")
RT = Path("/tmp/kiri-bench")
SOCK = str(RT / "docker.sock")
ENV = {
 "PATH": str(BASE / "artifacts/lite/usr/bin") + ":/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
 "HOME": str(RT / "root-home"),
 "KIRI_DATA_DIR": str(RT / "root-data"),
 "KIRI_SOCKET": SOCK,
 "KIRI_HTTP_PORT": "18780",
 "KIRI_HTTPS_PORT": "18743",
 "KIRI_NO_UPDATE_CHECK": "1",
 "KIRI_FORGE_NO_AUTO_INSTALL": "1",
 "LANG": "C.UTF-8",
}
for k in ["HTTP_PROXY","HTTPS_PROXY","NO_PROXY","http_proxy","https_proxy","no_proxy","SSL_CERT_FILE","SSL_CERT_DIR"]:
 if k in os.environ: ENV[k] = os.environ[k]

class UnixHTTP(http.client.HTTPConnection):
 def __init__(self, timeout=60):
  super().__init__("localhost", timeout=timeout)
 def connect(self):
  self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
  self.sock.settimeout(self.timeout)
  self.sock.connect(SOCK)

conn = None
def api(method, path, body=None, ok=True, timeout=60):
 global conn
 data = None if body is None else json.dumps(body).encode()
 headers = {} if body is None else {"Content-Type":"application/json"}
 if conn is None: conn = UnixHTTP(timeout)
 try:
  conn.request(method, path, body=data, headers=headers)
  r = conn.getresponse()
  raw = r.read()
  status = r.status
  if r.will_close:
   conn.close(); conn=None
 except Exception:
  if conn:
   conn.close()
  conn=None
  raise
 if ok and status >= 400:
  raise RuntimeError(f"{method} {path}: HTTP {status}: {raw.decode(errors='replace')}")
 return status, raw

def ms(t): return (time.perf_counter_ns()-t)/1e6

def processes():
 out=[]
 for p in Path("/proc").iterdir():
  if not p.name.isdigit(): continue
  try:
   exe=os.readlink(p/"exe")
   if exe.startswith(str(BASE/"artifacts")):
    out.append(int(p.name))
  except OSError: pass
 return sorted(out)

daemon=None
def start():
 global daemon, conn
 RT.mkdir(exist_ok=True)
 Path(ENV["HOME"]).mkdir(exist_ok=True)
 log=open(BASE/"logs/daemon.log","ab",buffering=0)
 t=time.perf_counter_ns()
 daemon=subprocess.Popen([BIN,"daemon"],env=ENV,stdout=log,stderr=log,stdin=subprocess.DEVNULL,start_new_session=True)
 log.close()
 while ms(t)<20000:
  if daemon.poll() is not None:
   raise RuntimeError(f"daemon exited {daemon.returncode}")
  if os.path.exists(SOCK):
   try:
    api("GET","/_ping",timeout=2)
    return ms(t)
   except Exception: pass
  time.sleep(.002)
 raise RuntimeError("daemon readiness timeout")

def stop():
 global daemon, conn
 if conn:
  conn.close(); conn=None
 if daemon is not None and daemon.poll() is None:
  daemon.send_signal(signal.SIGTERM)
  try: daemon.wait(timeout=10)
  except subprocess.TimeoutExpired:
   print("SIGTERM timeout; killing own daemon",flush=True)
   daemon.kill(); daemon.wait()
 # Clean only processes launched from this benchmark's binaries.
 for p in processes():
  try: os.kill(p,signal.SIGTERM)
  except ProcessLookupError: pass
 for _ in range(50):
  if not processes(): break
  time.sleep(.1)
 for p in processes():
  try: os.kill(p,signal.SIGKILL)
  except ProcessLookupError: pass
 daemon=None

def lifecycle(cmd=None, network="bridge"):
 body={"Image":"alpine:latest","Cmd":cmd or ["true"],"HostConfig":{"NetworkMode":network}}
 t=time.perf_counter_ns()
 _,raw=api("POST","/containers/create",body)
 cid=json.loads(raw)["Id"]
 t1=time.perf_counter_ns()
 api("POST",f"/containers/{cid}/start")
 t2=time.perf_counter_ns()
 _,w=api("POST",f"/containers/{cid}/wait")
 t3=time.perf_counter_ns()
 code=json.loads(w).get("StatusCode")
 api("DELETE",f"/containers/{cid}?force=true")
 t4=time.perf_counter_ns()
 if code != 0: raise RuntimeError(f"container failed: {w!r}")
 return {"create_ms":(t1-t)/1e6,"start_ms":(t2-t1)/1e6,"wait_ms":(t3-t2)/1e6,"delete_ms":(t4-t3)/1e6,"total_ms":(t4-t)/1e6,"exit_code":code}

def memory():
 result=[]
 for p in processes():
  try:
   st=Path(f"/proc/{p}/status").read_text()
   sm=Path(f"/proc/{p}/smaps_rollup").read_text()
   d={"pid":p,"exe":os.readlink(f"/proc/{p}/exe")}
   for line in st.splitlines():
    k,_,v=line.partition(":")
    if k in ["Name","Threads"]: d[k]=v.strip()
    if k in ["VmRSS","VmHWM","VmSwap","RssAnon","RssFile","RssShmem"]: d[k+"_kb"]=int(v.split()[0])
   for line in sm.splitlines():
    k,_,v=line.partition(":")
    if k in ["Rss","Pss","Private_Clean","Private_Dirty","Shared_Clean","Shared_Dirty","Swap"]: d["smaps_"+k+"_kb"]=int(v.split()[0])
   result.append(d)
  except FileNotFoundError: pass
 return result

def stats(a):
 b=sorted(a)
 return {"n":len(a),"median":statistics.median(a),"mean":statistics.mean(a),"min":min(a),"max":max(a),"stdev":statistics.stdev(a) if len(a)>1 else 0}
