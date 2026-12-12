"""i18n catalog parity: the three locales must carry the same keys.

The Laravel catalogs (286/289/288 keys) were ported into
`src/app/translations/*.json`; an asymmetric port would silently fall back to
the raw key in the locale that lost it.
"""
from __future__ import annotations

import json
from pathlib import Path

_DIR = Path(__file__).resolve().parent.parent / "src" / "app" / "translations"

# Report pages still unported in FastAPI (see docs/laravel-port-report.md).
# Their labels are preserved here so the Laravel translations survive deletion.
PORTED_REPORT_KEYS = (
    "A/R & A/P",
    "A/R Receipts",
    "A/P Payments",
    "By Shipper",
    "By Shipping Lines",
    "By Agent",
    "By Consignee (Import Only)",
    "Shipment Count",
    "Operational Cost (USD)",
    "Gross Profit (USD)",
    "Margin %",
    "Avg Rate (USD)",
    "No performance data.",
    "Metric formulas not yet defined.",
    "VENDOR table not synced — page blocked.",
    "No receipts found.",
    "No payments found.",
)


def _keys(lang: str) -> set[str]:
    return set(json.loads((_DIR / f"{lang}.json").read_text(encoding="utf-8")))


def test_all_locales_share_one_key_set():
    en, id_, zh = _keys("en"), _keys("id"), _keys("zh")
    assert en == id_ == zh, {
        "missing_in_id": sorted(en - id_),
        "missing_in_zh": sorted(en - zh),
        "extra_in_id": sorted(id_ - en),
        "extra_in_zh": sorted(zh - en),
    }


def test_ported_report_keys_present_in_every_locale():
    for lang in ("en", "id", "zh"):
        missing = [k for k in PORTED_REPORT_KEYS if k not in _keys(lang)]
        assert not missing, f"{lang} missing {missing}"
