def compute_IOU(start_a: int, end_a: int, start_b: int, end_b: int) -> float:
    intersection: int = max(0, min(end_a, end_b) - max(start_a, start_b))
    union: int = max(end_a, end_b) - min(start_a, start_b)

    return intersection / union


def evaluate_results(student_path: str, answer_path: str) -> None:
    pass
