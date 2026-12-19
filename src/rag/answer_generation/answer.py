import torch
import rag.models as model
from transformers import AutoModelForCausalLM, AutoTokenizer


def generate_answer(
    query: str,
    search_result: model.StudentSearchResults | None,
    sources_found: str | None,
) -> str:

    model_name = "Qwen/Qwen3-0.6B"
    d_type = torch.float32

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name, torch_dtype=d_type, device_map="auto"
    )

    sources: str = ""

    if search_result:
        for results in search_result.search_results:
            for source in results.retrieved_sources:
                sources += source.text

    if sources_found:
        sources = sources_found

    prompt: str = (
        "<|im_start|>system\n"
        "You only know what is written in the Context provided by the user. "
        "Pretend you have no memory of the outside world.\n"
        "Your task:\n"
        "1. Find the part of the Context that directly answers the Question.\n"
        "2. If found, write a clear and natural answer using ONLY those facts.\n"
        "3. If not found, reply strictly: I don't have enough information in the provided sources to answer this question.\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        f'Context:\n"""\n{sources}\n"""\n\n'
        f"Question: {query}\n\n"
        'Is the answer explicitly present in the Context between """? '
        "If yes, answer clearly from it. If no, say you don't have enough information.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n\n</think>\n"
    )

    messages = [{"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    model_inputs = tokenizer([text], return_tensors="pt").to(model.device)

    generated_ids = model.generate(**model_inputs, max_new_tokens=100)
    output_ids = generated_ids[0][len(model_inputs.input_ids[0]) :].tolist()

    # parsing thinking content
    try:
        index = len(output_ids) - output_ids[::-1].index(151668)
    except ValueError:
        index = 0

    # thinking_content = tokenizer.decode(
    #     output_ids[:index], skip_special_tokens=True
    # ).strip("\n")
    content = tokenizer.decode(output_ids[index:], skip_special_tokens=True).strip("\n")

    # print("thinking content:", thinking_content)
    print("content:", content)
    return content
