import ast


def build_line_starts(source: str) -> list[int]:
    """
    Compute the character offset at which each line of a text starts.

    Parameters
    ----------
    source : str
        The text to split into lines.

    Returns
    -------
    list of int
        The start offset of every line, followed by the total length of
        `source`. For an empty string, the list is ``[0]``.
    """

    line_starts: list[int] = [0]
    for line in source.splitlines(keepends=True):
        line_starts.append(line_starts[-1] + len(line))
    return line_starts


def create_ast_nodes(content: str) -> list[ast.AST]:
    """
    Extract the top-level function and class nodes from Python source code.

    Methods and nested definitions are not listed separately.

    Parameters
    ----------
    content : str
        The Python source code to parse.

    Returns
    -------
    list of ast.AST
        The `FunctionDef`, `AsyncFunctionDef` and `ClassDef` nodes, in
        source order. The list is empty if there is no such node or if
        parsing raises a `SyntaxError`.
    """

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return []

    nodes: list[ast.AST] = []
    for node in tree.body:
        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            nodes.append(node)
    return nodes


def slice_node(
    source: str,
    node: ast.AST,
    line_starts: list[int],
) -> dict[str, int | str] | None:
    """
    Extract the source segment corresponding to an AST node.

    Parameters
    ----------
    source : str
        The source code from which the node was parsed.
    node : ast.AST
        The node to extract.
    line_starts : list of int
        Start offset of each line of `source`, as returned by
        `build_line_starts`.

    Returns
    -------
    dict of str to (int or str), or None
        A dictionary with the keys ``"name"``, ``"start"``, ``"end"``
        (exclusive) and ``"text"``. None is returned if the node lacks
        position information or if the segment is empty.
    """

    lineno = getattr(node, "lineno", None)
    col_offset = getattr(node, "col_offset", None)
    end_lineno = getattr(node, "end_lineno", None)
    end_col_offset = getattr(node, "end_col_offset", None)

    if (
        lineno is None
        or col_offset is None
        or end_lineno is None
        or end_col_offset is None
    ):
        return None

    start = line_starts[lineno - 1] + col_offset
    end = line_starts[end_lineno - 1] + end_col_offset
    if end <= start:
        return None

    return {
        "name": getattr(node, "name", "<unknown>"),
        "start": start,
        "end": end,
        "text": source[start:end],
    }


def split_span(
    source: str,
    start: int,
    end: int,
    max_chunk_size: int = 2000,
    overlap: int = 200,
) -> list[tuple[int, int, str]]:
    """
    Split a span of a text into overlapping chunks.

    The overlap is limited to the range from 0 to half of
    `max_chunk_size`.

    Parameters
    ----------
    source : str
        The full text containing the span.
    start : int
        Start offset of the span in `source`.
    end : int
        End offset of the span (exclusive).
    max_chunk_size : int, optional
        Maximum number of characters per chunk. Default is 2000.
    overlap : int, optional
        Number of characters shared by consecutive chunks. Default is 200.

    Returns
    -------
    list of tuple of (int, int, str)
        The (start, end, text) triple of each chunk, with offsets relative
        to `source`. The list is empty if `max_chunk_size` is not positive
        or if `end` is not greater than `start`.
    """

    if max_chunk_size <= 0 or end <= start:
        return []

    safe_overlap = max(0, min(overlap, max_chunk_size // 2))
    slices: list[tuple[int, int, str]] = []
    cursor = start

    while cursor < end:
        chunk_end = min(cursor + max_chunk_size, end)
        slices.append((cursor, chunk_end, source[cursor:chunk_end]))

        if chunk_end >= end:
            break

        next_cursor = chunk_end - safe_overlap
        cursor = max(cursor + 1, next_cursor)

    return slices


def _is_markdown_heading(line: str) -> bool:
    """
    Check whether a line is a Markdown ATX heading.

    A heading starts with one to six ``#`` characters, followed by
    whitespace or by nothing. Any number of leading spaces is ignored.

    Parameters
    ----------
    line : str
        The line to check.

    Returns
    -------
    bool
        True if the line is a heading, False otherwise.
    """

    clean = line.lstrip(" ")

    if not clean.startswith("#"):
        return False

    title_lvl = len(clean) - len(clean.lstrip("#"))

    if title_lvl < 1 or title_lvl > 6:
        return False

    rest = clean[title_lvl:]

    if not rest:
        return True

    return rest[0].isspace()


def _split_markdown_span(
    source: str,
    start: int,
    end: int,
    max_chunk_size: int = 2000,
    overlap: int = 150,
) -> list[tuple[int, int, str]]:
    """
    Split a span of a Markdown text into overlapping chunks.

    The split is based on character counts only; the Markdown structure is
    not taken into account. The overlap is limited to the range from 0 to
    half of `max_chunk_size`.

    Parameters
    ----------
    source : str
        The full text containing the span.
    start : int
        Start offset of the span in `source`.
    end : int
        End offset of the span (exclusive).
    max_chunk_size : int, optional
        Maximum number of characters per chunk. Default is 2000.
    overlap : int, optional
        Number of characters shared by consecutive chunks. Default is 150.

    Returns
    -------
    list of tuple of (int, int, str)
        The (start, end, text) triple of each chunk, with offsets relative
        to `source`. The list is empty if `max_chunk_size` is not positive
        or if `end` is not greater than `start`.
    """

    if max_chunk_size <= 0 or end <= start:
        return []

    safe_overlap = max(0, min(overlap, max_chunk_size // 2))
    slices: list[tuple[int, int, str]] = []
    cursor = start

    while cursor < end:
        chunk_end = min(cursor + max_chunk_size, end)
        slices.append((cursor, chunk_end, source[cursor:chunk_end]))

        if chunk_end >= end:
            break

        next_cursor = chunk_end - safe_overlap
        cursor = max(cursor + 1, next_cursor)

    return slices
