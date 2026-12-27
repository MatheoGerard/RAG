import json
from typing import Any


def compute_IOU(start_a: int, end_a: int, start_b: int, end_b: int) -> float:
    intersection: int = max(0, min(end_a, end_b) - max(start_a, start_b))
    union: int = max(end_a, end_b) - min(start_a, start_b)

    return intersection / union


def file_validator(result_file: str, answer_file: str) -> bool:
    return result_file == answer_file


def compute_recall(res: dict[str, Any], ans: dict[str, Any], k: int) -> float:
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
    print("Evaluation scores !")
    print("============================")
    print(f"Recall@1: {scores[0]}")
    print(f"Recall@3: {scores[1]}")
    print(f"Recall@5: {scores[2]}")
    print(f"Recall@10: {scores[3]}")
