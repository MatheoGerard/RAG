import json
from pathlib import Path

from tqdm import tqdm

from rag.models import MinimalSource

from .chunking_helpers import (
    _is_markdown_heading,
    _split_markdown_span,
    build_line_starts,
    create_ast_nodes,
    slice_node,
    split_span,
)


def chunk_py(
    py_files: list[Path],
    max_chunk_size: int = 2000,
    overlap: int = 200,
) -> list[dict[str, int | str]]:
    """
    Split Python files into chunks based on their top-level definitions.

    Each top-level function or class is extracted, then split into several
    chunks if it exceeds `max_chunk_size`. Code outside these definitions
    is not included. Files that cannot be read or decoded as UTF-8 are
    skipped. A progress bar is displayed.

    Parameters
    ----------
    py_files : list of Path
        The Python files to chunk.
    max_chunk_size : int, optional
        Maximum number of characters per chunk. Default is 2000.
    overlap : int, optional
        Number of characters shared by consecutive chunks of the same
        definition. Default is 200.

    Returns
    -------
    list of dict of str to (int or str)
        One dictionary per chunk, with the keys ``"file_path"``,
        ``"name"``, ``"part"``, ``"first_character_index"``,
        ``"last_character_index"`` (exclusive) and ``"text"``.
    """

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
                        "first_character_index": sub_start,
                        "last_character_index": sub_end,
                        "text": sub_text,
                    }
                )

    return chunks


def chunk_md(
    md_files: list[Path],
    max_chunk_size: int = 2000,
    overlap: int = 150,
) -> list[dict[str, int | str]]:
    """
    Split Markdown files into chunks based on their headings.

    Each file is cut into sections at every line recognized as a heading,
    then sections longer than `max_chunk_size` are split further. Text
    before the first heading forms its own section. Empty files and files
    that cannot be read or decoded as UTF-8 are skipped. A progress bar is
    displayed.

    Parameters
    ----------
    md_files : list of Path
        The Markdown files to chunk.
    max_chunk_size : int, optional
        Maximum number of characters per chunk. Default is 2000.
    overlap : int, optional
        Number of characters shared by consecutive chunks of the same
        section. Default is 150.

    Returns
    -------
    list of dict of str to (int or str)
        One dictionary per chunk, with the keys ``"file_path"``,
        ``"name"``, ``"part"``, ``"first_character_index"``,
        ``"last_character_index"`` (exclusive) and ``"text"``. The name is
        the first line of the section, or the file name if the section
        contains only whitespace.
    """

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
                        "first_character_index": sub_start,
                        "last_character_index": sub_end,
                        "text": sub_text,
                    }
                )

    return chunks


def create_json_file(
    py_chunks: list[dict[str, str | int]],
    md_chunks: list[dict[str, str | int]],
    output_path: Path,
) -> None:
    """
    Write the Python and Markdown chunks to a JSON file.

    The two lists are concatenated, Python chunks first, and appended to
    the file as a single JSON array. Existing content is not overwritten.

    Parameters
    ----------
    py_chunks : list of dict of str to (str or int)
        Chunks extracted from Python files.
    md_chunks : list of dict of str to (str or int)
        Chunks extracted from Markdown files.
    output_path : Path
        Path of the output file. It is created if it does not exist.
    """

    all_chunks = py_chunks + md_chunks

    try:
        with open(output_path, "a") as f:
            f.write(json.dumps(all_chunks, indent=2, ensure_ascii=False))
    except FileNotFoundError as e:
        print(e)
        print(
            "Use these commands tu create output directory 'mkdir -p "
            "data/processed "
            "data/output/search_results data/output/search_results_and_answer'"
            "or use 'make setup'"
        )
    except PermissionError as e:
        print(e)
    except IsADirectoryError as e:
        print(e)


def create_sources(json_file_content: str) -> list[MinimalSource]:
    """
    Create `MinimalSource` objects from the content of a JSON chunk file.

    A progress bar is displayed.

    Parameters
    ----------
    json_file_content : str
        JSON string containing an array of chunk objects, whose keys are
        passed to `MinimalSource` as keyword arguments.

    Returns
    -------
    list of MinimalSource
        One object per chunk, in the same order as in the JSON array.

    Raises
    ------
    json.JSONDecodeError
        If `json_file_content` is not valid JSON.
    """

    parsed = json.loads(json_file_content)
    source_list: list[MinimalSource] = []

    iterator = tqdm(parsed, desc="Creation of sources...")

    for chunk in iterator:
        source_list.append(MinimalSource(**chunk))

    return source_list
