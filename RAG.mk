SGOINFRE_DIR ?= /sgoinfre/students/$(USER)
RAG_WORK_DIR ?= $(SGOINFRE_DIR)/rag_cache

export UV_CACHE_DIR ?= $(RAG_WORK_DIR)/uv-cache
export UV_PROJECT_ENVIRONMENT ?= $(RAG_WORK_DIR)/.venv
export HF_HOME ?= $(RAG_WORK_DIR)/hf-cache

install:
	uv sync

setup:
	mkdir -p data/raw data/processed data/output/search_results data/output/search_results_and_answer

api:
	uv run uvicorn src.rag.api.setup_api:app --reload --port 8000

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
	-uv run flake8 src
	uv run mypy src --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

.PHONY: install api run debug clean lint
