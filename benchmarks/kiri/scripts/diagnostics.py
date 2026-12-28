from kiri_common import *
import datetime, urllib.request

ENV["DOCKER_CONFIG"]=str(RT/"docker-config")
ENV["DOCKER_HOST"]="unix://"+SOCK
R={}
def run(label,args,timeout=30):
 t=time.perf_counter_ns()
 try:
  p=subprocess.run([BIN]+args,env=ENV,capture_output=True,text=True,timeout=timeout)
  d={"command":["kiri"]+args,"exit_code":p.returncode,"stdout":p.stdout,"stderr":p.stderr,"ms":ms(t)}
 except subprocess.TimeoutExpired as e:
  d={"command":["kiri"]+args,"timeout":True,"ms":ms(t)}
 R[label]=d
 print(label,json.dumps(d),flush=True)
 return d

try:
 assert os.geteuid()==0
 if processes(): raise RuntimeError("Existing Kiri processes")
 start()
 run("echo",["run","--rm","alpine:latest","echo","ok"])
 R["host_network"]= [lifecycle(["true"],"host") for _ in range(11)]
 R["bridge_repeat"]=[lifecycle(["true"],"bridge") for _ in range(11)]
 print("host",stats([x["total_ms"] for x in R["host_network"][1:]]),flush=True)
 print("bridge repeat",stats([x["total_ms"] for x in R["bridge_repeat"][1:]]),flush=True)

 run("network_details",["run","--rm","alpine:latest","sh","-c","cat /etc/resolv.conf; ip addr; ip route; wget -q -T 3 -O /dev/null http://1.1.1.1; echo direct_ip_exit=$?"])
 run("host_dns",["run","--rm","--network","host","alpine:latest","nslookup","example.com"])
 run("custom_dns",["run","--rm","--dns","1.1.1.1","alpine:latest","nslookup","example.com"])

 bind=RT/"bind";bind.mkdir(exist_ok=True)
 (bind/"response.txt").write_bytes(b"HTTP/1.0 200 OK\r\nContent-Length: 8\r\n\r\nport-ok\n")
 run("port2_start",["run","-d","--name","kiri-bench-port3","-p","127.0.0.1:18781:8080","-v",f"{bind}:/mnt:ro","alpine:latest","sh","-c","while true; do nc -l -p 8080 < /mnt/response.txt > /dev/null; done"])
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 for i in range(20):
  try:
   with opener.open("http://127.0.0.1:18781/",timeout=2) as resp:
    R["port2"]={"ok":True,"body":resp.read().decode()}
    break
  except Exception as e:
   R["port2"]={"ok":False,"error":repr(e)}
   time.sleep(.2)
 print("port2",R["port2"],flush=True)
 run("port2_logs",["logs","kiri-bench-port3"])
 run("port2_remove",["rm","-f","kiri-bench-port3"])

 # Capture a real terminal transcript for the requested console rendering.
 transcript=[]
 def record(display,args,use_root=True):
  p=subprocess.run(args,env=ENV,capture_output=True,text=True,timeout=30,cwd=BASE)
  out=p.stdout+p.stderr
  transcript.append({"command":display,"output":out,"exit_code":p.returncode})
  print("$ "+display+"\n"+out,end="",flush=True)

 record("artifacts/lite/usr/bin/kiri --version",[BIN,"--version"])
 record("sudo ./kiri-cli run --rm alpine:latest echo ok",[BIN,"run","--rm","alpine:latest","echo","ok"])
 record("sudo ./kiri-cli run --rm --network none alpine:latest cat /etc/alpine-release",[BIN,"run","--rm","--network","none","alpine:latest","cat","/etc/alpine-release"])
 record("sudo ./kiri-cli run --rm alpine:latest nslookup example.com",[BIN,"run","--rm","alpine:latest","nslookup","example.com"])
 R["transcript"]=transcript

 print("waiting 68 seconds for idle sleep",flush=True)
 time.sleep(68)
 samples=[]
 for i in range(5):
  m=memory();samples.append(m)
  if i==0:
   with open(BASE/"logs/memory-idle_after_sleep.txt","w") as f:
    for d in m:
     p=d["pid"]
     f.write(f"=== PID {p} {d['exe']} ===\n")
     for name in ["status","smaps_rollup"]:
      f.write(f"--- /proc/{p}/{name} ---\n"+Path(f"/proc/{p}/{name}").read_text()+"\n")
  time.sleep(1)
 R["idle_after_sleep"]=samples
 print("idle_after_sleep",json.dumps(samples),flush=True)
 run("wake_after_sleep",["run","--rm","alpine:latest","echo","ok"])
finally:
 stop()
 R["remaining_processes"]=processes()
 (BASE/"results/diagnostics.json").write_text(json.dumps(R,indent=2)+"\n")
 print("remaining",R["remaining_processes"],flush=True)
