# from rag.models import (
#     MinimalSearchResults,
#     MinimalSource,
#     StudentSearchResults,
#     UnansweredQuestion,
# )
#
#
# def create_Student_search_results(
#     search_result: list[MinimalSearchResults], nb_sources: int
# ) -> StudentSearchResults:
#     import rag.models as model
#
#     return model.StudentSearchResults(
#         search_results=search_result, k=nb_sources
#     )
#
#
# def create_all_search_results(
#     all_qestions: list[UnansweredQuestion],
#     sources: list[MinimalSource],
#     doc_freq: dict[str, int],
#     average_chunk_token_lenght: float,
#     nb_sources: int,
# ) -> list[MinimalSearchResults]:
#     import rag.BM25 as bm25
#     import rag.indexing as idx
#
#     # import rag.models as model
#
#     search_results: list[MinimalSearchResults] = []
#
#     for question in all_qestions:
#         question_tokens: list[str] = idx.chunk_question(question.question)
#
#         score_chunks: list[tuple[float, MinimalSource]] = (
#             bm25.apply_bm25_on_all_sources(
#                 sources,
#                 doc_freq,
#                 question_tokens,
#                 len(sources),
#                 average_chunk_token_lenght,
#             )
#         )
#         score_chunks.sort(key=lambda pair: pair[0], reverse=True)
#         top_chunks: list[MinimalSource] = [
#             chunk for _, chunk in score_chunks[:nb_sources]
#         ]
#
#         search_results.append(
#             MinimalSearchResults(
#                 question_id=question.question_id,
#                 question=question.question,
#                 retrieved_sources=top_chunks,
#             )
#         )
#
#     return search_results
