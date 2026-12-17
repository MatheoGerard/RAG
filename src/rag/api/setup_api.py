import rag.pipeline as pipe
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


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
def ask_query(js_load: AskRequest) -> dict[str, str]:
    query = js_load.question
    answer: str | None = pipe.answer_pipeline([query], 5, True)

    if answer is not None:
        return {"question": query, "answer": answer}

    return {"question": query, "answer": "Not found"}


@app.get("/ping")
def ping() -> dict[str, str]:
    return {"status": "ok"}
