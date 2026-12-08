.PHONY: install dev-install lint format test demo clean

install:
	pip install -e .

dev-install:
	pip install -e . -r requirements-dev.txt

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .

test:
	pytest

demo:
	reconlens demo --out demo-output --verbose

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache *.egg-info reconlens-output reconlens-demo-output demo-output
