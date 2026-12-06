import math

from tqdm import tqdm

from rag.models import MinimalSource


def compute_idf(rarity: int, nb_docs: int) -> float:
    return math.log(1 + ((nb_docs - rarity + 0.5) / (rarity + 0.5)))


def compute_token_score(
    term_freq: int,
    rarity: int,
    nb_docs: int,
    average_len_docs: float,
    doc_len: int,
    k1: float,
    b: float,
) -> float:
    return compute_idf(rarity, nb_docs) * (
        (term_freq * (k1 + 1.0))
        / (term_freq + k1 * (1.0 - b + b * (doc_len / average_len_docs)))
    )


def compute_bm25_score(
    chunk: MinimalSource,
    doc_freq: dict[str, int],
    question_token: list[str],
    nb_docs: int,
    average_len_docs: float,
    k1: float = 1.5,
    b: float = 0.5,
) -> float:
    total_score: float = 0.0

    for token in dict.fromkeys(question_token):
        term_freq: int = chunk.token_freq.get(token, 0)
        if term_freq <= 0:
            continue

        rarity: int = doc_freq.get(token, 0)
        total_score += compute_token_score(
            term_freq=term_freq,
            rarity=rarity,
            nb_docs=nb_docs,
            average_len_docs=average_len_docs,
            doc_len=chunk.token_len,
            k1=k1,
            b=b,
        )

    return total_score


def apply_bm25_on_all_sources(
    sources: list[MinimalSource],
    doc_freq: dict[str, int],
    question_token: list[str],
    nb_docs: int,
    average_len_docs: float,
) -> list[tuple[float, MinimalSource]]:
    scored_chunks: list[tuple[float, MinimalSource]] = []

    iterator = tqdm(sources, desc="Apply BM25 on all sources chunk...")

    for chunk in iterator:
        score: float = compute_bm25_score(
            chunk, doc_freq, question_token, nb_docs, average_len_docs
        )
        if score > 0.0:
            scored_chunks.append((score, chunk))

    return scored_chunks
