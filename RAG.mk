SGOINFRE_DIR ?= /sgoinfre/students/$(USER)
RAG_WORK_DIR ?= $(SGOINFRE_DIR)/rag_cache

export UV_CACHE_DIR ?= $(RAG_WORK_DIR)/uv-cache
export UV_PROJECT_ENVIRONMENT ?= $(RAG_WORK_DIR)/.venv
export HF_HOME ?= $(RAG_WORK_DIR)/hf-cache

CHUNK_SIZE ?= 2000
K ?= 5
QUERY ?= What is the size of belgium?

# SEARCH_PATH ?= data/datasets/UnansweredQuestions/dataset_docs_private.json
# SAVE_SEARCH_PATH ?= data/output/search_results/dataset_docs_private.json
# SAVE_ANSWER_PATH ?= data/output/search_results_and_answer/dataset_docs_private.json
# ANSWER_PATH ?= data/datasets/AnsweredQuestions/dataset_docs_private.json
#
SEARCH_PATH ?= data/datasets/UnansweredQuestions/dataset_docs_public.json
SAVE_SEARCH_PATH ?= data/output/search_results/dataset_docs_public.json
SAVE_ANSWER_PATH ?= data/output/search_results_and_answer/dataset_docs_public.json
ANSWER_PATH ?= data/datasets/AnsweredQuestions/dataset_docs_public.json


install:
	uv sync

index:
	uv run python -m src index $(CHUNK_SIZE)

search:
	uv run python -m src search "$(QUERY)" -k $(K)

search_dataset:
	uv run python -m src search_dataset -dataset_path "$(SEARCH_PATH)" -k $(K) -save_directory "$(SAVE_SEARCH_PATH)"

answer:
	uv run python -m src answer "$(QUERY)" -k $(K)

answer_dataset:
	uv run python -m src answer_dataset -student_search_results_path "$(SAVE_SEARCH_PATH)" -save_directory "$(SAVE_ANSWER_PATH)"

evaluate:
	uv run python -m src evaluate -student_search_results_path "$(SAVE_SEARCH_PATH)" -dataset_path "$(ANSWER_PATH)"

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

.PHONY: install index search search_dataset answer answer_dataset evaluate api run debug clean lint
