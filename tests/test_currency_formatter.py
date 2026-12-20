"""Currency formatter regression test — exercises the _money filter without importing the app.

Run: python3 tests/test_currency_formatter.py
"""
import ast
from pathlib import Path


def _load_money():
    """Extract the _money function from src/app/main.py via AST (app import is broken)."""
    src_path = Path(__file__).resolve().parent.parent / "src" / "app" / "main.py"
    src = src_path.read_text(encoding="utf-8")
    fn = next(
        n for n in ast.parse(src).body
        if isinstance(n, ast.FunctionDef) and n.name == "_money"
    )
    ns = {}
    code = compile(ast.Module(body=[fn], type_ignores=[]), str(src_path), "exec")
    exec(code, ns)
    return ns["_money"]


def test_money_filter_currency_normalization():
    m = _load_money()
    # Rupiah codes (raw stored variants) -> Rp
    assert m(100000, "RP.") == "Rp 100.000"
    assert m(100000, "rp.") == "Rp 100.000"
    assert m(100000, " RP ") == "Rp 100.000"
    assert m(100000, "RP") == "Rp 100.000"
    assert m(100000, "IDR") == "Rp 100.000"
    # USD / unknown -> $ fallback
    assert m(100000, "USD") == "$100,000.00"
    assert m(100000, "XYZ") == "$100,000.00"
    # None value -> ""
    assert m(None, "USD") == ""


if __name__ == "__main__":
    test_money_filter_currency_normalization()
    print("All _money formatter assertions passed.")
