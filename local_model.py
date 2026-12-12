import json
from urllib.request import ProxyHandler, build_opener, Request

MODELS = ("qwen3:4b-instruct-2507-q4_K_M", "gemma3:4b-it-q4_K_M")


def generate(model, messages):
    if model not in MODELS:
        raise ValueError("Choose an installed model.")
    data = json.dumps(dict(model=model, messages=messages, stream=False,
                           options={"temperature": 0.2, "num_predict": 900})).encode()
    request = Request("http://127.0.0.1:11434/api/chat", data,
                      {"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(request, timeout=240) as response:
        result = json.load(response)
    if result.get("done_reason") == "length":
        return ""
    return result["message"]["content"].strip()
