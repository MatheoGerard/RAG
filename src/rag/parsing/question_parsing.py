import json
from os import name
from pathlib import Path

from rag.models import UnansweredQuestion as UQ


def define_questions(question_json: Path) -> tuple[list[UQ], str]:
    """
    Load the questions of a JSON dataset.

    Only the ID and text of each question are read; answers and sources
    are ignored.

    Parameters
    ----------
    question_json : Path
        Path to a JSON file with a ``"rag_questions"`` list, whose items
        have the keys ``"question_id"`` and ``"question"``.

    Returns
    -------
    list of UQ
        The questions, in the same order as in the file.

    Raises
    ------
    OSError
        If the file cannot be opened or read.
    json.JSONDecodeError
        If the file does not contain valid JSON.
    KeyError
        If an expected key is missing.
    """

    questions: dict[str, list[dict[str, str]]]
    content: str = ""
    return_questions: list[UQ] = []
    try:
        with open(question_json) as file:
            content = file.read()
            questions = json.loads(content)

        for q in questions["rag_questions"]:
            return_questions.append(
                UQ(question_id=q["question_id"], question=q["question"])
            )

    except json.JSONDecodeError as e:
        raise ValueError(
            f"{question_json} is not in a correct json syntax: {e}"
        )
    except PermissionError as e:
        raise ValueError(e)
    except FileNotFoundError as e:
        raise ValueError(e)

    return (return_questions, question_json.name)
