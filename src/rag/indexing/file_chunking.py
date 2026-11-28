import ast
from pathlib import Path


def chunk_py(py_files: list[Path]) -> None:
    for file in py_files:
        with open(file, "r") as f:
            content: str = f.read()
            with open("chunks.json", "a") as jsf:



def create_ast_nodes(content: str) -> list[ast.AST]:
    graph = ast.parse(content)

    nodes: list[ast.AST] = []

    for n in graph.body:
        if isinstance(
            n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            nodes.append(n)

    return nodes


# def chunk_py(py_files: list[Path]) -> None:
#     content: str = ""
#
#     for file in py_files:
#         with open(file) as f:
#             content = f.read()
#
#         with open("chunks.json", "a") as f:
#             f.write(json.dumps(split_file_py(content), indent=4))
#
#
# def split_file_py(content: str) -> list[str]:
#     all_file: list[str] = []
#     new_chunk: str = ""
#
#     for line in content.splitlines():
#         if "def " in line:
#             if new_chunk:
#                 all_file.append(new_chunk)
#                 new_chunk = ""
#         new_chunk += line + "\n"
#
#     return all_file
