#!/usr/bin/env python3
"""Generate a deterministic synthetic microservices incident dataset."""
import json, random
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261228
N = 75000
START = datetime(2026, 12, 28, 14, 0, 0, tzinfo=timezone.utc)
INC_START = datetime(2026, 12, 28, 14, 30, 0, tzinfo=timezone.utc)
INC_END = datetime(2026, 12, 28, 14, 40, 0, tzinfo=timezone.utc)

def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"

def compact(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

def generate():
    rng = random.Random(SEED)
    rows = []
    services = ["gateway", "checkout", "payments", "orders", "inventory", "auth"]
    paths = {
        "gateway": "/api/checkout", "checkout": "/checkout", "payments": "/payments/charge",
        "orders": "/orders", "inventory": "/inventory/reserve", "auth": "/auth/session",
    }

    def add(t, service, level, msg, trace, duration=None, status=200, **extra):
        incident = INC_START <= t < INC_END
        version = "2.4.1" if service == "payments" and t >= INC_START else "2.4.0"
        if service == "payments" and t >= INC_END:
            version = "2.4.2"
        pod = f"{service}-{version.replace('.', '-')}-{rng.randrange(3)}"
        row = {
            "timestamp": iso(t), "namespace": "shop", "service": service,
            "level": level, "message": msg, "pod": pod, "version": version,
            "region": rng.choice(["us-east-1", "us-east-1", "eu-west-1"]),
            "trace_id": trace, "duration_ms": duration if duration is not None else rng.randint(5, 180),
            "status": status,
        }
        row.update(extra)
        rows.append(row)

    # Fixed deployment and rollback events.
    add(INC_START, "payments", "info",
        "deployment completed: payments v2.4.1 db_pool_max=5 previous_db_pool_max=50",
        "0000000000000001", event="deployment")
    add(INC_END, "payments", "info",
        "deployment completed: payments v2.4.2 restored db_pool_max=50",
        "0000000000000002", event="deployment")

    while len(rows) < N:
        idx = len(rows)
        offset_ms = int(idx * 3600000 / N)
        t = START + timedelta(milliseconds=offset_ms)
        incident = INC_START <= t < INC_END
        trace = f"{rng.getrandbits(64):016x}"
        p = rng.random()

        if p < 0.30:
            s = rng.choice(services)
            add(t, s, "info", "GET /healthz 200 OK", trace, rng.randint(1, 8), 200, path="/healthz")
        elif incident and p < 0.64:
            order = rng.randint(100000, 999999)
            wait = rng.randint(2000, 5100)
            # Correlated four-service trace.
            group = [
                ("payments", "warn", f"slow database query SELECT * FROM payments WHERE order_id={order} took {wait}ms", wait, 200,
                 {"db": "postgres-payments", "pool_active": 5, "pool_max": 5}),
                ("payments", "error", f"database connection pool exhausted: timeout acquiring connection after {wait}ms order_id={order}", wait + 3, 500,
                 {"db": "postgres-payments", "pool_active": 5, "pool_max": 5}),
                ("checkout", "error", f"checkout failed: payments returned 500 for order_id={order}", wait + 15, 502, {}),
                ("gateway", "error", f"POST /api/checkout upstream checkout returned 502 for order_id={order}", wait + 25, 502, {}),
            ]
            for j, (s, level, msg, dur, status, extra) in enumerate(group):
                if len(rows) < N:
                    add(t + timedelta(milliseconds=j * 5), s, level, msg, trace, dur, status, **extra)
        elif 0.64 <= p < 0.655:
            s = rng.choice(["inventory", "auth"])
            if s == "inventory":
                add(t, s, "error", f"inventory reservation conflict for sku={rng.randint(1000,9999)}", trace, status=409)
            else:
                add(t, s, "error", f"session token expired for user={rng.randint(1000,99999)}", trace, status=401)
        elif 0.655 <= p < 0.70:
            s = rng.choice(services)
            add(t, s, "warn", f"cache miss for key={s}:{rng.randint(1000,9999)}; falling back to database", trace)
        else:
            s = rng.choice(services)
            order = rng.randint(100000, 999999)
            if s == "payments":
                dur = rng.randint(8, 90)
                add(t, s, "info", f"database query completed in {dur}ms order_id={order}", trace, dur,
                    db="postgres-payments", pool_active=(rng.randint(1, 12) % 5 + 1 if incident else rng.randint(1, 12)), pool_max=5 if incident else 50)
            else:
                add(t, s, "info", f"request completed {paths[s]} order_id={order}", trace, path=paths[s])

    rows.sort(key=lambda r: r["timestamp"])
    out = ROOT / "data" / "logs.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(compact(r) + "\n")
    return rows

if __name__ == "__main__":
    rows = generate()
    print(len(rows), (ROOT / "data" / "logs.jsonl").stat().st_size)
    print(Counter(r["level"] for r in rows))
