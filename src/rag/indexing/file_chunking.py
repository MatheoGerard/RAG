from pathlib import Path


def chunk_py(py_files: list[Path]) -> None:
    content: str = ""

    # for file in py_files:
    #     with open(file) as file:
    #         content = read(file)

    file = open(py_files[0])
    content = file.read()
    for f in split_file_py(content):
        print("\n\nnew chunk !!!\n\n")
        print(f)


def split_file_py(content: str) -> list[str]:
    all_file: list[str] = []
    new_chunk: str = ""

    for line in content.splitlines():
        if " def " in line:
            if new_chunk:
                all_file.append(new_chunk)
                new_chunk = ""
        new_chunk += line

    return all_file
