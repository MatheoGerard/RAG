import json
from tqdm import tqdm

import rag.BM25 as bm25
import rag.answer_generation as gen
import rag.indexing as idx
import rag.models as model
from rag.models.models import MinimalAnswer
import rag.output_transformer as transfo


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


def create_Student_search_results(
    search_result: list[model.MinimalSearchResults], nb_sources: int
) -> model.StudentSearchResults:
    return model.StudentSearchResults(search_results=search_result, k=nb_sources)


def search_pipeline(
    query: list[model.UnansweredQuestion], k: int, is_save: bool = False
) -> model.StudentSearchResults | None:
    sources: list[model.MinimalSource] = []

    try:
        with open("chunks.json", "r") as f:
            sources = idx.create_sources(f.read())

        idx.chunk_tokenization(sources)
        doc_freq = find_token_frequencie_in_file(sources)

        average_chunk_token_lenght: float = sum(
            [source.token_len for source in sources]
        ) / len(sources)

        # all_questions: list[model.UnansweredQuestion] = []
        #
        # for q in query:
        #     all_questions.append(model.UnansweredQuestion(question=q))

        search_results: list[model.MinimalSearchResults] = create_all_search_results(
            query,
            sources,
            doc_freq,
            average_chunk_token_lenght,
            k,
        )

        student_results: model.StudentSearchResults = create_Student_search_results(
            search_results, k
        )

        if is_save:
            transfo.search_results_to_json(
                student_results,
                "data/output/search_results/UnansweredQuestions/dataset_docs_public.json",
            )
        # else:
        #     print(
        #         student_results.model_dump_json(
        #             indent=4,
        #             exclude={
        #                 "search_results": {
        #                     "__all__": {
        #                         "retrieved_sources": {
        #                             "__all__": {
        #                                 "name",
        #                                 "part",
        #                                 "token_freq",
        #                                 "token_len",
        #                             }
        #                         }
        #                     }
        #                 }
        #             },
        #         )
        #     )

        return student_results

    except FileNotFoundError as e:
        print(e)
        return None


def answer_pipeline(
    query: list[model.UnansweredQuestion], k: int, is_api: bool = False
) -> None | str:
    results: model.StudentSearchResults | None = search_pipeline(query, k)
    answer_list: list[MinimalAnswer] = []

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
            model.StudentSearchResultsAndAnswer(search_results=answer_list, k=k)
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


def data_answer_pipeline(student_search_results_path: str, save_directory: str) -> None:
    search_results: dict
    answer_list: list[MinimalAnswer] = []

    with open(student_search_results_path, "r") as file:
        search_results = json.load(file)

    iterator = tqdm(search_results["search_results"], desc="Answering question...")

    for result in iterator:
        sources: str = ""

        for source in result["retrieved_sources"]:
            sources += source["text"]

        answer: str = gen.generate_answer(result["question"], None, sources)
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

    transfo.search_results_to_json(
        results_answer,
        "data/output/search_results_and_answer/output_json.json",
    )
