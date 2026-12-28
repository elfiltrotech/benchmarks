#!/usr/bin/env python3
import json, subprocess, time, statistics, os, select
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class MCP:
    def __init__(self):
        self.p = subprocess.Popen([str(ROOT/"binaries/sculta-mcp"), "--root", str(ROOT)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, cwd=ROOT, bufsize=1)
        self.i = 0
        self.log = []
    def send(self, obj):
        self.p.stdin.write(json.dumps(obj) + "\n")
        self.p.stdin.flush()
    def call(self, method, params=None):
        self.i += 1
        req = {"jsonrpc":"2.0","id":self.i,"method":method}
        if params is not None: req["params"] = params
        self.send(req)
        while True:
            ready, _, _ = select.select([self.p.stdout], [], [], 20)
            if not ready: raise TimeoutError(method)
            line = self.p.stdout.readline()
            if not line: raise RuntimeError(self.p.stderr.read())
            obj = json.loads(line)
            if obj.get("id") == self.i:
                self.log.append({"request":req,"response":obj})
                return obj
    def close(self):
        self.p.stdin.close()
        try: self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.p.kill(); self.p.wait()

def start():
    m = MCP()
    init = m.call("initialize", {"protocolVersion":"2024-11-05","capabilities":{},
                                "clientInfo":{"name":"filtro-digital-bench","version":"1.0"}})
    m.send({"jsonrpc":"2.0","method":"notifications/initialized"})
    return m, init

if __name__ == "__main__":
    m, init = start()
    tools = m.call("tools/list", {})
    (ROOT/"results/mcp-tools.json").write_text(json.dumps({"initialize":init,"tools":tools}, indent=2, ensure_ascii=False))
    print(json.dumps(tools, indent=2, ensure_ascii=False))
    m.close()
