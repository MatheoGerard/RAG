from pathlib import Path

import rag
import rag.indexing as idx

if __name__ == "__main__":
    rag.hello_print("bonjour j existe!")
    py_files: list[Path] = idx.find_files("data")[0]

    idx.chunk_py(py_files)
