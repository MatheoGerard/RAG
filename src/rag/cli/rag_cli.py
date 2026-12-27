from pathlib import Path

import rag.evaluate as eval
import rag.models as model
import rag.parsing as parsing
import rag.pipeline as pipe


class RagCli:
    def index(self, max_chunk_size: int = 2000) -> None:
        pipe.indexing_pipeline(max_chunk_size)

    def search(self, query: str, k: int = 5) -> None:
        question: model.UnansweredQuestion = model.UnansweredQuestion(
            question=query
        )
        pipe.search_pipeline([question], k)

    def answer(self, query: str, k: int = 5) -> None:
        question: model.UnansweredQuestion = model.UnansweredQuestion(
            question=query
        )
        pipe.answer_pipeline([question], k)

    def search_dataset(
        self, dataset_path: str, k: int, save_directory: str
    ) -> None:
        questions: list[model.UnansweredQuestion] = parsing.define_questions(
            Path(dataset_path)
        )
        pipe.search_pipeline(questions, k, save_directory)

    def answer_dataset(
        self, student_search_results_path: str, save_directory: str
    ) -> None:
        pipe.data_answer_pipeline(student_search_results_path, save_directory)

    def evaluate(
        self, student_search_results_path: str, dataset_path: str
    ) -> None:
        eval.evaluate_results(student_search_results_path, dataset_path)
