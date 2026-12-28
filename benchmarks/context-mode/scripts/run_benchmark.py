#!/usr/bin/env python3
import hashlib, json, os, platform, re, shutil, sqlite3, statistics, subprocess, tempfile, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import tiktoken
from mcp_client import MCP, ROOT, compact, text_content

RES = ROOT / "results"
MCPDIR = RES / "mcp"
ENC = tiktoken.get_encoding("o200k_base")
REPS = 5

SCENARIOS = {
    "generic_error": {"tool": "ctx_search", "args": {"queries": ["error"]}},
    "generic_pair": {"tool": "ctx_search", "args": {"queries": ["error", "FAIL"]}},
    "natural_language": {"tool": "ctx_search", "args": {"queries": ["compiler type error", "failed test assertion"]}},
    "targeted": {"tool": "ctx_search", "args": {"queries": ["TS2322", "FAIL"]}},
    "targeted_assertion": {"tool": "ctx_search", "args": {"queries": ["TS2322", "AssertionError"]}},
    "batch_generic": {"tool": "ctx_batch", "args": {"commands": ["cat build-test.log"], "queries": ["error", "FAIL"]}},
    "execute_generic": {"tool": "ctx_execute", "args": {"language": "shell", "file": "build-test.log", "code": 'cat "$CTX_FILE"', "intent": "find compiler errors and failed tests"}},
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def size(s):
    return {"bytes": len(s.encode("utf-8")), "tokens": len(ENC.encode(s, disallowed_special=()))}

def add(*items):
    return {k: sum(i[k] for i in items) for k in ("bytes", "tokens")}

def reduction(raw, value):
    return {k: round(100 * (1 - value[k] / raw[k]), 4) for k in ("bytes", "tokens")}

def stats(xs):
    return {"n": len(xs), "median": round(statistics.median(xs), 3),
            "min": round(min(xs), 3), "max": round(max(xs), 3),
            "mean": round(statistics.mean(xs), 3), "samples": [round(x, 3) for x in xs]}

def check(rec):
    p = rec["parsed"]
    if "error" in p or p.get("result", {}).get("isError"):
        raise RuntimeError(rec["response"])
    return rec

META = json.loads((ROOT / "data/metadata.json").read_text())

def retrieval(s):
    out = {}
    for key, err in META["errors"].items():
        present = [line in s for line in err["lines"]]
        out[key] = {
            "exact_block": "\n".join(err["lines"]) in s,
            "lines_present": sum(present), "lines_total": len(present),
            "missing_lines": [line for line, ok in zip(err["lines"], present) if not ok],
            "preceding_line": err["preceding_line"] in s,
            "following_line": err["following_line"] in s,
        }
    e1 = META["errors"]["compiler"]["lines"][0]
    e2 = META["errors"]["runtime"]["lines"]
    out["compiler"]["critical_error_present"] = e1 in s
    out["runtime"]["critical_error_present"] = all(e2[i] in s for i in (3, 4, 6))
    out["both_critical_errors"] = out["compiler"]["critical_error_present"] and out["runtime"]["critical_error_present"]
    out["both_exact_blocks"] = out["compiler"]["exact_block"] and out["runtime"]["exact_block"]
    return out

SHUTDOWNS = []

class Session:
    def __init__(self, name, log, traced=False):
        self.name, self.log, self.traced = name, log, traced

    def __enter__(self):
        self.work = Path(tempfile.mkdtemp(prefix="context-mode-bench-"))
        (self.work / "project").mkdir()
        shutil.copyfile(self.log, self.work / "project/build-test.log")
        self.m = MCP(self.work, MCPDIR, self.name, ROOT / "scripts/sql_trace.cjs" if self.traced else None)
        try:
            self.tools = check(self.m.initialize())
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def call(self, label, tool, args):
        return check(self.m.call(label, tool, args))

    def db(self):
        dbs = list((self.work / "home").rglob("context.db"))
        if len(dbs) != 1:
            raise RuntimeError(f"Unexpected databases: {dbs}")
        c = sqlite3.connect(dbs[0].as_uri() + "?mode=ro", uri=True)
        try:
            schema = [{"name": n, "sql": s} for n, s in c.execute(
                "SELECT name, sql FROM sqlite_master WHERE sql LIKE '%USING fts5%' ORDER BY name")]
            sources = [dict(zip(["label", "bytes_total", "chunk_count"], row)) for row in
                       c.execute("SELECT label, bytes_total, chunk_count FROM sources ORDER BY id")]
            counts = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                      for t in ["chunks", "chunks_tri_docsize", "line_units"]}
            return {"fts5_tables": schema, "sources": sources, "counts": counts}
        finally:
            c.close()

    def __exit__(self, *exc):
        if hasattr(self, "m"):
            code = self.m.close()
            try:
                os.killpg(self.m.p.pid, 0)
                alive = True
            except ProcessLookupError:
                alive = False
            SHUTDOWNS.append({"session": self.name, "pid": self.m.p.pid, "exit_code": code,
                              "process_group_alive_immediately_after_close": alive})
        shutil.rmtree(self.work, ignore_errors=True)

