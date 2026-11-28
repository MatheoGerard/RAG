from pathlib import Path

import rag
import rag.indexing as idx
import verification as valid

if __name__ == "__main__":
    json_path: Path = Path("chunks.json")
    json_path.unlink(True)
    json_path = Path("chunks.json")

    rag.hello_print("bonjour j existe!")
    py_files: list[Path] = []
    md_files: list[Path] = []

    py_files, md_files = idx.find_files("data")

    idx.chunk_py(py_files, output_path=json_path)
    idx.chunk_md(md_files, output_path=json_path)

    with open("chunks.json", "r") as f:
        valid.check_size(f.read(), 2000)
