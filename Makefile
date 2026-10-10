export PYTHONPATH := src
START ?= 2019
END ?= 2024

.PHONY: install ingest bronze silver gold quality all test lint app up down
install:  ; pip install -r requirements.txt
ingest:   ; python -m frio ingest --start $(START) --end $(END)
bronze:   ; python -m frio bronze
silver:   ; python -m frio silver
gold:     ; python -m frio gold
quality:  ; python -m frio quality
all: ingest bronze silver quality gold
test:     ; pytest -q
lint:     ; ruff check src tests scripts app
app:      ; streamlit run app/streamlit_app.py
up:       ; docker compose up -d
down:     ; docker compose down
