import Stemmer
from collections import Counter
import re
import unicodedata

from tqdm import tqdm

from rag.models import MinimalSource

_STEMMER = Stemmer.Stemmer("english")

STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "he",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "she",
        "that",
        "the",
        "their",
        "them",
        "they",
        "this",
        "to",
        "was",
        "were",
        "will",
        "with",
        "how",
        "what",
        "which",
        "when",
        "where",
        "why",
        "does",
        "do",
        "can",
        "i",
    }
)

_COMBINING_MARKS_RE = re.compile(r"[\u0300-\u036f]")


def _strip_accents(text: str) -> str:
    """
    Remove accents from a text.

    The text is decomposed using NFKD normalization, then every match of
    `_COMBINING_MARKS_RE` is removed. NFKD also replaces compatibility
    characters, such as ligatures, with their simpler equivalents. The
    result is not recomposed.

    Parameters
    ----------
    text : str
        The text to process.

    Returns
    -------
    str
        The normalized text without the matched combining marks.
    """

    normalized = unicodedata.normalize("NFKD", text)
    return _COMBINING_MARKS_RE.sub("", normalized)


def find_words(chunk: str) -> list[str]:
    """
    Extract the words of a text after removing accents.

    A word is a maximal run of letters, digits and underscores. Runs that
    contain no letter or digit, such as ``"__"``, are discarded. The case
    is preserved.

    Parameters
    ----------
    chunk : str
        The text to split into words.

    Returns
    -------
    list of str
        The words, in order of appearance, including duplicates.
    """

    words: list[str] = []
    new_word: list[str] = []

    for c in _strip_accents(chunk):
        if c.isalpha() or c.isdigit() or c == "_":
            new_word.append(c)
        elif new_word:
            candidate = "".join(new_word)
            if any(ch.isalnum() for ch in candidate):
                words.append(candidate)
            new_word.clear()

    if new_word:
        candidate = "".join(new_word)
        if any(ch.isalnum() for ch in candidate):
            words.append(candidate)

    return words


def _split_segment(segment: str) -> list[str]:
    """
    Split an identifier segment into lowercase parts.

    A split occurs at a lowercase to uppercase transition, before the last
    capital of an acronym followed by a lowercase letter, and between
    letters and digits. For example, ``"parseHTTPResponse2"`` gives
    ``["parse", "http", "response", "2"]``.

    Parameters
    ----------
    segment : str
        The segment to split.

    Returns
    -------
    list of str
        The lowercase parts, in order. The list is empty if `segment` is
        empty.
    """

    if not segment:
        return []

    parts: list[str] = []
    current: list[str] = [segment[0]]
    length = len(segment)

    for i in range(1, length):
        prev = segment[i - 1]
        curr = segment[i]
        next_char = segment[i + 1] if i + 1 < length else ""

        lower_to_upper = prev.islower() and curr.isupper()

        acronym_to_word = (
            prev.isupper()
            and curr.isupper()
            and bool(next_char)
            and next_char.islower()
        )

        letter_digit_switch = prev.isalpha() != curr.isalpha() and (
            prev.isdigit() or curr.isdigit()
        )

        if lower_to_upper or acronym_to_word or letter_digit_switch:
            parts.append("".join(current).lower())
            current = [curr]
        else:
            current.append(curr)

    parts.append("".join(current).lower())
    return parts


def _normalize_tokens(
    words: list[str], *, filter_stopwords: bool
) -> list[str]:
    """
    Turn words into normalized tokens, including their parts and stems.

    For each word, the candidates are the whole word in lowercase and the
    distinct parts obtained by splitting it on underscores, case changes
    and letter-digit boundaries. Single characters other than digits are
    discarded. Each remaining candidate produces two tokens: the candidate
    itself, then its stem prefixed with ``"~"``.

    Parameters
    ----------
    words : list of str
        The words to normalize.
    filter_stopwords : bool
        If True, candidates found in `STOPWORDS` are discarded.

    Returns
    -------
    list of str
        The tokens, in order of processing. Duplicates across words are
        kept.
    """

    tokens: list[str] = []

    for word in words:
        if not word:
            continue

        candidates: list[str] = []
        full_lower = word.lower()
        candidates.append(full_lower)

        seen_for_word = {full_lower}

        for segment in word.split("_"):
            if not segment:
                continue

            for part in _split_segment(segment):
                if part and part not in seen_for_word:
                    seen_for_word.add(part)
                    candidates.append(part)

        for tok in candidates:
            if len(tok) <= 1 and not tok.isdigit():
                continue
            if filter_stopwords and tok in STOPWORDS:
                continue
            tokens.append(tok)
            stem = _STEMMER.stemWord(tok)
            if stem != tok:
                tokens.append(f"~{stem}")
            else:
                tokens.append(f"~{tok}")
    return tokens


def cut_camel(words: list[str]) -> list[str]:
    """
    Normalize words into tokens, with stopword filtering.

    This calls `_normalize_tokens` with `filter_stopwords` set to True, so
    words are split on more than camel case, and stems are added.

    Parameters
    ----------
    words : list of str
        The words to normalize.

    Returns
    -------
    list of str
        The resulting tokens, including the stems prefixed with ``"~"``.
    """

    return _normalize_tokens(words, filter_stopwords=True)


def chunk_tokenization(sources: list[MinimalSource]) -> None:
    """
    Compute the token frequencies and token count of each chunk.

    The chunks are modified in place: their `token_freq` and `token_len`
    attributes are set. Stopwords are filtered out. The token count
    includes the word parts and stems added during normalization. A
    progress bar is displayed.

    Parameters
    ----------
    sources : list of MinimalSource
        The chunks to tokenize.
    """

    iterator = tqdm(sources, desc="Chunk tokenization...")

    for chunk in iterator:
        tokens: list[str] = _normalize_tokens(
            find_words(chunk.text), filter_stopwords=True
        )
        chunk.token_freq = Counter(tokens)
        chunk.token_len = len(tokens)


def chunk_question(question: str) -> list[str]:
    """
    Tokenize a question for retrieval.

    Accents are removed and the words are normalized into tokens, including
    their parts and stems. Unlike in `chunk_tokenization`, stopwords are
    kept.

    Parameters
    ----------
    question : str
        The question to tokenize.

    Returns
    -------
    list of str
        The tokens of the question, possibly with duplicates.
    """

    return _normalize_tokens(find_words(question), filter_stopwords=False)
