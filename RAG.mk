CHUNK_SIZE ?= 2000
K ?= 5
QUERY ?= "What is the size of belgium?"

install:
	uv sync

index:
	uv run python -m src index $(CHUNK_SIZE)

search:
	uv run python -m src search $(QUERY) -k $(K)

run:
	@clear
	@uv run python -m src

debug:
	uv run python -m pdb -m src

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +

lint:
	-uv run flake8 . --exclude=.venv
	uv run mypy . --exclude "(.venv)" --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

.PHONY: install index run debug clean lint
