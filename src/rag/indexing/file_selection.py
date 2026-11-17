from pathlib import Path


def find_files(path: str) -> list[list[Path]]:
    target_folder: Path = Path(path)
    files_py: list[Path] = []
    files_md: list[Path] = []

    for file in target_folder.rglob("*.py"):
        files_py.append(file)

    for file in target_folder.rglob("*.md"):
        files_md.append(file)

    return [files_py, files_md]
