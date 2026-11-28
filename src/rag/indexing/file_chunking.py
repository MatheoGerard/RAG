import ast
import json
from pathlib import Path

from tqdm import tqdm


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


def chunk_py(
    py_files: list[Path],
    max_chunk_size: int = 2000,
    overlap: int = 200,
    output_path: Path | None = None,
) -> list[dict[str, int | str]]:
    chunks: list[dict[str, int | str]] = []

    iterator = tqdm(py_files, desc="chunking py files...")

    for file_path in iterator:
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        line_starts = build_line_starts(content)
        nodes = create_ast_nodes(content)

        for node in nodes:
            sliced = slice_node(content, node, line_starts)
            if sliced is None:
                continue

            node_start = int(sliced["start"])
            node_end = int(sliced["end"])
            node_name = str(sliced["name"])

            sub_slices = split_span(
                content,
                node_start,
                node_end,
                max_chunk_size=max_chunk_size,
                overlap=overlap,
            )

            for part_idx, (sub_start, sub_end, sub_text) in enumerate(
                sub_slices
            ):
                chunks.append(
                    {
                        "file_path": str(file_path),
                        "name": node_name,
                        "part": part_idx,
                        "start": sub_start,
                        "end": sub_end,
                        "text": sub_text,
                    }
                )

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(chunks, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return chunks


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


def chunk_md(
    md_files: list[Path],
    max_chunk_size: int = 2000,
    overlap: int = 150,
    output_path: Path | None = None,
) -> list[dict[str, int | str]]:
    chunks: list[dict[str, int | str]] = []
    iterator = tqdm(md_files, desc="Chunking md files...")

    for file_path in iterator:
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        if not content:
            continue

        sections: list[tuple[int, int, str]] = []
        section_start = 0
        cursor = 0
        has_content = False

        for line in content.splitlines(keepends=True):
            line_len = len(line)
            if _is_markdown_heading(line) and has_content:
                sections.append(
                    (section_start, cursor, content[section_start:cursor])
                )
                section_start = cursor

            cursor += line_len
            has_content = True

        if has_content and cursor > section_start:
            sections.append(
                (section_start, cursor, content[section_start:cursor])
            )

        for sec_start, sec_end, sec_text in sections:
            title = (
                sec_text.splitlines()[0].strip()
                if sec_text.strip()
                else file_path.name
            )
            sub_slices = _split_markdown_span(
                content,
                sec_start,
                sec_end,
                max_chunk_size=max_chunk_size,
                overlap=overlap,
            )
            for part_idx, (sub_start, sub_end, sub_text) in enumerate(
                sub_slices
            ):
                chunks.append(
                    {
                        "file_path": str(file_path),
                        "name": title,
                        "part": part_idx,
                        "start": sub_start,
                        "end": sub_end,
                        "text": sub_text,
                    }
                )

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(chunks, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return chunks
