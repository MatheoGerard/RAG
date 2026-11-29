from pathlib import Path

import rag
import rag.indexing as idx
import rag.models as model
import verification as valid


def find_token_frequencie_in_file(
    sources: list[model.MinimalSource],
) -> dict[str, int]:
    doc_frequency: dict[str, int] = {}

    for chunk in sources:
        unique_tokens_in_chunk = chunk.token_freq.keys()

        for token in unique_tokens_in_chunk:
            if token in doc_frequency:
                doc_frequency[token] += 1
            else:
                doc_frequency[token] = 1

    return doc_frequency


if __name__ == "__main__":
    json_path: Path = Path("chunks.json")
    json_path.unlink(True)
    json_path = Path("chunks.json")

    rag.hello_print("bonjour j existe!")
    py_files: list[Path] = []
    md_files: list[Path] = []

    py_files, md_files = idx.find_files("data")

    idx.create_json_file(
        idx.chunk_py(py_files), idx.chunk_md(md_files), json_path
    )

    with open("chunks.json", "r") as f:
        valid.check_size(f.read(), 2000)

    sources: list[model.MinimalSource]

    with open("chunks.json", "r") as f:
        sources = idx.create_sources(f.read())

    idx.chunk_tokenization(sources)

    average_chunk_token_lenght: float = sum(
        [source.token_len for source in sources]
    ) / len(sources)
