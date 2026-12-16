from llm_sdk import Small_LLM_Model
import rag.models as model


def find_end_tokens(ia: Small_LLM_Model) -> list[int]:
    ends: list[int] = ia.encode("<|im_end|>")[0].tolist()
    return ends


def generate_answer(
    query: str,
    search_result: model.StudentSearchResults | None,
    sources_found: str | None,
) -> str:
    ia: Small_LLM_Model = Small_LLM_Model()
    ends_tokens: list[int] = find_end_tokens(ia)

    sources: str = ""
    answer: list[int] = []
    max_token: int = 100

    if search_result:
        for results in search_result.search_results:
            for source in results.retrieved_sources:
                sources += source.text

    if sources_found:
        sources = sources_found

    prompt: str = (
        "<|im_start|>system\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        f"Context:\n{sources}\n\n"
        f"Question: {query}\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>/n/n</think>/n"
    )

    input_ids = ia.encode(prompt)[0].tolist()

    for _ in range(max_token):
        logits = ia.get_logits_from_input_ids(input_ids)
        new_token: int = logits.index(max(logits))

        if new_token in ends_tokens:
            break

        input_ids.append(new_token)
        answer.append(new_token)

    return ia.decode(answer)
