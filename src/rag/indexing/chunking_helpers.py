import ast


def build_line_starts(source: str) -> list[int]:
    line_starts: list[int] = [0]
    for line in source.splitlines(keepends=True):
        line_starts.append(line_starts[-1] + len(line))
    return line_starts


def create_ast_nodes(content: str) -> list[ast.AST]:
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
