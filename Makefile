# Common development tasks for CMT Dashboard.
# Usage: make <target>   (GNU Make on Linux/macOS; `mingw32-make` on Windows)

.PHONY: up sync test test-parity test-all audit lint gates gates-fast production-audit help

up:         ## Start dashboard + run one-off sync (docker)
	docker compose up --build

sync:       ## Rebuild SQLite DBs from DBF/ (multi-company auto-detect)
	DBF_DIR="$(CURDIR)/DBF" DATA_DIR="$(CURDIR)/data" DATABASE_URL="$(CURDIR)/data/CMT.db" python tools/sync_db.py

test:       ## Run the pytest suite (app tests; parity harness is standalone)
	python -m pytest tests/ --ignore=tests/parity

test-parity:  ## Capture the parity baseline JSON (pytest tests/parity -q)
	python -m pytest tests/parity -q

test-all:   ## Run app tests + parity harness (separate pytest invocations)
	python -m pytest tests/ --ignore=tests/parity
	python -m pytest tests/parity -q

gates:      ## Run EVERY parity/schema gate: both suites + baseline diff + real-DB audit (tools/run_gates.py)
	PYTHONIOENCODING=utf-8 python tools/run_gates.py

gates-fast:  ## Gate set without the real-DB production audit (hosted-CI equivalent)
	PYTHONIOENCODING=utf-8 python tools/run_gates.py --fast

production-audit:  ## Audit the query layer's every branch against copies of the real data/*.db schemas
	PYTHONIOENCODING=utf-8 python tools/audit_production_queries.py

audit:      ## Scan dependencies for known vulnerabilities
	pip-audit -r src/requirements.txt

lint:       ## Lint (ruff if available; no-op otherwise)
	ruff check src/ tools/ tests/ 2>/dev/null || echo "ruff not installed — skipping"

help:       ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'