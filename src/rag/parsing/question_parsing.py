import json
from pathlib import Path

from rag.models import UnansweredQuestion as UQ


def define_questions(question_json: Path) -> list[UQ]:
    questions: dict[str, list[dict[str, str]]]
    content: str = ""
    return_questions: list[UQ] = []
    with open(question_json) as file:
        content = file.read()
        questions = json.loads(content)

    for q in questions["rag_questions"]:
        return_questions.append(
            UQ(question_id=q["question_id"], question=q["question"])
        )

    return return_questions
