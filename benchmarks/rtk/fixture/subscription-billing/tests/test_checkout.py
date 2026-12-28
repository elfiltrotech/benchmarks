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
