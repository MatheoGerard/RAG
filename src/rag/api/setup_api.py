import rag.models as model
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import rag.pipeline as pipe


class AskRequest(BaseModel):
    """
    Request body for asking a question.

    Attributes
    ----------
    question : str
        The question to answer.
    """

    question: str


app = FastAPI()
base_folder = Path(__file__).resolve().parent
folder = base_folder

app.mount("/static", StaticFiles(directory=folder), name="static")


@app.get("/")
def load_home() -> FileResponse:
    """
    Serve the home page.

    Returns
    -------
    FileResponse
        The `index.html` file located in `folder`.
    """

    return FileResponse(folder / "index.html")


@app.post("/ask")
def ask_query(js_load: model.UnansweredQuestion) -> dict[str, str]:
    """
    Answer a question submitted to the `/ask` endpoint.

    A new `UnansweredQuestion` is built from the question text only, then
    passed to the answer pipeline.

    Parameters
    ----------
    js_load : model.UnansweredQuestion
        The request body. Only its `question` field is used.

    Returns
    -------
    dict of str to str
        A dictionary with the keys ``"question_id"``, ``"question"`` and
        ``"answer"``. The answer is ``"Not found"`` if the pipeline
        returns None.
    """

    question_obj = model.UnansweredQuestion(question=js_load.question)
    answer: str | None = pipe.answer_pipeline([question_obj], 5, True)

    if answer is None:
        return {
            "question_id": question_obj.question_id,
            "question": question_obj.question,
            "answer": "Not found",
        }

    return {
        "question_id": question_obj.question_id,
        "question": question_obj.question,
        "answer": answer,
    }


@app.get("/ping")
def ping() -> dict[str, str]:
    """
    Check that the server is running.

    Returns
    -------
    dict of str to str
        The dictionary ``{"status": "ok"}``.
    """

    return {"status": "ok"}
