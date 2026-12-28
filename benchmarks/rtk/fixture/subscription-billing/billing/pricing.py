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
