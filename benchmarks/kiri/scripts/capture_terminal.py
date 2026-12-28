import subprocess, json, time, os
from pathlib import Path
B=Path(__file__).resolve().parents[1]
items=[]
def run(cmd):
 p=subprocess.run(["bash","-c",cmd],cwd=B,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
 items.append({"command":cmd,"output":p.stdout,"exit_code":p.returncode})
 print("$",cmd)
 print(p.stdout,end="",flush=True)

p=subprocess.Popen(["sudo","-n","python3","-B",str(B/"daemon_session.py")],cwd=B)
try:
 for _ in range(100):
  if os.path.exists("/tmp/kiri-bench/docker.sock"): break
  time.sleep(.1)
 time.sleep(.3)
 run("uname -sm")
 run("artifacts/lite/usr/bin/kiri --version")
 run("artifacts/lite/usr/bin/kiri daemon")
 run("sudo ./kiri-cli run --rm alpine:latest echo ok")
 run("sudo ./kiri-cli run --rm --network none alpine:latest cat /etc/alpine-release")
 run("sudo ./kiri-cli run --rm alpine:latest nslookup example.com")
 run("python3 print_results.py")
finally:
 # Find only the controller launched by this script.
 subprocess.run(["sudo","-n","pkill","-TERM","-f","^python3 -B /workspace/backlog-bench/kiri/daemon_session.py$"])
 p.wait(timeout=20)
 run("pgrep -af '[a]rtifacts/lite/usr/bin/kiri' || echo 'Kiri stopped'")
 (B/"logs/terminal-transcript.json").write_text(json.dumps(items,indent=2,ensure_ascii=False)+"\n")
 (B/"logs/terminal-transcript.txt").write_text("".join("box:/workspace/backlog-bench/kiri$ "+i["command"]+"\n"+i["output"] for i in items))