def run_session(name, scenario, log, traced=False, warm=0):
    spec = SCENARIOS[scenario]
    with Session(name, log, traced) as s:
        calls = []
        if spec["tool"] == "ctx_search":
            calls.append(s.call("index", "ctx_index", {"path": "build-test.log"}))
        first = s.call("search", spec["tool"], spec["args"])
        calls.append(first)
        db = s.db()
        warm_times, warm_same = [], []
        for i in range(warm):
            r = s.call(f"warm_{i+1}", spec["tool"], spec["args"])
            warm_times.append(r["elapsed_ms"])
            warm_same.append(text_content(r) == text_content(first))
        result = {
            "name": name, "calls": calls, "db": db,
            "tools": s.tools, "initialize": s.m.records["initialize"],
            "startup_ms": s.m.startup_ms, "warm_times": warm_times,
            "warm_same": warm_same,
        }
    return result

def account(run, raw):
    calls = run["calls"]
    tools = run["tools"]["parsed"]["result"]["tools"]
    schema = size(compact(tools))
    responses = add(*(size(text_content(c)) for c in calls))
    search = size(text_content(calls[-1]))
    requests = add(*(size(compact(json.loads(c["request"])["params"])) for c in calls))
    instructions = size(run["initialize"]["parsed"]["result"].get("instructions", ""))
    wire = add(*(add(size(c["request"]), size(c["response"])) for c in calls))
    values = {
        "search_response_only": search,
        "payload": responses,
        "payload_plus_schema": add(responses, schema),
        "payload_schema_requests_instructions": add(responses, schema, requests, instructions),
    }
    return {
        "search_response_only": search,
        "payload": responses,
        "requests": requests,
        "full_jsonrpc_calls": wire,
        "totals": values,
        "reduction_percent": {k: reduction(raw, v) for k, v in values.items()},
        "response_content_types": [[x.get("type") for x in c["parsed"]["result"].get("content", [])] for c in calls],
        "structured_content_present": any("structuredContent" in c["parsed"]["result"] for c in calls),
    }

FTS = re.compile(r"\b(chunks|chunks_tri|line_units|chunks_vocab)\b")

def trace_summary(run):
    path = MCPDIR / f"{run['name']}.sql.jsonl"
    events = [json.loads(l) for l in path.read_text().splitlines()]
    out = {}
    for label, call in zip(["index", "search"], run["calls"]):
        rid = json.loads(call["request"])["id"]
        ev = [e for e in events if e["threadId"] == 0 and e["request"] == rid]
        fts = [e for e in ev if e["kind"] in ("run", "all", "get", "iterate") and FTS.search(e["sql"])]
        inserts = [e for e in fts if re.match(r"\s*INSERT\s+INTO\s+(chunks|chunks_tri|line_units)\b", e["sql"], re.I)]
        allsql = [e for e in ev if e["kind"] != "prepare"]
        out[label] = {
            "mcp_ms": call["elapsed_ms"],
            "fts_statement_count": len(fts),
            "fts_statement_ms": round(sum(e["duration_ms"] for e in fts), 3),
            "fts_insert_count": len(inserts),
            "fts_insert_ms": round(sum(e["duration_ms"] for e in inserts), 3),
            "all_main_thread_sqlite_ms": round(sum(e["duration_ms"] for e in allsql), 3),
            "commit_ms": round(sum(e["duration_ms"] for e in allsql if e["sql"].strip().upper() == "COMMIT"), 3),
        }
        if inserts:
            out[label]["fts_insert_span_ms"] = round(inserts[-1]["end_ms"] - inserts[0]["start_ms"], 3)
    return out

def command_output(cmd):
    try:
        p = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.stdout.strip()
    except FileNotFoundError:
        return "not available"

