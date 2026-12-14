from decimal import Decimal

from app.pricing import apply_discount, round_price, total


def test_round_half_up():
    assert round_price(Decimal("0.125")) == Decimal("0.13")


def test_discount():
    assert apply_discount(Decimal("200"), 10) == Decimal("180")


def test_total():
    assert total([Decimal("1.005"), Decimal("2")]) == Decimal("3.01")
