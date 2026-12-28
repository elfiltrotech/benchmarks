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
