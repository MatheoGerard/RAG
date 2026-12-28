from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import rag.models as model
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
upload_dir = base_folder / "../../../data/raw/vllm-0.10.1/uploads"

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


@app.post("/upload")
async def upload_files(
    files: list[UploadFile] = File(...),
) -> dict[str, list[str]]:
    """
    Save one or more uploaded files to the local uploads directory.
    """

    upload_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    for file in files:
        safe_name = Path(file.filename or "").name
        if not safe_name:
            raise HTTPException(
                status_code=400,
                detail="Nom de fichier invalide.",
            )

        target = upload_dir / safe_name
        content = await file.read()
        target.write_bytes(content)
        saved.append(safe_name)

    return {"saved": saved}


@app.get("/ping")
def ping() -> dict[str, str]:
    """
    Check that the server is running.
    """

    return {"status": "ok"}
