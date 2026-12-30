import json
from pathlib import Path

from tqdm import tqdm

import rag.BM25 as bm25
import rag.answer_generation as gen
import rag.indexing as idx
import rag.models as model
import rag.output_transformer as transfo


def find_token_frequencie_in_file(
    sources: list[model.MinimalSource],
) -> dict[str, int]:
    """
    Compute the document frequency of every token across the chunks.

    Each chunk counts as one document. A token is counted once per chunk,
    however many times it appears in it.

    Parameters
    ----------
    sources : list of model.MinimalSource
        Tokenized chunks, whose `token_freq` attribute is already filled.

    Returns
    -------
    dict of str to int
        Mapping from each token to the number of chunks containing it.
    """

    doc_frequency: dict[str, int] = {}

    for chunk in sources:
        unique_tokens_in_chunk = chunk.token_freq.keys()

        for token in unique_tokens_in_chunk:
            if token in doc_frequency:
                doc_frequency[token] += 1
            else:
                doc_frequency[token] = 1

    return doc_frequency


def create_all_search_results(
    all_qestions: list[model.UnansweredQuestion],
    sources: list[model.MinimalSource],
    doc_freq: dict[str, int],
    average_chunk_token_lenght: float,
    nb_sources: int,
) -> list[model.MinimalSearchResults]:
    """
    Retrieve the best-scoring chunks for each question using BM25.

    For each question, the chunks with a positive score are sorted by
    decreasing score, and the first `nb_sources` are kept.

    Parameters
    ----------
    all_qestions : list of model.UnansweredQuestion
        The questions to search for.
    sources : list of model.MinimalSource
        Tokenized chunks to search in.
    doc_freq : dict of str to int
        Mapping from each token to the number of chunks containing it.
    average_chunk_token_lenght : float
        Average number of tokens per chunk.
    nb_sources : int
        Maximum number of chunks to retrieve per question.

    Returns
    -------
    list of model.MinimalSearchResults
        One result per question, in the same order as `all_qestions`. A
        result can contain fewer than `nb_sources` chunks, or none.
    """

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


def create_Student_search_results(
    search_result: list[model.MinimalSearchResults], nb_sources: int
) -> model.StudentSearchResults:
    """
    Wrap search results in a `StudentSearchResults` object.

    Parameters
    ----------
    search_result : list of model.MinimalSearchResults
        The results, one entry per question.
    nb_sources : int
        Number of sources requested per question, stored as `k`.

    Returns
    -------
    model.StudentSearchResults
        The object containing the results and `k`.
    """

    return model.StudentSearchResults(
        search_results=search_result, k=nb_sources
    )


def search_pipeline(
    query: list[model.UnansweredQuestion],
    k: int,
    save_path: str = "",
    name_file: str = "",
) -> model.StudentSearchResults | None:
    """
    Retrieve the top chunks for a list of questions.

    The chunks are loaded from ``data/processed/chunks.json``, tokenized,
    then ranked with BM25 for each question. The results are saved only if
    `save_path` is not empty.

    Parameters
    ----------
    query : list of model.UnansweredQuestion
        The questions to search for.
    k : int
        Maximum number of chunks to retrieve per question.
    save_path : str, optional
        Path of the JSON file for the results. Default is an empty string,
        which disables saving.

    Returns
    -------
    model.StudentSearchResults or None
        The search results, or None if a `FileNotFoundError` or
        `PermissionError` occurs. The error is printed.

    Raises
    ------
    ZeroDivisionError
        If the chunk file contains an empty array.
    json.JSONDecodeError
        If the chunk file is not valid JSON.
    """

    sources: list[model.MinimalSource] = []

    try:
        with open("data/processed/chunks.json", "r") as f:
            sources = idx.create_sources(f.read())

        idx.chunk_tokenization(sources)
        doc_freq = find_token_frequencie_in_file(sources)

        average_chunk_token_lenght: float = sum(
            [source.token_len for source in sources]
        ) / len(sources)

        search_results: list[model.MinimalSearchResults] = (
            create_all_search_results(
                query,
                sources,
                doc_freq,
                average_chunk_token_lenght,
                k,
            )
        )

        student_results: model.StudentSearchResults = (
            create_Student_search_results(search_results, k)
        )

        if save_path and name_file:
            final_save_path: str = save_path + "/" + name_file
            transfo.search_results_to_json(student_results, final_save_path)
        else:
            print(
                student_results.model_dump_json(
                    indent=4,
                    exclude={
                        "search_results": {
                            "__all__": {
                                "retrieved_sources": {
                                    "__all__": {
                                        "name",
                                        "part",
                                        "token_freq",
                                        "token_len",
                                    }
                                }
                            }
                        }
                    },
                )
            )

        return student_results

    except FileNotFoundError as e:
        print(e)
        print(
            "Use the index 'make index <CHUNK_SIZE=x>' "
            "command to create this file."
        )
        return None
    except PermissionError as e:
        print(e)
        return None


