"""Regression tests for RP. currency code formatting.
1. Unit tests: _money() resolves 'RP.'/'RP'/'rp' to IDR format (Rp prefix, no '$').
2. Structural tests: templates pass row currency to the money filter so that
   UNIT Price and AMOUNT share the same formatter via normalization — not
   the old hardcoded 'usd'/'idr' conditionals that rendered '$' for 'RP.'.
"""
from __future__ import annotations

import re
from pathlib import Path

from app.main import _money


# ---------------------------------------------------------------------------
# 1. Money filter unit tests
# ---------------------------------------------------------------------------

def test_money_rp_currency_formats_without_dollar():
    """'RP.' and variants must format as Rp (IDR), never as $ (USD)."""
    for code in ("RP.", "RP", "rp", "rp."):
        result = _money(500, code)
        assert result == "Rp 500", (
            f"_money(500, {code!r}) should give 'Rp 500', got {result!r}"
        )
        assert "$" not in result, (
            f"_money(500, {code!r}) should NOT contain '$', got {result!r}"
        )

    # Standard IDR code still works
    assert _money(2825370, "IDR") == "Rp 2.825.370"

    # USD code still uses $ format
    assert _money(1171.50) == "$1,171.50"
    assert _money(1171.50, "USD") == "$1,171.50"
    assert _money(1171.50, "usd") == "$1,171.50"

    # None handling
    assert _money(None, "idr") == ""


def test_money_fallback_currency_uses_usd():
    """Unrecognized currency codes fall through to USD format ($)."""
    for code in ("EUR", "GBP", "unknown", ""):
        result = _money(100, code)
        assert "$" in result or result == "", (
            f"_money(100, {code!r}) should fallback to $, got {result!r}"
        )


# ---------------------------------------------------------------------------
# 2. Template structural tests
# ---------------------------------------------------------------------------

INVOICE_DETAIL_PATH = "src/app/templates/invoice_detail.html"
SHIPMENT_DETAIL_PATH = "src/app/templates/shipment_detail.html"


def _read_template(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_invoice_template_uses_currency_normalizer():
    """Invoice SELLING (UNIT Price) and JUMLAH (AMOUNT) cells must both use
    money(item.CURRENCY) so they share the same formatter via normalization."""
    content = _read_template(INVOICE_DETAIL_PATH)

    # Both cells must pass the row's CURRENCY to the money filter
    assert re.search(r"item\.SELLING\|money\(item\.CURRENCY\)", content), (
        "invoice_detail.html: SELLING cell must use money(item.CURRENCY)"
    )
    assert re.search(r"item\.JUMLAH\|money\(item\.CURRENCY\)", content), (
        "invoice_detail.html: JUMLAH cell must use money(item.CURRENCY)"
    )

    # Old buggy patterns must be ABSENT
    # e.g. {{ item.SELLING|money('usd') if item.CURRENCY != 'RP' else item.SELLING|money('idr') }}
    assert not re.search(
        r"item\.SELLING\|money\('usd'\) if item\.CURRENCY", content
    ), "invoice_detail.html must NOT contain old hardcoded 'RP' conditional for SELLING"
    assert not re.search(
        r"item\.JUMLAH\|money\('usd'\) if item\.CURRENCY", content
    ), "invoice_detail.html must NOT contain old hardcoded 'RP' conditional for JUMLAH"


def test_shipment_template_uses_currency_normalizer():
    """Shipment line-section 'auto' branch must pass it[c.cur_key] to money
    filter — not the old conditional that rendered '$' for 'RP.'."""
    content = _read_template(SHIPMENT_DETAIL_PATH)

    # Auto fmt branch must pass the row's currency to money filter
    assert re.search(
        r"v\|money\(it\[c\.cur_key\]\)", content
    ), "shipment_detail.html: auto fmt branch must use v|money(it[c.cur_key])"

    # Old buggy conditional must be ABSENT
    assert not re.search(
        r"\(v\|money\('idr'\)\) if \(it\[c\.cur_key\] or ''\) == 'RP' else \(v\|money\('usd'\)\)",
        content,
    ), "shipment_detail.html must NOT contain the old hardcoded 'RP' conditional"

    # UNIT Price and AMOUNT columns both use fmt='auto' with cur_key='CURRENCY'
    auto_cols = re.findall(
        r"'key': '(SELLING|UNITPRICE|JUMLAH)', 'label': _t\('(Unit Price|Amount|Rate)'\).*?'fmt': 'auto', 'cur_key': 'CURRENCY'",
        content,
    )
    assert auto_cols, (
        "shipment_detail.html must define UNIT Price / AMOUNT columns with fmt='auto', cur_key='CURRENCY'"
    )
