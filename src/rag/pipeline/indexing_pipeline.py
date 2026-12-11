from pathlib import Path

import rag.BM25 as bm25
import rag.indexing as idx
import rag.models as model


def create_Student_search_results(
    search_result: list[model.MinimalSearchResults], nb_sources: int
) -> model.StudentSearchResults:
    return model.StudentSearchResults(
        search_results=search_result, k=nb_sources
    )


def create_all_search_results(
    all_qestions: list[model.UnansweredQuestion],
    sources: list[model.MinimalSource],
    doc_freq: dict[str, int],
    average_chunk_token_lenght: float,
    nb_sources: int,
) -> list[model.MinimalSearchResults]:
    search_results: list[model.MinimalSearchResults] = []

    for question in all_qestions:
        question_tokens: list[str] = idx.chunk_question(question.question)

        score_chunks: list[tuple[float, model.MinimalSource]] = (
            bm25.apply_bm25_on_all_sources(
                sources,
                doc_freq,
                question_tokens,
                len(sources),
                average_chunk_token_lenght,
            )
        )
        score_chunks.sort(key=lambda pair: pair[0], reverse=True)
        top_chunks: list[model.MinimalSource] = [
            chunk for _, chunk in score_chunks[:nb_sources]
        ]

        search_results.append(
            model.MinimalSearchResults(
                question_id=question.question_id,
                question=question.question,
                retrieved_sources=top_chunks,
            )
        )

    return search_results


def find_token_frequencie_in_file(
    sources: list[model.MinimalSource],
) -> dict[str, int]:
    doc_frequency: dict[str, int] = {}

    for chunk in sources:
        unique_tokens_in_chunk = chunk.token_freq.keys()

        for token in unique_tokens_in_chunk:
            if token in doc_frequency:
                doc_frequency[token] += 1
            else:
                doc_frequency[token] = 1

    return doc_frequency


def indexing_pipeline(max_chunk_size: int) -> None:
    json_path: Path = Path("chunks.json")
    json_path.unlink(True)
    json_path = Path("chunks.json")

    py_files: list[Path] = []
    md_files: list[Path] = []

    py_files, md_files = idx.find_files("data")

    idx.create_json_file(
        idx.chunk_py(py_files, max_chunk_size),
        idx.chunk_md(md_files, max_chunk_size),
        json_path,
    )

    # NOTE: faut ajouter la tokenization des chunk ici pas simple...


def search_pipeline(query: str, k: int) -> None:
    sources: list[model.MinimalSource]

    with open("chunks.json", "r") as f:
        sources = idx.create_sources(f.read())

    idx.chunk_tokenization(sources)
    doc_freq = find_token_frequencie_in_file(sources)

    average_chunk_token_lenght: float = sum(
        [source.token_len for source in sources]
    ) / len(sources)

    all_questions: list[model.UnansweredQuestion] = model.UnansweredQuestion(
        question=query
    )

    search_results: list[model.MinimalSearchResults] = (
        create_all_search_results(
            all_questions, sources, doc_freq, average_chunk_token_lenght, k
        )
    )

    student_results: model.StudentSearchResults = (
        create_Student_search_results(search_results, k)
    )
