export PYTHONPATH := src
export UV_LINK_MODE := copy          # évite les avertissements de uv sur un disque /mnt/c ou /mnt/d

START ?= 2019
END ?= 2024
PYTHON_VERSION ?= 3.11
VENV := .venv
PY := $(VENV)/bin/python

.PHONY: install reinstall doctor ingest bronze silver quality gold all test lint app up down

# Crée le .venv seulement s'il n'existe pas
$(PY):
	uv venv --python $(PYTHON_VERSION) $(VENV)

install: $(PY)
	uv pip install --python $(PY) -r requirements.txt

reinstall:
	rm -rf $(VENV)
	$(MAKE) install

doctor:
	@$(PY) --version
	@java -version 2>&1 | head -1
	@$(PY) -c "import pyspark; print('pyspark', pyspark.__version__)"

ingest:   ; $(PY) -m frio ingest --start $(START) --end $(END)
bronze:   ; $(PY) -m frio bronze
silver:   ; $(PY) -m frio silver
quality:  ; $(PY) -m frio quality
gold:     ; $(PY) -m frio gold
all: ingest bronze silver quality gold

test:     ; $(PY) -m pytest -q
lint:     ; $(PY) -m ruff check src tests scripts app jobs
app:      ; $(PY) -m streamlit run app/streamlit_app.py

up:       ; docker compose up -d
down:     ; docker compose down
