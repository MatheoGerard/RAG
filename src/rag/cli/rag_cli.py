import rag.models as model
from pathlib import Path
import rag.parsing as parsing
import rag.pipeline as pipe


class RagCli:
    def index(self, max_chunk_size: int = 2000) -> None:
        pipe.indexing_pipeline(max_chunk_size)

    def search(self, query: str, k: int = 5) -> None:
        pipe.search_pipeline([query], k)

    def answer(self, query: str, k: int = 5) -> None:
        pipe.answer_pipeline([query], k)

    def search_dataset(
        self, dataset_path: str, k: int, save_directory: str
    ) -> None:
        questions: list[model.UnansweredQuestion] = parsing.define_questions(
            Path(dataset_path)
        )
        pipe.search_pipeline([q.question for q in questions], k)

    def answer_dataset(
        self, student_search_results_path: str, save_directory: str
    ) -> None:
        questions: list[model.UnansweredQuestion] = parsing.define_questions(
            Path(student_search_results_path)
        )
        pipe.answer_pipeline([q.question for q in questions], 5)
