from pathlib import Path

import rag.models as model


def search_results_to_json(
    results: model.StudentSearchResults | model.StudentSearchResultsAndAnswer,
    save_path: str,
) -> None:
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
