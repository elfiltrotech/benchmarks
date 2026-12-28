#!/usr/bin/env python3
"""Generate a deterministic 5,000-line noisy CI log containing two actual errors."""
import hashlib, json, random, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261228
TOTAL = 5000

def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p

def actual_errors():
    with tempfile.TemporaryDirectory(prefix="cm-errors-") as td:
        d = Path(td)
        (d / "src").mkdir()
        (d / "tests").mkdir()
        (d / "src" / "billing.ts").write_text(
            'export interface Invoice { subtotal: number; tax: number; }\n'
            'export function invoiceTotal(invoice: Invoice): number {\n'
            '  return invoice.subtotal + invoice.tax;\n'
            '}\n'
            'export const checkoutTotal = invoiceTotal({ subtotal: 1200, tax: "216" });\n',
            encoding="utf-8")
        tsc = ROOT / "runtime" / "node_modules" / "typescript" / "bin" / "tsc"
        compiler = run(["node", str(tsc), "--noEmit", "--strict", "--pretty", "false", "src/billing.ts"], d)
        if compiler.returncode == 0:
            raise RuntimeError("Expected TypeScript compilation to fail")
        (d / "src" / "__init__.py").write_text("")
        (d / "src" / "inventory.py").write_text(
            "def reserve_stock(available, requested):\n"
            "    remaining = available - requested\n"
            "    if remaining < 0:\n"
            "        return 0\n"
            "    return remaining - 1\n", encoding="utf-8")
        (d / "tests" / "test_inventory.py").write_text(
            "import unittest\n"
            "from src.inventory import reserve_stock\n\n"
            "class InventoryTests(unittest.TestCase):\n"
            "    def test_reserve_stock_decrements_exact_quantity(self):\n"
            "        remaining = reserve_stock(available=12, requested=5)\n"
            "        self.assertEqual(remaining, 7, \"stock reservation must subtract only the requested quantity\")\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main(verbosity=2)\n", encoding="utf-8")
        test = run([sys.executable, "-m", "unittest", "tests.test_inventory", "-v"], d)
        if test.returncode == 0:
            raise RuntimeError("Expected unit test to fail")
        e1 = compiler.stdout.replace(td + "/", "").rstrip("\n").splitlines()
        e2 = test.stdout.replace(td + "/", "").rstrip("\n").splitlines()
        # Keep the assertion failure block, omitting the redundant test-runner header/footer.
        start = next(i for i, l in enumerate(e2) if l.startswith("FAIL:"))
        end = next(i for i, l in enumerate(e2) if l.startswith("AssertionError"))
        e2 = e2[start:end + 1]
        fixtures = ROOT / "data" / "fixtures"
        fixtures.mkdir(parents=True, exist_ok=True)
        for rel in ["src/billing.ts", "src/inventory.py", "tests/test_inventory.py"]:
            dest = fixtures / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((d / rel).read_bytes())
        (ROOT / "data" / "actual-errors.json").write_text(json.dumps({
            "compiler_command": "node runtime/node_modules/typescript/bin/tsc --noEmit --strict --pretty false src/billing.ts",
            "compiler_exit_code": compiler.returncode,
            "compiler_output": compiler.stdout.replace(td + "/", ""),
            "test_command": "python3 -m unittest tests.test_inventory -v",
            "test_exit_code": test.returncode,
            "test_output": test.stdout.replace(td + "/", ""),
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return e1, e2

def main():
    e1, e2 = actual_errors()
    rng = random.Random(SEED)
    modules = ["auth", "billing", "catalog", "inventory", "notifications", "orders", "payments", "search", "shipping", "users"]
    base = datetime(2026, 12, 28, 14, 0, 0, tzinfo=timezone.utc)
    lines = []
    for i in range(TOTAL):
        m = rng.choice(modules)
        n = rng.randint(1, 999)
        ms = rng.randint(2, 950)
        ts = (base + timedelta(milliseconds=i * 37)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        phase = "build" if i < 2200 else "test"
        if phase == "build":
            choices = [
                f"INFO  [build] compiling src/{m}/{m}-{n}.ts ({ms} ms)",
                f"DEBUG [cache] hit key={m}:{n:04d} size={rng.randint(100, 90000)} bytes",
                f"INFO  [bundle] emitted chunk {m}.{n}.js ({rng.randint(2, 800)} KiB)",
                f"WARN  [lint] src/{m}/{m}-{n}.ts:{rng.randint(1,180)} unused variable draft{n}; auto-fix available",
                f"DEBUG [deps] resolved package @fixture/{m}-utils@1.{n % 20}.{n % 9}",
                f"INFO  [build] src/{m}/error-handler.ts compiled successfully; 0 errors",
                f"WARN  [bundle] sourcemap for {m}-{n}.js exceeds advisory size; continuing",
            ]
        else:
            choices = [
                f"PASS  tests/{m}/{m}-{n}.test.ts ({ms} ms)",
                f"DEBUG [test] setup database fixture {m}_{n} transaction=tx-{rng.randint(10000,99999)}",
                f"INFO  [test] {m} case {n}: assertions passed in {ms} ms",
                f"DEBUG [http] GET /api/{m}/{n} status=200 duration={ms}ms",
                f"INFO  [test] {m} handles invalid input and returns expected error response",
                f"WARN  [test] slow fixture cleanup for {m}_{n}: {ms} ms",
                f"DEBUG [worker-{n % 8}] teardown {m} fixture {n}; retry count=0",
            ]
        lines.append(f"{ts} {rng.choice(choices)}")
    planted = {}
    for key, start, block, before, after in [
        ("compiler", 1374, e1, "INFO  [build] running TypeScript type check", "INFO  [build] type check finished; continuing other CI jobs"),
        ("runtime", 3816, e2, "INFO  [test] running tests.test_inventory", "INFO  [test] inventory worker finished; remaining workers continue"),
    ]:
        idx = start - 1
        lines[idx - 1] = lines[idx - 1].split(" ", 1)[0] + " " + before
        for j, l in enumerate(block):
            lines[idx + j] = l
        lines[idx + len(block)] = lines[idx + len(block)].split(" ", 1)[0] + " " + after
        planted[key] = {
            "start_line": start, "end_line": start + len(block) - 1,
            "lines": block,
            "preceding_line": lines[idx - 1],
            "following_line": lines[idx + len(block)],
        }
    assert len(lines) == TOTAL
    data = ("\n".join(lines) + "\n").encode("utf-8")
    out = ROOT / "data" / "build-test.log"
    out.write_bytes(data)
    meta = {"seed": SEED, "lines": TOTAL, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "encoding": "UTF-8",
            "description": "Synthetic deterministic CI noise with two errors captured from actual failing TypeScript and Python runs.",
            "errors": planted}
    (ROOT / "data" / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "data" / "SHA256SUMS").write_text(f"{meta['sha256']}  build-test.log\n")
    print(json.dumps(meta, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
