import json
from typing import Any


def compute_IOU(start_a: int, end_a: int, start_b: int, end_b: int) -> float:
    """
    Compute the Intersection over Union (IoU) of two intervals.

    Parameters
    ----------
    start_a : int
        Start position of the first interval.
    end_a : int
        End position of the first interval.
    start_b : int
        Start position of the second interval.
    end_b : int
        End position of the second interval.

    Returns
    -------
    float
        The IoU of the two intervals: 0.0 if they do not overlap, 1.0 if
        they are identical.

    Raises
    ------
    ZeroDivisionError
        If the span covering both intervals has a length of zero.
    """

    intersection: int = max(0, min(end_a, end_b) - max(start_a, start_b))
    union: int = max(end_a, end_b) - min(start_a, start_b)

    return intersection / union


def file_validator(result_file: str, answer_file: str) -> bool:
    """
    Check whether two file references are identical.

    The two strings are compared as is: the files are not opened and the
    paths are not normalized.

    Parameters
    ----------
    result_file : str
        File path or name taken from the results.
    answer_file : str
        File path or name taken from the expected answer.

    Returns
    -------
    bool
        True if the two strings are equal, False otherwise.
    """

    return result_file == answer_file


def compute_recall(res: dict[str, Any], ans: dict[str, Any], k: int) -> float:
    """
    Check whether the expected source is found in the top `k` results.

    Only the first source of `ans` is considered. A retrieved source
    matches it if both have the same file path and the IoU of their
    character intervals is at least 0.05.

    Parameters
    ----------
    res : dict of str to Any
        Student result for one question, with a ``"retrieved_sources"``
        list.
    ans : dict of str to Any
        Reference answer for the same question, with a ``"sources"`` list.
    k : int
        Number of retrieved sources to examine.

    Returns
    -------
    float
        1.0 if a match is found, 0.0 otherwise.

    Raises
    ------
    ZeroDivisionError
        If ``"retrieved_sources"`` or ``"sources"`` is empty.
    IndexError
        If there are fewer than `k` retrieved sources and none of them
        matches.
    """

    score: float = 0.0

    if len(res["retrieved_sources"]) <= 0:
        raise ZeroDivisionError("There is no student results in output file")

    if len(ans["sources"]) <= 0:
        raise ZeroDivisionError("There is no answer in datasets file")

    for i in range(k):
        source = res["retrieved_sources"][i]

        if (
            file_validator(
                source["file_path"],
                ans["sources"][0]["file_path"],
            )
            and compute_IOU(
                source["first_character_index"],
                source["last_character_index"],
                ans["sources"][0]["first_character_index"],
                ans["sources"][0]["last_character_index"],
            )
            >= 0.05
        ):
            score += 1.0
            break
    return score


def evaluate_results(student_path: str, answer_path: str) -> None:
    """
    Evaluate search results and print recall@1, @3, @5 and @10.

    Both files are read as JSON, and their questions are paired by
    position. For k = 3, 5 and 10, the score is replaced by an explanatory
    message if any paired result has fewer than k retrieved sources.

    Parameters
    ----------
    student_path : str
        Path to the student JSON file, with a ``"search_results"`` key.
    answer_path : str
        Path to the reference JSON file, with a ``"rag_questions"`` key.

    Raises
    ------
    ValueError
        If the question IDs of a pair do not match.
    KeyError
        If an expected key is missing from the data.
    IndexError
        Propagated from `compute_recall` for k = 1 if a result has no
        match and fewer than one source can be read.

    Notes
    -----
    `PermissionError`, `FileNotFoundError`, `json.JSONDecodeError` and
    `ZeroDivisionError` are caught and printed instead of being raised.
    """

    student_results: list[dict[str, Any]]
    answer: list[dict[str, Any]]

    score_k1: float | str = 0.0
    score_k3: float | str = 0.0
    score_k5: float | str = 0.0
    score_k10: float | str = 0.0

    try:
        with open(student_path, "r") as student_file:
            content = json.load(student_file)
            student_results = content["search_results"]

        with open(answer_path, "r") as answer_file:
            content = json.load(answer_file)
            answer = content["rag_questions"]

        for res, ans in zip(student_results, answer):
            if res["question_id"] != ans["question_id"]:
                raise ValueError("id is not the same!")

            if isinstance(score_k1, float):
                score_k1 += compute_recall(res, ans, 1) / len(student_results)
                score_k1 = round(score_k1, 3)

        for res, ans in zip(student_results, answer):
            if len(res["retrieved_sources"]) >= 3:
                if isinstance(score_k3, float):
                    score_k3 += compute_recall(res, ans, 3) / len(
                        student_results
                    )
                    score_k3 = round(score_k3, 3)
            else:
                score_k3 = (
                    "There is no enough student results to compute a recall@3"
                )
                break

        for res, ans in zip(student_results, answer):
            if len(res["retrieved_sources"]) >= 5:
                if isinstance(score_k5, float):
                    score_k5 += compute_recall(res, ans, 5) / len(
                        student_results
                    )
                    score_k5 = round(score_k5, 3)
            else:
                score_k5 = (
                    "There is no enough student results to compute a recall@5"
                )
                break

        for res, ans in zip(student_results, answer):
            if len(res["retrieved_sources"]) >= 10:
                if isinstance(score_k10, float):
                    score_k10 += compute_recall(res, ans, 10) / len(
                        student_results
                    )
                    score_k10 = round(score_k10, 3)
            else:
                score_k10 = (
                    "There is no enough student results to compute a recall@10"
                )
                break

        print_scores([score_k1, score_k3, score_k5, score_k10])

    except PermissionError as e:
        print(e)
    except FileNotFoundError as e:
        print(e)
    except json.JSONDecodeError as e:
        print(e)
    except ZeroDivisionError as e:
        print(e)


def print_scores(scores: list[float | str]) -> None:
    """
    Print the recall scores to standard output.

    Parameters
    ----------
    scores : list of float or str
        The recall@1, recall@3, recall@5 and recall@10 values, in this
        order. A string can replace a score to explain why it was not
        computed.
    """

    print("Evaluation scores !")
    print("============================")
    print(f"Recall@1: {scores[0]}")
    print(f"Recall@3: {scores[1]}")
    print(f"Recall@5: {scores[2]}")
    print(f"Recall@10: {scores[3]}")
