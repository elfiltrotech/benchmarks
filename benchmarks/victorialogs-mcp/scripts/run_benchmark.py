#!/usr/bin/env python3
"""Reproducible VictoriaLogs / MCP / Agent Skills context-size benchmark."""
import hashlib, importlib.metadata, json, os, platform, shutil, signal, socket
import subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path
import tiktoken

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_data import generate, ROOT
from mcp_client import MCP, compact, text_content

RES = ROOT / "results"
CAP = RES / "captures"
BASELINES = RES / "baselines"
FULL = {"start": "2026-12-28T14:00:00Z", "end": "2026-12-28T15:00:00Z"}
WIN = {"start": "2026-12-28T14:30:00Z", "end": "2026-12-28T14:40:00Z"}
BEFORE = {"start": "2026-12-28T14:20:00Z", "end": "2026-12-28T14:30:00Z"}

ENCODERS = {n: tiktoken.get_encoding(n) for n in ("o200k_base", "cl100k_base")}
CACHE = {}

def measure(s):
    if s not in CACHE:
        CACHE[s] = {
            "bytes": len(s.encode("utf-8")),
            "chars": len(s),
            "lines": len(s.splitlines()),
            **{n: len(e.encode(s, disallowed_special=())) for n, e in ENCODERS.items()},
        }
    return dict(CACHE[s])

def add(*items):
    return {k: sum(i[k] for i in items) for k in ("bytes", "chars", "lines", "o200k_base", "cl100k_base")}

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def save(path, s):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(s, encoding="utf-8")
    return s

def jsonlines(s):
    return [json.loads(l) for l in s.splitlines() if l.strip()]

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def stop(p):
    if p is None:
        return None
    if p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
    return p.returncode

def pct(base, value):
    return round(100 * (1 - value / base), 3)

def frontmatter(s):
    if s.startswith("---\n"):
        end = s.find("\n---", 4)
        if end != -1:
            return s[:end + 4] + "\n"
    return ""

def git(repo):
    return subprocess.check_output(["git", "-C", str(ROOT / "repos" / repo), "rev-parse", "HEAD"], text=True).strip()

