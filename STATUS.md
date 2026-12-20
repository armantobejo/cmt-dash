STATUS — Run build, tests, linters; record failures
====================================================

1. Install deps using existing manifest and lockfile
   - .test_venv already populated with deps from src/requirements.txt (8 pkgs) and src/requirements-dev.txt (4 pkgs)
   - No new deps added

2. Run build/compile step if any
   - No build system: no setup.py, no pyproject.toml, no Makefile compile target
   - Python project runs directly; no compilation needed

3. Run test suite
   - 25 test files present in tests/
   - ALL 19+ test files FAIL with ImportError
   - Repeating error: `ImportError: cannot import name 'main' from 'app' (unknown location)`
   - Other: `ModuleNotFoundError: No module named 'app.main'`
   - Root cause: src/app/ has no __init__.py and no Python modules — the package was removed (likely during Laravel transfer)
   - pytest collection errors: 19 interrupted; no tests actually executed

4. Run linter/typecheck
   - ruff check src/ tools/ tests/: 188 errors found (149 fixable with --fix)
   - Common: F401 reimport of f-strings without placeholders, F541 f-string without placeholders

5. If no tests exist, say so explicitly — do not write new ones here
   - Tests exist but are broken due to missing app package — cannot run them

6. Missing tooling
   - No PHPUnit at repo root (laravel/phpunit.xml exists separately)
   - No mypy type errors checked (src/ has no .py files outside src/app directories)
   - Full ruff suite not completed beyond 188 errors

Summary: Build passes (no compile). Tests broken (ImportError: app package missing). Linter: 188 ruff errors. Missing tooling: phpunit not at root, app package broken, no typecheck run.

FAILURES:
- Test collection: 19 ImportError entries (cannot import name 'main' from 'app')
- Linter: 188 ruff errors across sync_db.py and other modules