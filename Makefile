.PHONY: install run debug gui lint lint-strict clean

VENV := .venv
PYTHON := $(VENV)/bin/python

install: $(VENV)
	$(PYTHON) -m pip install -r requirements.txt

$(VENV):
	python3 -m venv $(VENV)

run:
	python3 main.py $(MAP)

debug:
	python3 -m pdb main.py $(MAP)

gui:
	python3 main.py $(MAP) --gui

lint:
	$(PYTHON) -m flake8 . --exclude $(VENV)
	$(PYTHON) -m mypy . --exclude $(VENV) --warn-return-any \
			--warn-unused-ignores --ignore-missing-imports \
			--disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 . --exclude $(VENV)
	$(PYTHON) -m mypy . --exclude $(VENV) --strict

clean:
	find . -path ./$(VENV) -prune -o -type d -name __pycache__ -exec rm -rf {} +
	find . -path ./$(VENV) -prune -o -type d -name .mypy_cache -exec rm -rf {} +
	find . -path ./$(VENV) -prune -o -name "*.pyc" -exec rm -rf {} +