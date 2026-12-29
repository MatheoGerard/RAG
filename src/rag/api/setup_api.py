from typing import Annotated
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile, Query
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
def ask_query(
    js_load: model.UnansweredQuestion,
    k: Annotated[int, Query(ge=1, le=30)] = 5,
) -> dict[str, str]:
    """
    Answer a question submitted to the `/ask` endpoint.

    A new `UnansweredQuestion` is built from the question text only, then
    passed to the answer pipeline with 5 sources.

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

    print(k)
    question_obj = model.UnansweredQuestion(question=js_load.question)
    answer: str | None = pipe.answer_pipeline([question_obj], k, True)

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
    Save uploaded files and rebuild the index.

    Each file is written to `upload_dir` under its base name, replacing
    any existing file with that name. The indexing pipeline is then run
    with a maximum chunk size of 2000.

    Parameters
    ----------
    files : list of UploadFile
        The files to upload.

    Returns
    -------
    dict of str to list of str
        The key ``"saved"`` maps to the names of the saved files.

    Raises
    ------
    HTTPException
        With status 400 if a file name is invalid. Files processed before
        it remain saved, and the index is not rebuilt.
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

    pipe.indexing_pipeline(2000)

    return {"saved": saved}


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
