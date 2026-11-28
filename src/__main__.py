from pathlib import Path

import rag
import rag.indexing as idx

if __name__ == "__main__":
    json_path: Path = Path("chunks.json")
    json_path.unlink(True)

    rag.hello_print("bonjour j existe!")
    py_files: list[Path] = idx.find_files("data")[0]

    idx.chunk_py(py_files)
