from pathlib import Path


def find_files(path: str) -> list[list[Path]]:
    """
    Recursively find the Python and Markdown files in a directory.

    Parameters
    ----------
    path : str
        Directory to search.

    Returns
    -------
    list of list of Path
        A two-element list: the paths matching ``*.py``, then the paths
        matching ``*.md``. Both are empty if nothing is found.
    """

    target_folder: Path = Path(path)
    files_py: list[Path] = []
    files_md: list[Path] = []

    for file in target_folder.rglob("*.py"):
        files_py.append(file)

    for file in target_folder.rglob("*.md"):
        files_md.append(file)

    return [files_py, files_md]
