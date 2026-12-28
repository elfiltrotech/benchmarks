#!/usr/bin/env python3
"""MCP stdio client recording verbatim JSON-RPC requests and responses."""
import json, os, select, signal, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

class MCP:
    def __init__(self, work, logdir, name, preload=None):
        self.work = Path(work)
        self.project = self.work / "project"
        self.home = self.work / "home"
        self.project.mkdir(parents=True, exist_ok=True)
        self.home.mkdir(parents=True, exist_ok=True)
        self.logdir = Path(logdir)
        self.logdir.mkdir(parents=True, exist_ok=True)
        self.name = name
        self.wire = open(self.logdir / f"{name}.wire.jsonl", "w", encoding="utf-8")
        self.err = open(self.logdir / f"{name}.stderr.log", "wb")
        env = {
            "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "XDG_CACHE_HOME": str(self.home / ".cache"),
            "XDG_DATA_HOME": str(self.home / ".local/share"),
            "TMPDIR": str(self.work / "tmp"),
            "LANG": "C.UTF-8",
            "CONTEXT_MODE_DATA_DIR": str(self.home / ".context-mode"),
            "DO_NOT_TRACK": "1",
        }
        Path(env["TMPDIR"]).mkdir(exist_ok=True)
        if preload:
            env["NODE_OPTIONS"] = f"--require={preload}"
            env["CM_SQL_TRACE"] = str(self.logdir / f"{name}.sql.jsonl")
        self.started = time.perf_counter()
        self.p = subprocess.Popen(
            ["node", str(ROOT / "runtime/node_modules/context-mode/cli.mjs"), "server", "--agent", "codex"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
            env=env, cwd=self.project, bufsize=0, start_new_session=True)
        self.buf = b""
        self.seq = 0
        self.records = {}
        self.current = None

    def record(self, direction, label, raw):
        self.wire.write(compact({"direction": direction, "label": label, "raw": raw.decode("utf-8")}) + "\n")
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
            if parsed.get("id") == self.seq and ("result" in parsed or "error" in parsed):
                break
            if "method" in parsed and "id" in parsed:
                # Reply to server requests such as roots/list.
                result = {"roots": [{"uri": self.project.as_uri(), "name": "project"}]} if parsed["method"] == "roots/list" else {}
                self.send(label, {"jsonrpc": "2.0", "id": parsed["id"], "result": result})
        elapsed = (time.perf_counter() - t) * 1000
        rec = {"request": req.decode(), "response": resp.decode(), "parsed": parsed,
               "elapsed_ms": round(elapsed, 3)}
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
        self.startup_ms = (time.perf_counter() - self.started) * 1000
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
                os.killpg(self.p.pid, signal.SIGTERM)
                try:
                    self.p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(self.p.pid, signal.SIGKILL)
                    self.p.wait()
            try:
                os.killpg(self.p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        finally:
            self.wire.close()
            self.err.close()
        return self.p.returncode

def text_content(rec):
    result = rec["parsed"].get("result", {})
    return "\n".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
