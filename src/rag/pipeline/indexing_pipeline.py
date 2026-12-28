from pathlib import Path

import rag.indexing as idx


def indexing_pipeline(max_chunk_size: int) -> None:
    """
    Chunk the Python and Markdown files of `data` and save the chunks.

    Any existing ``data/processed/chunks.json`` file is deleted, then the
    file is written again with the new chunks.

    Parameters
    ----------
    max_chunk_size : int
        Maximum number of characters per chunk.

    Raises
    ------
    FileNotFoundError
        If the ``data/processed`` directory does not exist.
    """

    json_path: Path = Path("data/processed/chunks.json")
    json_path.unlink(True)
    json_path = Path("data/processed/chunks.json")

    py_files: list[Path] = []
    md_files: list[Path] = []

    py_files, md_files = idx.find_files("data")

    idx.create_json_file(
        idx.chunk_py(py_files, max_chunk_size),
        idx.chunk_md(md_files, max_chunk_size),
        json_path,
    )
