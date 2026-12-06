from collections import Counter

from tqdm import tqdm

from rag.models import MinimalSource


def find_words(chunk: str) -> list[str]:
    words: list[str] = []
    new_word: list[str] = []

    for c in chunk:
        if c.isalpha() or c.isdigit() or c == "_":
            new_word.append(c)
        elif new_word:
            words.append("".join(new_word))
            new_word.clear()

    if new_word:
        words.append("".join(new_word))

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


def cut_camel(words: list[str]) -> list[str]:
    tokens: list[str] = []

    for word in words:
        if not word:
            continue

        full_lower = word.lower()
        tokens.append(full_lower)

        seen_for_word = {full_lower}

        for segment in word.split("_"):
            if not segment:
                continue

            for part in _split_segment(segment):
                if part and part not in seen_for_word:
                    seen_for_word.add(part)
                    tokens.append(part)

    return tokens


def chunk_tokenization(sources: list[MinimalSource]) -> None:
    iterator = tqdm(sources, desc="Chunk tokenization...")

    for chunk in iterator:
        tokens: list[str] = cut_camel(find_words(chunk.text))
        chunk.token_freq = Counter(tokens)
        chunk.token_len = len(tokens)


def chunk_question(question: str) -> list[str]:
    return cut_camel(find_words(question))
