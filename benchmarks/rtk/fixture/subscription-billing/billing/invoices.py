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
