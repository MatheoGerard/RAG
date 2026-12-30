from typing import Any

import rag.models as model
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def generate_answer(
    query: str,
    search_result: model.StudentSearchResults | None,
    sources_found: str | None,
) -> Any:
    """
    Generate an answer to a query from the provided context using an LLM.

    The Qwen/Qwen3-0.6B tokenizer and model are loaded on each call. The
    context is built from the retrieved sources in `search_result`, or
    taken from `sources_found` if the latter is a non-empty string. The
    answer is limited to 100 new tokens and is also printed to standard
    output.

    Parameters
    ----------
    query : str
        The question to answer.
    search_result : model.StudentSearchResults or None
        Search results whose retrieved source texts are concatenated to
        form the context. Ignored if `sources_found` is a non-empty string.
    sources_found : str or None
        Preassembled context. If non-empty, it takes precedence over
        `search_result`.

    Returns
    -------
    str
        The decoded answer, without special tokens or leading and trailing
        newlines.
    """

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

    prompt = (
        "<|im_start|>system\n"
        "You are a helpful assistant. Answer the user's question using ONLY "
        "the provided context, never your own knowledge. "
        "If the context contains the answer, explain it clearly and naturally."
        " If it only answers part of the question, answer that part and say "
        "what is missing. "
        "If it does not contain the answer, reply exactly: "
        '"I don\'t have this information in my context."\n'
        "<|im_end|>\n"
        "<|im_start|>user\n"
        f"Context:\n{sources}\n\n"
        f"Question: {query}\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n\n</think>\n\n"
    )

    messages = [{"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    model_inputs = tokenizer([text], return_tensors="pt").to(model.device)

    generated_ids = model.generate(**model_inputs, max_new_tokens=32768)
    output_ids = generated_ids[0][len(model_inputs.input_ids[0]):].tolist()

    try:
        index = len(output_ids) - output_ids[::-1].index(151668)
    except ValueError:
        index = 0

    content = tokenizer.decode(
        output_ids[index:], skip_special_tokens=True
    ).strip("\n")

    print("content:", content)
    return content
