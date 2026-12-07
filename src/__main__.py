from pathlib import Path

import rag

import rag.BM25 as bm25
import rag.indexing as idx
import rag.models as model
import rag.parsing as pars
import verification as valid


def create_all_search_results(
    all_qestions: list[model.UnansweredQuestion],
    sources: list[model.MinimalSource],
    doc_freq: dict[str, int],
    average_chunk_token_lenght: float,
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
            chunk for _, chunk in score_chunks[:5]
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


if __name__ == "__main__":
    question_file: Path = Path("questions.json")
    all_questions: list[model.UnansweredQuestion] = pars.define_questions(
        question_file
    )

    json_path: Path = Path("chunks.json")
    json_path.unlink(True)
    json_path = Path("chunks.json")

    rag.hello_print("bonjour j existe!")
    py_files: list[Path] = []
    md_files: list[Path] = []

    py_files, md_files = idx.find_files("data")

    idx.create_json_file(
        idx.chunk_py(py_files), idx.chunk_md(md_files), json_path
    )

    with open("chunks.json", "r") as f:
        valid.check_size(f.read(), 2000)

    sources: list[model.MinimalSource]

    with open("chunks.json", "r") as f:
        sources = idx.create_sources(f.read())

    idx.chunk_tokenization(sources)
    doc_freq = find_token_frequencie_in_file(sources)

    average_chunk_token_lenght: float = sum(
        [source.token_len for source in sources]
    ) / len(sources)

    # question_tokens: list[str] = idx.chunk_question(all_questions[0].question)
    #
    # score_chunks: list[tuple[float, model.MinimalSource]] = (
    #     bm25.apply_bm25_on_all_sources(
    #         sources,
    #         doc_freq,
    #         question_tokens,
    #         len(sources),
    #         average_chunk_token_lenght,
    #     )
    # )
    #
    # score_chunks.sort(key=lambda pair: pair[0], reverse=True)
    # top_chunks: list[model.MinimalSource] = [
    #     chunk for _, chunk in score_chunks[:5]
    # ]
    #
    # result: model.MinimalSearchResults = model.MinimalSearchResults(
    #     question_id=all_questions[0].question_id,
    #     question=all_questions[0].question,
    #     retrieved_sources=top_chunks,
    # )

    search_results: list[model.MinimalSearchResults] = (
        create_all_search_results(
            all_questions, sources, doc_freq, average_chunk_token_lenght
        )
    )

    print(search_results[0].question)
    print(search_results[0].retrieved_sources[0].file_path)
