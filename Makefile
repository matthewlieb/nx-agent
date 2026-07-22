PYTHON ?= python3
VENV   ?= .venv
PIP     = $(VENV)/bin/pip
PY      = $(VENV)/bin/python
UVICORN = $(VENV)/bin/uvicorn

# On Windows Git Bash, override at invocation time if needed, e.g.:
#   make install PYTHON=python VENV=.venv
# and venv paths become $(VENV)/Scripts/... — see README "Windows setup" for the exact commands.

.PHONY: help install nx-mcp ingest doctor dev backend frontend agent smoke-test clean

help:
	@echo "  make install         - create venv + install Python deps + frontend deps"
	@echo "  make nx-mcp          - init/update the vendor/NX_MCP submodule"
	@echo "  make ingest          - load data/knowledge/ into the Chroma store"
	@echo "  make doctor          - verify env, deps, NX_MCP submodule, Chroma"
	@echo "  make dev             - run FastAPI backend + React frontend (parallel)"
	@echo "  make backend         - run only the FastAPI backend"
	@echo "  make frontend        - run only the React control panel"
	@echo "  make agent           - run the agent loop in a CLI repl (no UI)"
	@echo "  make smoke-test      - run scripts/smoke_test.py against real NX_MCP tools"
	@echo "  make clean           - remove caches + Chroma data"

$(VENV)/bin/activate:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e .

install: $(VENV)/bin/activate
	@echo "Python deps installed in $(VENV)"
	@cd ui/frontend && (test -d node_modules || npm install)
	@echo "Frontend deps installed"

nx-mcp:
	@if [ ! -f .gitmodules ]; then \
		echo "No .gitmodules yet — you need to fork DreamEnding/NX_MCP and add it as a"; \
		echo "submodule first. See README.md 'Vendoring NX_MCP' for the exact commands."; \
		exit 1; \
	fi
	@git submodule update --init --recursive vendor/NX_MCP
	@echo ""
	@echo "==> vendor/NX_MCP ready. Set UGII_BASE_DIR in .env to your NX install directory."

ingest: $(VENV)/bin/activate
	$(PY) scripts/ingest_knowledge.py

doctor: $(VENV)/bin/activate
	$(PY) scripts/doctor.py

backend: $(VENV)/bin/activate
	$(UVICORN) ui.backend.app:app --host 127.0.0.1 --port 8000 --reload

frontend:
	cd ui/frontend && npm run dev

agent: $(VENV)/bin/activate
	$(PY) -m agent.main

smoke-test: $(VENV)/bin/activate
	$(PY) scripts/smoke_test.py

dev:
	@trap 'kill 0' INT; \
	$(MAKE) backend & \
	$(MAKE) frontend & \
	wait

clean:
	rm -rf $(VENV) data/.chroma data/.cache **/__pycache__
	@echo "Cleaned."
