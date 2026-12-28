*This project has been created as part of the 42 curriculum by mgerard.*
 
# RAG against the machine
 
## Summary
 
- [Description](#description)
- [Instructions](#instructions)
- [System architecture](#system-architecture)
- [Chunking strategy](#chunking-strategy)
- [Retrieval method](#retrieval-method)
- [Performance analysis](#performance-analysis)
- [Design decisions](#design-decisions)
- [Challenges faced](#challenges-faced)
- [Example usage](#example-usage)
- [Known limitations](#known-limitations)
- [Resources](#resources)
 
## Description
 
This project is a Retrieval-Augmented Generation (RAG) system written in Python. Its goal is to answer questions about a codebase and its documentation (the vLLM repository).
 
A language model alone does not know the precise content of a given repository. The system therefore first searches the repository for relevant passages, then asks the model to answer using only those passages. It works in four steps:
 
1. **Indexing:** split the Python and Markdown files into chunks.
2. **Retrieval:** rank the chunks against a question with BM25.
3. **Generation:** give the best chunks to `Qwen/Qwen3-0.6B` to produce an answer.
4. **Evaluation:** measure with recall@k whether the expected sources were retrieved.
 
It can be used through `make`, a command-line interface or a small web API.
 
## Instructions
 
### Requirements
 
- Python, [uv](https://docs.astral.sh/uv/) and `make`
- The files to index, placed in the `data/` directory
 
### Installation
 
```bash
make install
mkdir -p data/processed data/output/search_results data/output/search_results_and_answer
```
 
The Makefile stores the uv cache, the virtual environment and the Hugging Face models in `/sgoinfre/students/$USER/rag_cache`, to save space in the home directory. Outside the 42 computers, choose another location:
 
```bash
make install RAG_WORK_DIR=$HOME/.cache/rag
```
 
Pass the same value to the following `make` commands. The model is downloaded the first time an answer is generated.
 
### Quick start
 
```bash
make index
make search QUERY="How do I configure the server?"
make answer QUERY="How do I configure the server?"
```
 
### Makefile rules
 
| Rule | Purpose |
|---|---|
| `install` | Install the dependencies with `uv sync` |
| `index` | Chunk the files and write `data/processed/chunks.json` |
| `search` | Retrieve the sources for `QUERY` |
| `answer` | Answer `QUERY` |
| `search_dataset` | Retrieve the sources for every question of a dataset |
| `answer_dataset` | Generate answers from the saved search results |
| `evaluate` | Compute recall@1, @3, @5 and @10 |
| `api` | Start the web API on port 8000, with auto-reload |
| `run` | Clear the terminal and run the CLI without a command |
| `debug` | Run the program with `pdb` |
| `clean` | Remove Python, mypy and pytest caches |
| `lint` | Run `flake8` and `mypy` (`flake8` errors do not stop the rule) |
 
### Variables
 
Any variable can be overridden on the command line.
 
| Variable | Default |
|---|---|
| `CHUNK_SIZE` | `2000` |
| `K` | `5` |
| `QUERY` | `What is the size of belgium?` |
| `SEARCH_PATH` | `data/datasets/UnansweredQuestions/dataset_docs_public.json` |
| `ANSWER_PATH` | `data/datasets/AnsweredQuestions/dataset_docs_public.json` |
| `SAVE_SEARCH_PATH` | `data/output/search_results/dataset_docs_public.json` |
| `SAVE_ANSWER_PATH` | `data/output/search_results_and_answer/dataset_docs_public.json` |
 
### Using the CLI directly
 
Each rule calls `uv run python -m src <command>`. The environment variables set by the Makefile do not apply to commands typed by hand, which then use uv's default locations.
 
## System architecture
 
```mermaid
flowchart LR
    subgraph Indexing
        A[".py and .md files"] --> B[Chunking] --> C[("chunks.json")]
    end
    subgraph Answering
        Q([Question]) --> R["BM25 retrieval"]
        C --> R
        R --> K[Top-k chunks] --> L["Qwen3-0.6B"] --> O([Answer])
    end
```
 
- **Indexing** finds the files, chunks them and saves the chunks as JSON.
- **Retrieval** loads and tokenizes the chunks, computes document frequencies and ranks the chunks for each question.
- **Generation** concatenates the retrieved texts into a prompt for the model.
- **Evaluation** compares the retrieved sources with a reference dataset.
- **Interfaces:** the `RagCli` class (CLI) and a FastAPI application with `GET /`, `POST /ask` and `GET /ping`.
 
## Chunking strategy
 
Each chunk keeps its file path and character positions, which are used for evaluation. The maximum chunk size is 2000 characters by default.
 
### Python
 
![Python chunking animation](assets/chunking_python.gif)
 
- Files are parsed with `ast`, and each top-level function or class becomes a chunk.
- A definition longer than the maximum size is split into chunks with 200 characters of overlap.
- Module-level code outside functions and classes is not indexed.
 
### Markdown
 
![Markdown chunking animation](assets/chunking_markdown.gif)
 
- Files are split at headings.
- A section longer than the maximum size is split into chunks with 150 characters of overlap.
 
## Retrieval method
 
### Tokenization
 
Accents are removed, then words are extracted. Each word is kept in lowercase and also split on underscores, camel case and letter-digit boundaries. Stems are added with a `~` prefix, so exact matches and stem matches both count. Stopwords are removed from the chunks but kept in the question.
 
### Ranking
 
Chunks are ranked with BM25, using `k1 = 1.1` and `b = 0.70`:
 
```
IDF(t) = log(1 + (N - n_t + 0.5) / (n_t + 0.5))
score  = sum over t of IDF(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len / avg_len))
```
 
**IDF (Inverse Document Frequency)** measures how informative a term is. A term found in almost every chunk, such as `self`, says little about which chunk is relevant, so it gets a low weight. A term found in only a few chunks, such as a specific function name, gets a high weight. Here, each chunk counts as one document.
 
The score of a chunk also depends on **TF (Term Frequency)**, the number of times a term appears in it. Repetitions add less and less (controlled by `k1`), and long chunks are penalized (controlled by `b`).
 
| Symbol | Meaning |
|---|---|
| `t` | A term of the question |
| `N` | Total number of chunks |
| `n_t` | Number of chunks containing `t` |
| `tf` | Number of occurrences of `t` in the chunk |
| `len` | Number of tokens in the chunk |
| `avg_len` | Average number of tokens per chunk |
 
Chunks with a score of zero are discarded, and the `k` best ones are returned.
 
## Performance analysis
 
A retrieved source counts as correct if it comes from the expected file and its Intersection over Union with the expected interval is at least 0.05. Only the first expected source of each question is considered.
 
| Documentation dataset | Recall score |
|---|---|
| Public | 0.85 |
| Private | 0.80 (target: 80%) |
 
These results were obtained by tuning `k1` and `b`.
 
Current performance costs:
 
- Chunks are tokenized again at every search.
- The model is reloaded for every generated answer.
 
## Design decisions
 
- **BM25:** a lexical method that needs no training and works well with exact identifiers.
- **Structure-aware chunking:** functions, classes and sections stay together when they fit in one chunk.
- **Identifier splitting:** lets a question using plain words match names written in camel case or snake case.
- **Pydantic models:** validate the data exchanged between the steps.
- **Small model:** `Qwen3-0.6B`, with answers limited to 100 new tokens.
 
## Challenges faced
 
- **Reaching the recall target:** solved by tuning the BM25 parameters `k1` and `b`.
- **Matching code identifiers with natural language:** handled by splitting identifiers and adding stems.
- **Long definitions and sections:** handled by splitting them with an overlap.
 
## Example usage
 
### Full evaluation on a dataset
 
```bash
make index
make search_dataset K=10
make evaluate
make answer_dataset
```
 
Use `K=10` to get all four scores: with fewer retrieved sources, recall@10 (and recall@5 below 5) is not computed.
 
To use another dataset, override the paths:
 
```bash
make search_dataset K=10 SEARCH_PATH=<questions.json> SAVE_SEARCH_PATH=<results.json>
make evaluate SAVE_SEARCH_PATH=<results.json> ANSWER_PATH=<answered.json>
```
 
### Search results format
 
```json
{
    "search_results": [
        {
            "question_id": "<id>",
            "question": "<question>",
            "retrieved_sources": [
                {
                    "file_path": "data/<file>",
                    "first_character_index": 0,
                    "last_character_index": 1200,
                    "text": "<chunk text>"
                }
            ]
        }
    ],
    "k": 10
}
```
 
`answer_dataset` produces the same structure, with an `answer` field for each question.
 
### Web API
 
```bash
make api
```
 
| Route | Purpose |
|---|---|
| `GET /` | Home page |
| `POST /ask` | Answer a question, using 5 sources |
| `GET /ping` | Return `{"status": "ok"}` |
 
```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I configure the server?"}'
```
 
The response contains `question_id`, `question` and `answer`.
 
## Known limitations
 
- Module-level code outside functions and classes is not indexed.
- Chunks are tokenized again at every search, and the model is reloaded for every answer.
- Only the first expected source of a question is used by the evaluation.
- Retrieval is lexical: a passage that uses different words from the question may be missed.
 
## Resources
 
- [Okapi BM25](https://en.wikipedia.org/wiki/Okapi_BM25)
- [Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/)
- [Retrieval-Augmented Generation paper](https://arxiv.org/abs/2005.11401)
- [Python `ast` documentation](https://docs.python.org/3/library/ast.html)
- [Qwen3-0.6B model card](https://huggingface.co/Qwen/Qwen3-0.6B)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [Python Fire](https://github.com/google/python-fire)
 
### Use of AI
 
AI (Claude) was used to:
 
- write the NumPy-style docstrings of the functions and classes, and point out possible bugs while doing so;
- draft this README from the project code.