def main():
    MCPDIR.mkdir(parents=True, exist_ok=True)
    for p in MCPDIR.iterdir():
        if p.is_file():
            p.unlink()
    log = ROOT / "data/build-test.log"
    raw_text = log.read_text(encoding="utf-8")
    assert sha(log.read_bytes()) == META["sha256"]
    raw = size(raw_text)
    raw["lines"] = len(raw_text.splitlines())
    raw["sha256"] = sha(log.read_bytes())

    summary = {
        "started_at": datetime.now(ZoneInfo("America/New_York")).isoformat(),
        "software": {
            "name": "context-mode", "version": json.loads((ROOT / "runtime/node_modules/context-mode/package.json").read_text())["version"],
            "repository": "https://github.com/mksglu/context-mode",
            "tag": "v2.2.25",
            "commit": command_output(["git", "-C", "upstream", "rev-parse", "HEAD"]),
            "license": "Elastic-2.0",
            "npm_tarball_sha256": sha((ROOT / "runtime/context-mode-2.2.25.tgz").read_bytes()),
            "server_sha256": sha((ROOT / "runtime/node_modules/context-mode/server.mjs").read_bytes()),
            "server_command": "node runtime/node_modules/context-mode/cli.mjs server --agent codex",
        },
        "tokenizer": {"library": "tiktoken", "version": tiktoken.__version__, "encoding": "o200k_base"},
        "repetitions": REPS,
        "raw": raw,
        "scenarios": {},
    }

    # Warm up tokenizer cache before timing is irrelevant; tokenization occurs outside timed intervals.
    all_runs = {}
    for scenario, spec in SCENARIOS.items():
        runs = []
        reps = REPS
        for i in range(reps):
            runs.append(run_session(f"{scenario}-{i+1}", scenario, log,
                                    warm=5 if i == 0 and spec["tool"] == "ctx_search" else 0))
        all_runs[scenario] = runs
        first = runs[0]
        acc = account(first, raw)
        texts = [text_content(r["calls"][-1]) for r in runs]
        entry = {
            "tool": spec["tool"], "arguments": spec["args"],
            **acc,
            "retrieval": retrieval(texts[0]),
            "all_repetitions_same_response": len(set(texts)) == 1,
            "repetition_retrieval": [
                {"both_critical_errors": retrieval(t)["both_critical_errors"],
                 "both_exact_blocks": retrieval(t)["both_exact_blocks"]} for t in texts],
            "first_search_or_combined_call_ms": stats([r["calls"][-1]["elapsed_ms"] for r in runs]),
            "database": first["db"],
            "primary_capture": f"results/mcp/{first['name']}.wire.jsonl",
        }
        if spec["tool"] == "ctx_search":
            entry["index_ms"] = stats([r["calls"][0]["elapsed_ms"] for r in runs])
            entry["warm_search_ms"] = stats(first["warm_times"])
            entry["warm_responses_same_as_first"] = first["warm_same"]
        summary["scenarios"][scenario] = entry
        (RES / f"{scenario}.txt").write_text(texts[0], encoding="utf-8")
        print(scenario, acc["payload"], acc["reduction_percent"]["payload_plus_schema"],
              "both=", entry["retrieval"]["both_critical_errors"], flush=True)

    primary = all_runs["targeted"][0]
    tools = primary["tools"]["parsed"]["result"]["tools"]
    save(RES / "tools-list.json", primary["tools"]["parsed"])
    summary["overhead"] = {
        "tool_count": len(tools),
        "tools_array_compact": size(compact(tools)),
        "tools_list_full_jsonrpc": size(primary["tools"]["response"]),
        "index_and_search_tools_only": size(compact([t for t in tools if t["name"] in ("ctx_index", "ctx_search")])),
        "initialize_instructions": size(primary["initialize"]["parsed"]["result"].get("instructions", "")),
        "per_tool": {t["name"]: size(compact(t)) for t in tools},
        "all_sessions_same_tools": all(r["tools"]["parsed"]["result"]["tools"] == tools
                                       for runs in all_runs.values() for r in runs),
    }
    index_runs = [r for name, runs in all_runs.items() if SCENARIOS[name]["tool"] == "ctx_search" for r in runs]
    summary["timing"] = {
        "index_all_fresh_sessions_ms": stats([r["calls"][0]["elapsed_ms"] for r in index_runs]),
        "server_start_and_initialize_ms": stats([r["startup_ms"] for r in index_runs]),
    }

    traced = [run_session(f"traced-{i+1}", "targeted", log, traced=True) for i in range(REPS)]
    traces = [trace_summary(r) for r in traced]
    summary["sqlite_instrumented"] = {
        "note": "Separate instrumented runs. Sum of synchronous FTS-related SQLite statement execution times in the main server thread; excludes preparation, chunking, commits and worker-thread journal writes.",
        "runs": traces,
    }
    for label in ("index", "search"):
        summary["sqlite_instrumented"][label] = {
            k: stats([t[label][k] for t in traces])
            for k in traces[0][label] if isinstance(traces[0][label][k], (int, float))
        }

    # Pagination of a generic query: follow the server's own next-offset instructions.
    pages = []
    with Session("pagination", log) as s:
        idx = s.call("index", "ctx_index", {"path": "build-test.log"})
        args = {"queries": ["error"]}
        combined = ""
        for i in range(30):
            r = s.call(f"page_{i+1}", "ctx_search", args)
            t = text_content(r)
            combined += ("\n" if combined else "") + t
            pages.append({"page": i+1, "arguments": args, "elapsed_ms": r["elapsed_ms"],
                          **size(t), "compiler_found": retrieval(combined)["compiler"]["critical_error_present"],
                          "runtime_found": retrieval(combined)["runtime"]["critical_error_present"]})
            if pages[-1]["compiler_found"] and pages[-1]["runtime_found"]:
                break
            match = re.search(r"More: ctx_search\(\{queries:(\[.*?\]), scope:\"(\w+)\", offset:(\d+)\}\)", t)
            if not match:
                break
            args = {"queries": json.loads(match.group(1)), "scope": match.group(2), "offset": int(match.group(3))}
    page_total = add(size(text_content(idx)), *[{k: p[k] for k in ("bytes", "tokens")} for p in pages])
    summary["pagination"] = {
        "query": "error", "max_pages": 30, "pages": pages,
        "payload": page_total, "reduction_percent": reduction(raw, page_total),
        "with_schema": add(page_total, summary["overhead"]["tools_array_compact"]),
        "with_schema_reduction_percent": reduction(raw, add(page_total, summary["overhead"]["tools_array_compact"])),
        "retrieval": retrieval(combined),
    }

    # Sensitivity control: remove only benign occurrences of error-related words from noise.
    lines = raw_text.splitlines(keepends=True)
    protected = set()
    for e in META["errors"].values():
        protected.update(range(e["start_line"], e["end_line"] + 1))
    changed = 0
    for i, line in enumerate(lines):
        if i + 1 in protected:
            continue
        new = line.replace("error-handler.ts", "request-handler.ts").replace("0 errors", "0 issues").replace("expected error response", "expected rejection response").replace("assertions passed", "checks passed")
        if new != line:
            changed += 1
            lines[i] = new
    control = ROOT / "data/control-without-benign-error-words.log"
    control.write_text("".join(lines), encoding="utf-8")
    summary["control"] = {
        "description": "Same log and planted errors, but benign noise no longer mentions error-related words.",
        "changed_lines": changed, "sha256": sha(control.read_bytes()), **size(control.read_text()),
        "scenarios": {},
    }
    for scenario in ("generic_error", "generic_pair", "natural_language", "targeted"):
        r = run_session(f"control-{scenario}", scenario, control)
        t = text_content(r["calls"][-1])
        (RES / f"control-{scenario}.txt").write_text(t, encoding="utf-8")
        summary["control"]["scenarios"][scenario] = {
            "payload": account(r, size(control.read_text()))["payload"],
            "reduction_percent": account(r, size(control.read_text()))["reduction_percent"],
            "retrieval": retrieval(t),
        }

    # Simple terminal baseline over the same log.
    baselines = {}
    for name, cmd in {
        "rg_targeted": ["rg", "-n", "-C", "2", "-e", "TS[0-9]+:", "-e", "^FAIL:", "-e", "^AssertionError:"],
        "rg_generic": ["rg", "-n", "-C", "2", "-e", "error", "-e", "FAIL"],
        "rg_diagnostic": ["rg", "-n", "-A", "6", "-e", "error TS[0-9]+", "-e", "^FAIL:"],
    }.items():
        times = []
        for _ in range(REPS):
            t0 = time.perf_counter()
            p = subprocess.run(cmd + ["data/build-test.log"], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            times.append((time.perf_counter() - t0) * 1000)
        t = p.stdout.decode()
        (RES / f"{name}.txt").write_text(t, encoding="utf-8")
        baselines[name] = {"command": cmd + ["data/build-test.log"], "exit_code": p.returncode,
                           **size(t), "reduction_percent": reduction(raw, size(t)),
                           "elapsed_ms": stats(times),
                           "retrieval": retrieval(re.sub(r"(?m)^\d+[:-]", "", t))}
    summary["baselines"] = baselines

    # A small input illustrates fixed overhead; use the two original error blocks only.
    small_text = "\n".join(META["errors"]["compiler"]["lines"] + META["errors"]["runtime"]["lines"]) + "\n"
    small_path = ROOT / "data/small-errors.log"
    small_path.write_text(small_text, encoding="utf-8")
    small = run_session("small-log", "targeted", small_path)
    small_size = size(small_text)
    summary["small_log"] = {"lines": len(small_text.splitlines()), "sha256": sha(small_path.read_bytes()),
                            "raw": small_size, **account(small, small_size),
                            "retrieval": retrieval(text_content(small["calls"][-1]))}

    # Allow terminated child processes to be reaped before checking leftovers.
    time.sleep(0.3)
    leftovers = []
    for item in SHUTDOWNS:
        try:
            os.killpg(item["pid"], 0)
            leftovers.append(item["pid"])
        except ProcessLookupError:
            pass
    summary["shutdown"] = {"sessions": len(SHUTDOWNS),
                           "exit_codes": sorted(set(x["exit_code"] for x in SHUTDOWNS)),
                           "remaining_process_groups": leftovers, "details": SHUTDOWNS}
    summary["finished_at"] = datetime.now(ZoneInfo("America/New_York")).isoformat()
    summary["definitions"] = {
        "bytes": "UTF-8 bytes.",
        "tokens": "tiktoken o200k_base; each component encoded separately, then counts summed.",
        "payload": "Decoded text returned by ctx_index plus decoded text returned by the first ctx_search. For batch/execute, the single returned text.",
        "schema": "Compact JSON serialization of the complete result.tools array from MCP tools/list, counted once.",
        "full": "Payload + all tool schemas + each tool call's compact params (name and arguments) + server instructions from initialize.",
        "reduction": "100 * (1 - measured / raw). Negative values mean an increase.",
        "timing": "Client-side monotonic wall clock from sending MCP request to receiving its response. Each repetition starts a fresh server and empty database. OS page cache is not cleared.",
    }
    save(RES / "summary.json", summary)

    env = [
        f"Date: {summary['finished_at']}",
        f"Platform: {platform.platform()}",
        f"Kernel: {platform.release()}",
        f"Architecture: {platform.machine()}",
        f"CPU: " + next((l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')), platform.processor()),
        f"Logical CPUs: {os.cpu_count()}",
        f"Memory: " + next((l.split(':',1)[1].strip() for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemTotal')), ''),
        f"Load average: {os.getloadavg()}",
        f"Node: {command_output(['node','--version'])}",
        f"npm: {command_output(['npm','--version'])}",
        f"Bun (not used): {command_output(['bun','--version'])}",
        f"Python: {platform.python_version()}",
        f"tiktoken: {tiktoken.__version__} (o200k_base)",
        f"Node SQLite: {command_output(['node','-e','const {DatabaseSync}=require("node:sqlite"); console.log(new DatabaseSync(":memory:").prepare("select sqlite_version() as v").get().v)'])}",
        f"TypeScript fixture compiler: {command_output(['node','runtime/node_modules/typescript/bin/tsc','--version'])}",
        f"ripgrep: {command_output(['rg','--version']).splitlines()[0]}",
        f"Chrome: {command_output(['google-chrome','--version'])}",
        f"context-mode: {summary['software']['version']} ({summary['software']['tag']}, {summary['software']['commit']})",
        "License: Elastic-2.0",
        "Runtime requirement: Node >=24.15.0; MCP over stdio.",
        "Isolation: fresh temporary HOME, CONTEXT_MODE_DATA_DIR and project per session.",
        f"Input SHA-256: {raw['sha256']}",
    ]
    (RES / "environment.txt").write_text("\n".join(env) + "\n", encoding="utf-8")
    print("Saved", RES / "summary.json")

if __name__ == "__main__":
    main()