def answer_pipeline(
    query: list[model.UnansweredQuestion], k: int, is_api: bool = False
) -> None | str:
    """
    Retrieve sources and generate an answer for the first question.

    The search pipeline is run on all the questions, but an answer is
    generated only for the first one. The result is printed as JSON.

    Parameters
    ----------
    query : list of model.UnansweredQuestion
        The questions. Only the first one is answered.
    k : int
        Maximum number of chunks to retrieve.
    is_api : bool, optional
        If True, the answer is also returned. Default is False.

    Returns
    -------
    str or None
        The generated answer if `is_api` is True and the search succeeds,
        otherwise None.
    """

    results: model.StudentSearchResults | None = search_pipeline(query, k)
    answer_list: list[model.MinimalAnswer] = []

    if results:
        answer: str = gen.generate_answer(query[0], results, None)
        answer_list.append(
            model.MinimalAnswer(
                question_id=results.search_results[0].question_id,
                question=results.search_results[0].question,
                retrieved_sources=results.search_results[0].retrieved_sources,
                answer=answer,
            )
        )

        results_answer: model.StudentSearchResultsAndAnswer = (
            model.StudentSearchResultsAndAnswer(
                search_results=answer_list, k=k
            )
        )
        print(
            results_answer.model_dump_json(
                indent=4,
                exclude={
                    "search_results": {
                        "__all__": {
                            "retrieved_sources": {
                                "__all__": {
                                    "name",
                                    "part",
                                    "token_freq",
                                    "token_len",
                                }
                            }
                        }
                    }
                },
            )
        )

        if is_api:
            return answer
    return None


def data_answer_pipeline(
    student_search_results_path: Path, save_directory: str
) -> None:
    """
    Generate an answer for every question of a search results file.

    For each question, the context is built by concatenating the texts of
    its retrieved sources. The questions, sources and answers are then
    saved to a JSON file. A progress bar is displayed.

    Parameters
    ----------
    student_search_results_path : str
        Path to a JSON search results file, with the keys
        ``"search_results"`` and ``"k"``.
    save_directory : str
        Despite its name, the path of the output file, not of a directory.

    Notes
    -----
    `json.JSONDecodeError`, `PermissionError` and `FileNotFoundError` are
    caught and printed instead of being raised.
    """

    search_results: dict
    answer_list: list[model.MinimalAnswer] = []

    try:
        with open(student_search_results_path, "r") as file:
            search_results = json.load(file)

        iterator = tqdm(
            search_results["search_results"], desc="Answering question..."
        )

        for result in iterator:
            sources: str = ""

            for source in result["retrieved_sources"]:
                sources += source["text"]

            answer: str = gen.generate_answer(
                result["question"], None, sources
            )
            answer_list.append(
                model.MinimalAnswer(
                    question_id=result["question_id"],
                    question=result["question"],
                    retrieved_sources=result["retrieved_sources"],
                    answer=answer,
                )
            )

        results_answer: model.StudentSearchResultsAndAnswer = (
            model.StudentSearchResultsAndAnswer(
                search_results=answer_list, k=search_results["k"]
            )
        )

        final_save_path: str = (
            save_directory + "/" + student_search_results_path.name
        )
        transfo.search_results_to_json(results_answer, final_save_path)

    except json.JSONDecodeError as e:
        print(
            f"{student_search_results_path} is not in a"
            f" correct json syntax!: {e}"
        )
    except PermissionError as e:
        print(e)
    except FileNotFoundError as e:
        print(e)
    except IsADirectoryError as e:
        print(e)
