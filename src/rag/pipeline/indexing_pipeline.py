from pathlib import Path

import rag.indexing as idx


def indexing_pipeline(max_chunk_size: int) -> None:
    json_path: Path = Path("chunks.json")
    json_path.unlink(True)
    json_path = Path("chunks.json")

    py_files: list[Path] = []
    md_files: list[Path] = []

    py_files, md_files = idx.find_files("data")

    idx.create_json_file(
        idx.chunk_py(py_files, max_chunk_size),
        idx.chunk_md(md_files, max_chunk_size),
        json_path,
    )

    # NOTE: faut ajouter la tokenization des chunk ici pas simple...


def search_pipeline(query: str, k: int) -> None:
    pass
