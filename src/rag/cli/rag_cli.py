import rag.pipeline as pipe


class RagCli:
    def index(self, max_chunk_size: int = 2000) -> None:
        pipe.indexing_pipeline(max_chunk_size)

    def search(self, query: str, k: int = 5) -> None:
        print(f"question: {query}, k: {k}")
