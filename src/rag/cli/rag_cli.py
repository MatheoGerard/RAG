from pathlib import Path

import rag.evaluate as eval
import rag.models as model
import rag.parsing as pars
import rag.pipeline as pipe


class RagCli:
    """
    Command-line interface for the RAG pipelines.
    """

    def index(self, max_chunk_size: int = 2000) -> None:
        """
        Run the indexing pipeline.

        Parameters
        ----------
        max_chunk_size : int, optional
            Maximum size of each chunk. Default is 2000.
        """

        pipe.indexing_pipeline(max_chunk_size)

    def search(self, query: str, k: int = 5) -> None:
        """
        Run the search pipeline for a single question.

        Parameters
        ----------
        query : str
            The question to search for.
        k : int, optional
            Number of results to retrieve. Default is 5.
        """

        question: model.UnansweredQuestion = model.UnansweredQuestion(
            question=query
        )
        pipe.search_pipeline([question], k)

    def answer(self, query: str, k: int = 5) -> None:
        """
        Run the answer pipeline for a single question.

        Parameters
        ----------
        query : str
            The question to answer.
        k : int, optional
            Number of results to retrieve. Default is 5.
        """

        question: model.UnansweredQuestion = model.UnansweredQuestion(
            question=query
        )
        pipe.answer_pipeline([question], k)

    def search_dataset(
        self, dataset_path: str, k: int, save_directory: str
    ) -> None:
        """
        Run the search pipeline on every question of a dataset.

        Parameters
        ----------
        dataset_path : str
            Path to the dataset containing the questions.
        k : int
            Number of results to retrieve per question.
        save_directory : str
            Directory passed to the search pipeline for saving the results.
        """
        questions: list[model.UnansweredQuestion]
        name_file: str

        try:
            questions, name_file = pars.define_questions(Path(dataset_path))
            pipe.search_pipeline(questions, k, save_directory, name_file)
        except ValueError as e:
            print(e)

    def answer_dataset(
        self, student_search_results_path: str, save_directory: str
    ) -> None:
        """
        Generate answers from previously saved search results.

        Parameters
        ----------
        student_search_results_path : str
            Path to the search results file.
        save_directory : str
            Directory passed to the answer pipeline for saving the answers.
        """

        pipe.data_answer_pipeline(
            Path(student_search_results_path), save_directory
        )

    def evaluate(
        self, student_search_results_path: str, dataset_path: str
    ) -> None:
        """
        Evaluate search results against a dataset.

        Parameters
        ----------
        student_search_results_path : str
            Path to the search results file.
        dataset_path : str
            Path to the reference dataset.
        """

        eval.evaluate_results(student_search_results_path, dataset_path)
