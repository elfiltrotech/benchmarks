#!/usr/bin/env python3
"""Create a deterministic local Python project with 32 commits and a dirty worktree."""
import os, subprocess, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def create(repo: Path, env: dict):
    if repo.exists():
        raise SystemExit(f"Refusing to overwrite existing fixture: {repo}")
    repo.mkdir(parents=True)

    def write(name, content):
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content.lstrip("\n"), encoding="utf-8")

    def git(*args, extra=None):
        e = dict(env)
        if extra:
            e.update(extra)
        return subprocess.run(["git", *args], cwd=repo, env=e, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode()

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Ana Torres")
    git("config", "user.email", "ana@example.com")
    git("config", "commit.gpgsign", "false")

    write(".gitignore", "__pycache__/\n.pytest_cache/\n*.pyc\n.env\n")
    write("README.md", """
# Subscription billing service

Small service that calculates subscription invoices, discounts and taxes.
""")
    write("pyproject.toml", """
[project]
name = "subscription-billing"
version = "0.8.0"
requires-python = ">=3.11"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
""")
    write("billing/__init__.py", '"""Subscription billing package."""\n')
    write("billing/pricing.py", """
PLANS = {"free": 0, "pro": 2000, "team": 5000}

def base_price(plan, seats):
    if plan not in PLANS:
        raise ValueError(f"unknown plan: {plan}")
    if seats < 1:
        raise ValueError("seats must be positive")
    return PLANS[plan] * seats

def apply_discount(amount, percent):
    if not 0 <= percent <= 100:
        raise ValueError("discount must be between 0 and 100")
    # Intentional regression: the percentage is divided by 1000 instead of 100.
    return amount - (amount * percent // 1000)

def add_tax(amount, basis_points):
    return amount + (amount * basis_points + 5000) // 10000
""")
    write("billing/invoices.py", """
from billing.pricing import add_tax, apply_discount, base_price

def calculate_invoice(subscription):
    subtotal = base_price(subscription["plan"], subscription["seats"])
    discounted = apply_discount(subtotal, subscription.get("discount", 0))
    total = add_tax(discounted, subscription.get("tax_bp", 0))
    return {
        "customer": subscription["customer"],
        "currency": "USD",
        "subtotal_cents": subtotal,
        "discounted_cents": discounted,
        "total_cents": total,
        "status": "draft",
    }

def finalize_invoice(subscription):
    invoice = calculate_invoice(subscription)
    invoice["status"] = "issued"
    return invoice
""")
    write("billing/service.py", """
from billing.invoices import finalize_invoice

def checkout(request):
    subscription = {
        "plan": request["plan"],
        "seats": request.get("seats", 1),
        "discount": request.get("discount", 0),
        "tax_bp": request.get("tax_bp", 0),
    }
    if "customer" in request:
        subscription["customer"] = request["customer"]
    return finalize_invoice(subscription)

def monthly_renewal(requests):
    return [checkout(request) for request in requests]
""")
    write("tests/test_pricing.py", """
import pytest
from billing.pricing import add_tax, apply_discount, base_price

@pytest.mark.parametrize("plan,seats,expected", [
    ("free", 1, 0),
    ("pro", 1, 2000),
    ("pro", 3, 6000),
    ("team", 2, 10000),
])
def test_base_price(plan, seats, expected):
    assert base_price(plan, seats) == expected

def test_unknown_plan():
    with pytest.raises(ValueError):
        base_price("enterprise", 1)

def test_invalid_seats():
    with pytest.raises(ValueError):
        base_price("pro", 0)

def test_no_discount():
    assert apply_discount(2000, 0) == 2000

def test_invalid_discount():
    with pytest.raises(ValueError):
        apply_discount(2000, 101)

@pytest.mark.parametrize("amount,tax,expected", [
    (1000, 0, 1000),
    (1000, 1000, 1100),
    (999, 500, 1049),
])
def test_tax(amount, tax, expected):
    assert add_tax(amount, tax) == expected
""")
    write("tests/test_checkout.py", """
from billing.service import checkout, monthly_renewal

def test_checkout_without_discount():
    invoice = checkout({"customer": "cus_001", "plan": "pro"})
    assert invoice["total_cents"] == 2000
    assert invoice["status"] == "issued"

def test_discounted_checkout():
    print("checkout request: customer=cus_042 plan=team seats=2 discount=25")
    invoice = checkout({
        "customer": "cus_042",
        "plan": "team",
        "seats": 2,
        "discount": 25,
        "tax_bp": 1000,
    })
    assert invoice == {
        "customer": "cus_042",
        "currency": "USD",
        "subtotal_cents": 10000,
        "discounted_cents": 7500,
        "total_cents": 8250,
        "status": "issued",
    }

def test_renewal_requires_customer():
    monthly_renewal([
        {"customer": "cus_001", "plan": "free"},
        {"plan": "pro", "seats": 1},
    ])
""")
    modules = [
        ("customers", "Customer records"),
        ("currency", "Currency conversion"),
        ("coupons", "Coupon validation"),
        ("webhooks", "Payment webhook handling"),
        ("notifications", "Email notifications"),
        ("audit", "Audit events"),
        ("reports", "Monthly revenue reports"),
        ("retry", "Payment retry policy"),
    ]
    for name, desc in modules:
        write(f"billing/{name}.py", f'"""{desc}."""\n\nVERSION = 1\n')
    for name in ["Dockerfile", "Makefile", "docker-compose.yml", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md", "requirements.txt", ".editorconfig"]:
        write(name, f"# {name}\n")
    for name in ["docs/architecture.md", "docs/deployment.md", "scripts/seed.py", "billing/legacy.py", ".github/workflows/ci.yml"]:
        write(name, f"# {name}\n")

    messages = [
        "Initial subscription billing service",
        "Add customer records",
        "Add currency conversion helpers",
        "Document local development setup",
        "Add coupon validation",
        "Handle payment webhooks",
        "Add invoice notification templates",
        "Record audit events for issued invoices",
        "Add monthly revenue reporting",
        "Retry failed payments with backoff",
        "Add Docker configuration",
        "Add continuous integration workflow",
        "Validate seat counts before checkout",
        "Reject unknown subscription plans",
        "Document deployment process",
        "Add seed data for development",
        "Round invoice taxes to nearest cent",
        "Improve error messages for discounts",
        "Add team plan to pricing documentation",
        "Separate invoice calculation from delivery",
        "Add regression tests for free subscriptions",
        "Update changelog for release 0.7",
        "Make audit records easier to search",
        "Document webhook retry behavior",
        "Add monthly renewal workflow",
        "Refactor customer lookup helpers",
        "Update deployment notes",
        "Add tests for tax calculation",
        "Prepare release 0.8",
        "Change discount calculation",
        "Add checkout tests for discounted subscriptions",
        "Document known billing limitations",
    ]
    authors = [("Ana Torres", "ana@example.com"), ("Luis Pérez", "luis@example.com"), ("Marta Ruiz", "marta@example.com")]
    from datetime import datetime, timedelta, timezone
    start = datetime(2026, 11, 20, 9, 0, tzinfo=timezone.utc)
    for i, msg in enumerate(messages):
        if i:
            p = repo / "CHANGELOG.md"
            with p.open("a", encoding="utf-8") as f:
                f.write(f"- {msg}\n")
        git("add", "-A")
        author, email = authors[i % len(authors)]
        date = (start + timedelta(days=i)).isoformat()
        args = ["commit", "-q", "-m", msg]
        if i % 3 == 0:
            args += ["-m", f"Context: {msg.lower()}. This change is part of the ongoing maintenance of the subscription billing service and was reviewed with the team."]
        git(*args, extra={"GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": email,
                          "GIT_COMMITTER_NAME": author, "GIT_COMMITTER_EMAIL": email,
                          "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})

    def append(name, text):
        with (repo / name).open("a", encoding="utf-8") as f:
            f.write(text)

    append("billing/customers.py", "\ndef normalize_email(email):\n    return email.strip().lower()\n")
    append("billing/audit.py", "\nRETENTION_DAYS = 90\n")
    write("billing/export.py", '"""CSV invoice export."""\n')
    git("add", "billing/customers.py", "billing/audit.py", "billing/export.py")

    append("README.md", "\nRun tests with: pytest\n")
    append("billing/coupons.py", "\nMAX_COUPON_PERCENT = 50\n")
    append("billing/webhooks.py", "\nTIMEOUT_SECONDS = 10\n")
    append("docs/deployment.md", "\nUse a health check before switching traffic.\n")
    (repo / "billing/legacy.py").unlink()

    write("NOTES.md", "# Pending work\n\nInvestigate discount regression.\n")
    write("todo-release.txt", "Review invoice totals before release.\n")
    write("benchmark-notes.txt", "Compare monthly report queries.\n")
    write("experiments/new_pricing.py", "# Experimental pricing\n")
    write(".env.example", "PAYMENT_PROVIDER=sandbox\n")
    write("scripts/check_invoices.py", "# Check invoice consistency\n")

    stamp = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc).timestamp()
    for p in repo.rglob("*"):
        if ".git" not in p.relative_to(repo).parts:
            os.utime(p, (stamp, stamp))
    return repo
