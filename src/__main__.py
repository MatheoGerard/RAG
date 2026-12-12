import fire

from rag.cli.rag_cli import RagCli

if __name__ == "__main__":
    fire.Fire(RagCli)
    # k: int = 5
    # question_file: Path = Path("questions.json")
    # all_questions: list[model.UnansweredQuestion] = pars.define_questions(
    #     question_file
    # )
    #
    # json_path: Path = Path("chunks.json")
    # json_path.unlink(True)
    # json_path = Path("chunks.json")
    #
    # py_files: list[Path] = []
    # md_files: list[Path] = []
    #
    # py_files, md_files = idx.find_files("data")
    #
    # idx.create_json_file(
    #     idx.chunk_py(py_files), idx.chunk_md(md_files), json_path
    # )
    #
    # with open("chunks.json", "r") as f:
    #     valid.check_size(f.read(), 2000)
    #
    # sources: list[model.MinimalSource]
    #
    # with open("chunks.json", "r") as f:
    #     sources = idx.create_sources(f.read())
    #
    # idx.chunk_tokenization(sources)
    # doc_freq = find_token_frequencie_in_file(sources)
    #
    # average_chunk_token_lenght: float = sum(
    #     [source.token_len for source in sources]
    # ) / len(sources)
    #
    # search_results: list[model.MinimalSearchResults] = (
    #     create_all_search_results(
    #         all_questions, sources, doc_freq, average_chunk_token_lenght, k
    #     )
    # )
    #
    # student_results: model.StudentSearchResults = (
    #     create_Student_search_results(search_results, k)
    # )
