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
