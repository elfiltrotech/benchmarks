from kiri_common import *
try:
 print("daemon ready ms",start(),flush=True)
 print("version",api("GET","/version")[1].decode(),flush=True)
 print("initial memory",memory(),flush=True)
 t=time.perf_counter_ns()
 print("pull",api("POST","/images/create?fromImage=alpine&tag=latest",timeout=120)[1].decode(),flush=True)
 print("pull ms",ms(t),flush=True)
 print("lifecycle",lifecycle(["echo","ok"]),flush=True)
 print("memory",memory(),flush=True)
 print("images",api("GET","/images/json")[1].decode(),flush=True)
finally:
 stop()
 print("remaining",processes(),flush=True)
