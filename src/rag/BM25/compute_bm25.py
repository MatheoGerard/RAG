import math

from rag.models import MinimalSource


def compute_idf(rarity: int, nb_docs: int) -> float:
    """
    Compute the inverse document frequency (IDF) of a term, as used in BM25.

    Parameters
    ----------
    rarity : int
        Number of documents containing the term (document frequency).
    nb_docs : int
        Total number of documents in the corpus.

    Returns
    -------
    float
        The IDF score, computed as
        ``log(1 + (nb_docs - rarity + 0.5) / (rarity + 0.5))``.
        The rarer the term, the higher the score.
    """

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
    """
    Compute the BM25 score of a single term for a given document.

    Parameters
    ----------
    term_freq : int
        Number of occurrences of the term in the document.
    rarity : int
        Number of documents containing the term (document frequency).
    nb_docs : int
        Total number of documents in the corpus.
    average_len_docs : float
        Average document length in the corpus.
    doc_len : int
        Length of the document being scored.
    k1 : float
        Term frequency saturation parameter.
    b : float
        Document length normalization parameter, typically between 0
        (no normalization) and 1 (full normalization).

    Returns
    -------
    float
        The contribution of the term to the document's BM25 score.
    """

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
    k1: float = 1.1,
    b: float = 0.70,
) -> float:
    """
    Compute the BM25 score of a chunk for a tokenized question.

    Each distinct question token is counted only once, and tokens that do
    not appear in the chunk are skipped.

    Parameters
    ----------
    chunk : MinimalSource
        The chunk to score. Its `token_freq` and `token_len` attributes
        are used.
    doc_freq : dict of str to int
        Mapping from each token to the number of documents containing it.
    question_token : list of str
        Tokens of the question.
    nb_docs : int
        Total number of documents in the corpus.
    average_len_docs : float
        Average document length in the corpus.
    k1 : float, optional
        Term frequency saturation parameter. Default is 1.1.
    b : float, optional
        Document length normalization parameter. Default is 0.70.

    Returns
    -------
    float
        The sum of the BM25 scores of the matching tokens, or 0.0 if no
        token matches.
    """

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
    """
    Score every chunk against a tokenized question using BM25.

    Only chunks with a strictly positive score are kept. The default `k1`
    and `b` values of `compute_bm25_score` are used.

    Parameters
    ----------
    sources : list of MinimalSource
        The chunks to score.
    doc_freq : dict of str to int
        Mapping from each token to the number of documents containing it.
    question_token : list of str
        Tokens of the question.
    nb_docs : int
        Total number of documents in the corpus.
    average_len_docs : float
        Average document length in the corpus.

    Returns
    -------
    list of tuple of (float, MinimalSource)
        The (score, chunk) pairs, in the same order as in `sources`. The
        list is not sorted by score.
    """

    scored_chunks: list[tuple[float, MinimalSource]] = []

    for chunk in sources:
        score: float = compute_bm25_score(
            chunk, doc_freq, question_token, nb_docs, average_len_docs
        )
        if score > 0.0:
            scored_chunks.append((score, chunk))

    return scored_chunks
