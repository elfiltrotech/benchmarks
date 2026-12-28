from kiri_common import *
import kiri_common
def finish(*args): raise SystemExit(0)
signal.signal(signal.SIGTERM,finish)
try:
 if processes(): raise RuntimeError("Existing Kiri processes")
 start()
 while True: time.sleep(1)
finally:
 stop()
