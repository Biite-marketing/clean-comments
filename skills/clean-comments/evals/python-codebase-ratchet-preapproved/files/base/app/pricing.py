# SPDX-License-Identifier: Apache-2.0
"""Pricing rules."""
from decimal import Decimal, ROUND_HALF_UP


def round_price(value: Decimal) -> Decimal:
    """Round to whole cents, half-up."""
    # Python's default rounding is banker's rounding, which Dutch invoices may not use
    # (the Belastingdienst requires commercial rounding), so we force ROUND_HALF_UP.
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def apply_discount(price: Decimal, pct: int) -> Decimal:
    # pct is a percentage like 10 for 10%
    # the result is not rounded here, callers round it
    return price * (100 - pct) / 100


def total(prices):
    # added by jan 2021-03-02
    t = Decimal(0)
    for p in prices:  # sum them
        t += p
    # return t
    # print("total", t)
    return round_price(t)
