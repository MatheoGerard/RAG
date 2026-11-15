from pathlib import Path


def find_files(path: str) -> list[list[str]]:
    target_folder: Path = Path(path)
    files_py: list[str] = []
    files_md: list[str] = []

    for file in target_folder.rglob("*.py"):
        files_py.append(file.name)

    for file in target_folder.rglob("*.md"):
        files_md.append(file.name)

    return [files_py, files_md]