def main():
    for d in (RES, CAP, BASELINES):
        d.mkdir(parents=True, exist_ok=True)
    rows = generate()
    data_path = ROOT / "data" / "logs.jsonl"
    raw_lines = data_path.read_text(encoding="utf-8").splitlines(keepends=True)
    tmp = Path(tempfile.mkdtemp(prefix="victoriametrics-bench-", dir="/tmp"))
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    vl = None
    clients = []
    vlog = open(CAP / "victorialogs.stderr.log", "wb")

    def http(path, data=None, timeout=60):
        if isinstance(data, dict):
            data = urllib.parse.urlencode(data).encode()
        req = urllib.request.Request(base + path, data=data)
        try:
            with OPENER.open(req, timeout=timeout) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{path}: HTTP {e.code}: {e.read().decode()}") from e

    def start_mcp(name, binary, env):
        m = MCP(ROOT / "bin" / binary, env, CAP, name)
        clients.append(m)
        m.initialize()
        return m

    summary = {}
    try:
        cmd = [str(ROOT / "bin" / "victoria-logs-prod"), f"-httpListenAddr=127.0.0.1:{port}",
               f"-storageDataPath={tmp / 'storage'}", "-retentionPeriod=100y",
               "-memory.allowedBytes=512MB"]
        vl = subprocess.Popen(cmd, stdout=vlog, stderr=vlog)
        for _ in range(150):
            if vl.poll() is not None:
                raise RuntimeError("VictoriaLogs exited during startup")
            try:
                http("/health", timeout=1)
                break
            except Exception:
                time.sleep(.1)
        else:
            raise RuntimeError("VictoriaLogs did not become healthy")

        t0 = time.perf_counter()
        for i in range(0, len(raw_lines), 5000):
            http("/insert/jsonline?_stream_fields=namespace,service&_time_field=timestamp&_msg_field=message",
                 "".join(raw_lines[i:i+5000]).encode())
        http("/internal/force_flush", b"")
        ingested = None
        for _ in range(100):
            out = http("/select/logsql/query", {"query": "* | stats by (service, level) count() as total", **FULL})
            counts = jsonlines(out)
            ingested = sum(int(c["total"]) for c in counts)
            if ingested == len(rows):
                break
            time.sleep(.2)
        expected = Counter((r["service"], r["level"]) for r in rows)
        actual = Counter({(c["service"], c["level"]): int(c["total"]) for c in counts})
        assert actual == expected, (actual, expected)
        ingest_seconds = round(time.perf_counter() - t0, 3)
        print(f"Ingested and verified {ingested} logs", flush=True)

        mcp = start_mcp("victorialogs", "mcp-victorialogs",
                        {"VL_INSTANCE_ENTRYPOINT": base, "MCP_SERVER_MODE": "stdio"})
        calls = {}
        http_equiv = {}

        def call(label, tool, args, direct=True):
            rec = mcp.call(label, tool, args)
            parsed = rec["parsed"]
            if "error" in parsed or parsed.get("result", {}).get("isError"):
                raise RuntimeError(f"{label}: {rec['response']}")
            content = text_content(rec)
            calls[label] = {
                "tool": tool, "arguments": args,
                "request": measure(rec["request"]),
                "response": measure(rec["response"]),
                "content": measure(content),
                "model_tool_call": measure(compact({"name": tool, "arguments": args})),
                "elapsed_ms": rec["elapsed_ms"],
            }
            save(CAP / "content" / f"{label}.txt", content)
            if direct and tool in ("query", "hits", "stats_query", "stats_query_range",
                                   "stream_field_names", "stream_field_values", "field_names", "facets"):
                direct_args = dict(args)
                if tool == "query" and "limit" not in direct_args:
                    direct_args["limit"] = 1000  # Match the MCP tool's default limit.
                direct_out = http("/select/logsql/" + tool, direct_args)
                save(CAP / "direct_http" / f"{label}.txt", direct_out)
                http_equiv[label] = {**measure(direct_out), "identical_to_mcp_content": direct_out == content}
            return content

        # Discovery, following the official investigation and VictoriaLogs query skills.
        call("discover_stream_fields", "stream_field_names", {"query": "*", **WIN})
        call("discover_namespaces", "stream_field_values", {"query": "*", "field": "namespace", **WIN})
        call("discover_fields", "field_names", {"query": '{namespace="shop"}', **WIN})
        call("discover_facets", "facets", {"query": '{namespace="shop"}', **WIN})

        call("error_timeline", "hits", {"query": '{namespace="shop"} level:error', **FULL, "step": "5m"})
        agg = '{namespace="shop"} | stats by (service, level) count() as total | sort by (service, level)'
        service_counts = jsonlines(call("service_level_counts", "query", {"query": agg, **WIN}))
        call("service_level_stats_query", "stats_query", {
            "query": '_time:[2026-12-28T14:30:00Z, 2026-12-28T14:40:00Z) {namespace="shop"} | stats by (service, level) count() as total',
            "time": WIN["end"]})
        call("before_error_counts", "query", {
            "query": '{namespace="shop"} level:error | stats by (service) count() as errors | sort by (service)',
            **BEFORE})
        top = jsonlines(call("top_errors", "query", {
            "query": '{namespace="shop"} level:error | collapse_nums at _msg | stats by (service, _msg) count() as total | sort by (total desc, service) | limit 10',
            **WIN}))
        call("slow_db", "query", {
            "query": '{namespace="shop",service="payments"} db:postgres-payments | stats by (service, version, pool_max) count() as queries, avg(duration_ms) as avg_ms, max(duration_ms) as max_ms | sort by (version)',
            **FULL})
        call("deployments", "query", {
            "query": '{namespace="shop"} event:deployment | sort by (_time) | fields _time, service, _msg',
            **FULL, "limit": 10})
        sample = jsonlines(call("first_payment_error", "query", {
            "query": '{namespace="shop",service="payments"} level:error | sort by (_time) | limit 1 | fields _time, service, version, _msg, trace_id',
            **WIN, "limit": 1}))
        trace_id = sample[0]["trace_id"]
        trace = jsonlines(call("trace", "query", {
            "query": f'{{namespace="shop"}} trace_id:"{trace_id}" | sort by (_time) | fields _time, service, level, _msg',
            "start": WIN["start"], "end": "2026-12-28T14:31:00Z", "limit": 20}))

        # Unguided MCP usage: default limit is 1000; also capture a 100-line sample.
        default_raw = call("mcp_default_raw_query", "query", {"query": "*", **WIN})
        call("mcp_100_raw_query", "query", {"query": "*", **WIN, "limit": 100})

        window = [l for l in raw_lines if WIN["start"][:19] <= json.loads(l)["timestamp"][:19] < WIN["end"][:19]]
        window_text = save(BASELINES / "incident_window.jsonl", "".join(window))
        window_rows = [json.loads(l) for l in window]
        assert sum(int(c["total"]) for c in service_counts) == len(window)
        assert Counter((r["service"], r["level"]) for r in window_rows) == Counter(
            {(c["service"], c["level"]): int(c["total"]) for c in service_counts})
        assert sum(int(c["total"]) for c in top) == sum(r["level"] == "error" for r in window_rows)

        def cli(label, command):
            p = subprocess.run(["bash", "-o", "pipefail", "-c", command], cwd=ROOT,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if p.returncode:
                raise RuntimeError(f"{label}: {p.stderr.decode()}")
            out = p.stdout.decode("utf-8")
            save(BASELINES / f"{label}.txt", out)
            return {"command": command, "command_size": measure(command), "output": measure(out)}, out

        baselines = {
            "full_dataset": {"output": measure("".join(raw_lines)), "description": "All generated JSONL logs"},
            "incident_window": {"output": measure(window_text), "description": "All original JSONL logs in the 10-minute incident window"},
        }
        g, grep_out = cli("grep_errors", """grep '"level":"error"' results/baselines/incident_window.jsonl""")
        baselines["grep_errors"] = g
        g, _ = cli("grep_errors_first_100", """grep -m 100 '"level":"error"' results/baselines/incident_window.jsonl""")
        baselines["grep_errors_first_100"] = g
        g, trace_out = cli("grep_trace", f"""grep '{trace_id}' results/baselines/incident_window.jsonl""")
        baselines["grep_trace"] = g

        # A fair, stronger baseline: local CLI aggregation without MCP or VictoriaLogs.
        cli_commands = {
            "cli_service_level": """jq -r '[.service,.level] | @tsv' results/baselines/incident_window.jsonl | sort | uniq -c""",
            "cli_top_errors": r"""jq -r 'select(.level=="error") | [.service,(.message | gsub("[0-9]+";"<N>"))] | @tsv' results/baselines/incident_window.jsonl | sort | uniq -c | sort -rn | head -n 10""",
            "cli_deployments": """grep '"event":"deployment"' data/logs.jsonl | jq -c '{timestamp,service,message}'""",
        }
        for label, command in cli_commands.items():
            baselines[label], _ = cli(label, command)

        # Direct curl to VictoriaLogs: same aggregation, no MCP.
        curl_cmd = (
            "curl -sS --noproxy '*' " + base + "/select/logsql/query"
            + " --data-urlencode 'query=" + agg + "'"
            + " --data-urlencode 'start=" + WIN["start"] + "'"
            + " --data-urlencode 'end=" + WIN["end"] + "'"
        )
        baselines["curl_service_level"], _ = cli("curl_service_level", curl_cmd)

        # Tool and skill overhead.
        def overhead(m):
            rec = m.records["tools_list"]
            tools = rec["parsed"]["result"]["tools"]
            model_tools = [{"name": t["name"], "description": t.get("description", ""),
                            "inputSchema": t["inputSchema"]} for t in tools]
            init = m.records["initialize"]
            instructions = init["parsed"]["result"].get("instructions", "")
            return {
                "tool_count": len(tools),
                "tool_names": [t["name"] for t in tools],
                "tools_list_response": measure(rec["response"]),
                "tools_list_request": measure(rec["request"]),
                "model_tool_definitions": measure(compact(model_tools)),
                "initialize_response": measure(init["response"]),
                "initialize_instructions": measure(instructions),
                "per_tool": {t["name"]: measure(compact(t)) for t in tools},
            }

        tools = {"mcp-victorialogs": overhead(mcp)}
        all_tools = tools["mcp-victorialogs"]["tool_names"]
        keep = {"query", "hits", "stream_field_names", "stream_field_values", "field_names"}
        disabled = [t for t in all_tools if t not in keep]
        reduced = start_mcp("victorialogs-reduced", "mcp-victorialogs", {
            "VL_INSTANCE_ENTRYPOINT": base, "MCP_SERVER_MODE": "stdio",
            "MCP_DISABLED_TOOLS": ",".join(disabled)})
        tools["mcp-victorialogs-reduced"] = overhead(reduced)
        vm = start_mcp("victoriametrics", "mcp-victoriametrics", {
            "VM_INSTANCE_ENTRYPOINT": base, "VM_INSTANCE_TYPE": "single", "MCP_SERVER_MODE": "stdio"})
        tools["mcp-victoriametrics"] = overhead(vm)

        skills = {}
        skill_root = ROOT / "repos" / "skills"
        for p in sorted((skill_root / "plugins").rglob("*.md")):
            rel = str(p.relative_to(skill_root))
            s = p.read_text(encoding="utf-8")
            skills[rel] = {"full": measure(s), "frontmatter": measure(frontmatter(s)), "sha256": sha(p)}
        all_frontmatter = "".join(frontmatter(p.read_text(encoding="utf-8"))
                                  for p in sorted((skill_root / "plugins").rglob("SKILL.md")))

        qskill = "plugins/query/skills/victorialogs-query/SKILL.md"
        iskill = "plugins/diagnostics/skills/investigating-with-observability/SKILL.md"
        lskill = "plugins/diagnostics/skills/investigating-with-observability/agents/logs-discovery.md"
        refskill = "plugins/query/skills/victorialogs-query/references/api-reference.md"

        core = ["error_timeline", "service_level_counts", "top_errors", "slow_db",
                "deployments", "first_payment_error", "trace"]
        discovery = ["discover_stream_fields", "discover_namespaces", "discover_fields", "before_error_counts"]
        workflow = discovery + core
        extended = workflow + ["discover_facets"]

        def scenario(labels, skill_files, tool_key="mcp-victorialogs"):
            t = tools[tool_key]
            content = add(*(calls[l]["content"] for l in labels))
            model_calls = add(*(calls[l]["model_tool_call"] for l in labels))
            wire = add(*(add(calls[l]["request"], calls[l]["response"]) for l in labels))
            sk = add(*(skills[s]["full"] for s in skill_files))
            # Primary estimate: definitions exposed to a model, decoded tool content,
            # model-generated tool calls, server instructions, and loaded skill files.
            context = add(t["model_tool_definitions"], t["initialize_instructions"], sk, content, model_calls)
            wire_total = add(t["tools_list_request"], t["tools_list_response"], t["initialize_response"], sk, wire)
            return {
                "calls": labels, "skills": skill_files, "tool_set": tool_key,
                "response_content": content, "model_tool_calls": model_calls,
                "jsonrpc_calls": wire, "skills_size": sk,
                "tool_definitions": t["model_tool_definitions"],
                "server_instructions": t["initialize_instructions"],
                "context_total": context, "jsonrpc_total": wire_total,
            }

        scenarios = {
            "mcp_targeted_no_skill": scenario(workflow, []),
            "mcp_targeted_query_skill": scenario(workflow, [qskill]),
            "mcp_targeted_two_skills": scenario(extended, [qskill, iskill, lskill]),
            "mcp_targeted_all_relevant_references": scenario(extended, [qskill, iskill, lskill, refskill]),
            "mcp_reduced_query_skill": scenario(workflow, [qskill], "mcp-victorialogs-reduced"),
            "mcp_small_trace_no_skill": scenario(["trace"], []),
            "mcp_small_trace_query_skill": scenario(["trace"], [qskill]),
            "mcp_default_raw_no_skill": scenario(["mcp_default_raw_query"], []),
        }
        for s in scenarios.values():
            s["reduction_percent"] = {
                b: {enc: pct(baselines[b]["output"][enc], s["context_total"][enc])
                    for enc in ENCODERS}
                for b in ("full_dataset", "incident_window", "grep_errors", "grep_trace")
            }

        direct_content = add(*( {k: http_equiv[l][k] for k in ("bytes","chars","lines","o200k_base","cl100k_base")} for l in workflow))
        cli_labels = list(cli_commands)
        cli_total = add(*(add(baselines[l]["output"], baselines[l]["command_size"]) for l in cli_labels))

        binaries = {}
        for name, archive, version in [
            ("victoria-logs-prod", "victoria-logs-linux-amd64-v1.57.0.tar.gz", "v1.57.0"),
            ("mcp-victorialogs", "mcp-victorialogs_Linux_x86_64.tar.gz", "v1.12.0"),
            ("mcp-victoriametrics", "mcp-victoriametrics_Linux_x86_64.tar.gz", "v1.23.0"),
        ]:
            binaries[name] = {
                "version": version,
                "binary_bytes": (ROOT / "bin" / name).stat().st_size,
                "archive_bytes": (ROOT / "bin" / archive).stat().st_size,
                "sha256": sha(ROOT / "bin" / name),
                "archive_sha256": sha(ROOT / "bin" / archive),
            }

        summary = {
            "methodology": {
                "primary_tokenizer": "o200k_base",
                "secondary_tokenizer": "cl100k_base",
                "counting": "Exact tokenization of each captured payload; totals sum individual payloads, including trailing newlines.",
                "context_total": "Model tool definitions (name, description, inputSchema) + MCP initialization instructions + full loaded skill files + decoded tool response content + model tool-call name/arguments.",
                "jsonrpc_total": "Full captured JSON-RPC tools/list request and response + initialize response + all query requests and responses + full skill files.",
                "llm_evaluation": "No LLM was run. Queries were scripted by following official skill guidance. Token counts are context-size measurements, not billed usage or a measurement of answer quality.",
            },
            "versions": {
                "binaries": binaries,
                "git_commits": {r: git(r) for r in ("mcp-victorialogs", "mcp-victoriametrics", "skills")},
                "python": platform.python_version(),
                "tiktoken": importlib.metadata.version("tiktoken"),
            },
            "dataset": {
                "seed": 20261228, "lines": len(rows), "sha256": sha(data_path),
                "time_range_utc": FULL, "incident_window_utc": WIN,
                "services": sorted(set(r["service"] for r in rows)),
                "levels": dict(Counter(r["level"] for r in rows)),
                "healthchecks": sum(r.get("path") == "/healthz" for r in rows),
                "incident_lines": len(window),
                "incident_levels": dict(Counter(r["level"] for r in window_rows)),
                "incident_healthchecks": sum(r.get("path") == "/healthz" for r in window_rows),
                "ingested_lines": ingested, "ingestion_verified_by_service_and_level": True,
                "ingestion_seconds": ingest_seconds,
                "trace_id": trace_id,
            },
            "findings": {
                "top_errors": top,
                "slow_db": jsonlines((CAP / "content" / "slow_db.txt").read_text()),
                "deployments": jsonlines((CAP / "content" / "deployments.txt").read_text()),
                "trace": trace,
            },
            "baselines": baselines,
            "cli_aggregation_total": cli_total,
            "direct_http_workflow_responses": direct_content,
            "direct_http": http_equiv,
            "tools": tools,
            "skills": skills,
            "all_skill_frontmatter": measure(all_frontmatter),
            "calls": calls,
            "scenarios": scenarios,
        }
    finally:
        for m in reversed(clients):
            m.close()
        code = stop(vl)
        vlog.close()
        shutil.rmtree(tmp, ignore_errors=True)
        cleanup = {
            "victorialogs_exit_code": code,
            "victorialogs_stopped": vl is None or vl.poll() is not None,
            "mcp_all_stopped": all(m.p.poll() is not None for m in clients),
            "temporary_storage_removed": not tmp.exists(),
        }
        print("Cleanup:", cleanup, flush=True)
        summary["cleanup"] = cleanup

    save(RES / "summary.json", json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    env = [
        f"Run time: {datetime.now().astimezone().isoformat()}",
        f"OS: {platform.platform()}",
        f"Architecture: {platform.machine()}",
        f"CPU count: {os.cpu_count()}",
        f"Python: {platform.python_version()}",
        f"tiktoken: {importlib.metadata.version('tiktoken')}",
        "Tokenizers: o200k_base (primary), cl100k_base (secondary)",
    ]
    for c in (["jq", "--version"], ["grep", "--version"], ["curl", "--version"], ["google-chrome", "--version"]):
        try:
            env.append(subprocess.check_output(c, text=True, stderr=subprocess.STDOUT).splitlines()[0])
        except Exception as e:
            env.append(f"{c[0]}: unavailable ({e})")
    for name, b in summary["versions"]["binaries"].items():
        env.append(f"{name}: {b['version']} binary={b['binary_bytes']} bytes archive={b['archive_bytes']} bytes sha256={b['sha256']}")
    for r, c in summary["versions"]["git_commits"].items():
        env.append(f"VictoriaMetrics/{r}: {c}")
    env += [
        f"VictoriaLogs listener: {base}",
        "VictoriaLogs flags: -retentionPeriod=100y -memory.allowedBytes=512MB",
        "MCP transport: stdio; default tools enabled except in separate reduced-tools measurement",
        f"Dataset: {len(rows)} lines; sha256={summary['dataset']['sha256']}",
        f"Cleanup: {compact(summary['cleanup'])}",
    ]
    save(RES / "environment.txt", "\n".join(env) + "\n")

if __name__ == "__main__":
    def terminate(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, terminate)
    main()
