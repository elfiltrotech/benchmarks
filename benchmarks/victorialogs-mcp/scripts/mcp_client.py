#!/usr/bin/env python3
"""Minimal MCP stdio client that records every JSON-RPC message verbatim."""
import json, os, select, subprocess, time
from pathlib import Path

def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

class MCP:
    def __init__(self, binary, env, logdir, name):
        self.logdir = Path(logdir)
        self.logdir.mkdir(parents=True, exist_ok=True)
        self.name = name
        self.wire = open(self.logdir / f"{name}.wire.jsonl", "w", encoding="utf-8")
        self.err = open(self.logdir / f"{name}.stderr.log", "wb")
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith(("MCP_", "VL_", "VM_", "VMC_"))}
        clean.update(env)
        self.p = subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=self.err, env=clean, bufsize=0)
        self.buf = b""
        self.seq = 0
        self.records = {}

    def record(self, direction, label, raw):
        self.wire.write(compact({
            "direction": direction, "label": label,
            "raw": raw.decode("utf-8"),
        }) + "\n")
        self.wire.flush()

    def send(self, label, obj):
        raw = (compact(obj) + "\n").encode()
        self.record("client->server", label, raw)
        self.p.stdin.write(raw)
        self.p.stdin.flush()
        return raw

    def readline(self, timeout=60):
        deadline = time.time() + timeout
        while b"\n" not in self.buf:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError(f"MCP timeout: {self.name}")
            ready, _, _ = select.select([self.p.stdout], [], [], remaining)
            if not ready:
                raise TimeoutError(f"MCP timeout: {self.name}")
            chunk = os.read(self.p.stdout.fileno(), 1024 * 1024)
            if not chunk:
                raise RuntimeError(f"MCP server exited: {self.name}, code={self.p.poll()}")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        return line + b"\n"

    def request(self, label, method, params=None):
        self.seq += 1
        obj = {"jsonrpc": "2.0", "id": self.seq, "method": method}
        if params is not None:
            obj["params"] = params
        t = time.perf_counter()
        req = self.send(label, obj)
        while True:
            resp = self.readline()
            self.record("server->client", label, resp)
            parsed = json.loads(resp)
            if parsed.get("id") == self.seq:
                break
        rec = {"request": req.decode(), "response": resp.decode(),
               "parsed": parsed, "elapsed_ms": round((time.perf_counter() - t) * 1000, 2)}
        self.records[label] = rec
        return rec

    def initialize(self):
        rec = self.request("initialize", "initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "filtro-digital-bench", "version": "1.0"},
        })
        if "error" in rec["parsed"]:
            raise RuntimeError(rec["parsed"])
        self.send("initialized", {"jsonrpc": "2.0", "method": "notifications/initialized"})
        tools = self.request("tools_list", "tools/list", {})
        if tools["parsed"].get("result", {}).get("nextCursor"):
            raise RuntimeError("Paginated tools/list requires additional handling")
        return tools

    def call(self, label, tool, args):
        return self.request(label, "tools/call", {"name": tool, "arguments": args})

    def close(self):
        try:
            if self.p.stdin and not self.p.stdin.closed:
                self.p.stdin.close()
            try:
                self.p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.p.terminate()
                try:
                    self.p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.p.kill()
                    self.p.wait()
        finally:
            self.wire.close()
            self.err.close()

def text_content(rec):
    result = rec["parsed"].get("result", {})
    return "\n".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
