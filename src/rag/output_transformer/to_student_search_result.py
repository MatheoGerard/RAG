from pathlib import Path

import rag.models as model


def search_results_to_json(
    results: model.StudentSearchResults | model.StudentSearchResultsAndAnswer,
    save_path: str,
) -> None:
    """
    Save search results to a JSON file.

    The `name`, `part`, `token_freq` and `token_len` fields of every
    retrieved source are left out. An existing file is overwritten.

    Parameters
    ----------
    results : model.StudentSearchResults or
            model.StudentSearchResultsAndAnswer
        The results to save, with or without answers.
    save_path : str
        Path of the output file. Its parent directory must already exist.

    Raises
    ------
    OSError
        If the file cannot be opened or written.
    """

    output_json: Path = Path(save_path)

    with open(output_json, "w") as file:
        file.write(
            results.model_dump_json(
                indent=4,
                exclude={
                    "search_results": {
                        "__all__": {
                            "retrieved_sources": {
                                "__all__": {
                                    "name",
                                    "part",
                                    "token_freq",
                                    "token_len",
                                }
                            }
                        }
                    }
                },
            )
        )
