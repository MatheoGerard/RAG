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
    normalized = unicodedata.normalize("NFKD", text)
    return _COMBINING_MARKS_RE.sub("", normalized)


def find_words(chunk: str) -> list[str]:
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
            # tokens.append(_STEMMER.stemWord(tok))
            # tokens.append(tok)
            tokens.append(tok)
            stem = _STEMMER.stemWord(tok)
            if stem != tok:
                tokens.append(f"~{stem}")
            else:
                tokens.append(f"~{tok}")
    return tokens


def cut_camel(words: list[str]) -> list[str]:
    return _normalize_tokens(words, filter_stopwords=True)


def chunk_tokenization(sources: list[MinimalSource]) -> None:
    iterator = tqdm(sources, desc="Chunk tokenization...")

    for chunk in iterator:
        tokens: list[str] = _normalize_tokens(
            find_words(chunk.text), filter_stopwords=True
        )
        chunk.token_freq = Counter(tokens)
        chunk.token_len = len(tokens)


def chunk_question(question: str) -> list[str]:
    return _normalize_tokens(find_words(question), filter_stopwords=False)
