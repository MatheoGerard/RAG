import rag.models as model
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import rag.pipeline as pipe


class AskRequest(BaseModel):
    question: str


app = FastAPI()
base_folder = Path(__file__).resolve().parent
folder = base_folder

app.mount("/static", StaticFiles(directory=folder), name="static")


@app.get("/")
def load_home() -> FileResponse:
    return FileResponse(folder / "index.html")


@app.post("/ask")
def ask_query(js_load: model.UnansweredQuestion) -> dict[str, str]:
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
    return {"status": "ok"}
