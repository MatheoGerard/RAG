import json

from tqdm import tqdm


def check_size(json_file_content, size_max):
    parsed = json.loads(json_file_content)

    iterator = tqdm(parsed, desc="Verification chunk size")

    for x in iterator:
        if (
            int(x["last_character_index"]) - int(x["first_character_index"])
            > size_max
        ):
            raise ValueError(f"chunk {x['name']} too long!")

    print("All chunks are in a good size!")
