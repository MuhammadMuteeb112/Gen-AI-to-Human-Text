import json
from urllib.request import ProxyHandler, build_opener, Request

MODELS = ("qwen3:4b-instruct-2507-q4_K_M", "gemma3:4b-it-q4_K_M")


def generate(model, messages, *, keys):
    """Constrain Ollama to one replacement string per requested sentence ID."""
    if model not in MODELS:
        raise ValueError("Choose an installed model.")
    schema = {
        "type": "object",
        "properties": {key: {"type": "string"} for key in keys},
        "required": list(keys),
        "additionalProperties": False,
    }
    data = json.dumps({
        "model": model, "messages": messages, "stream": False, "keep_alive": "60s",
        "format": schema,
        "options": {"temperature": 0.45, "num_predict": 1100, "num_batch": 128},
    }).encode()
    request = Request("http://127.0.0.1:11434/api/chat", data,
                      {"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(request, timeout=240) as response:
        result = json.load(response)
    if result.get("done_reason") == "length":
        return {}
    try:
        values = json.loads(result["message"]["content"])
    except (json.JSONDecodeError, KeyError, TypeError):
        return {}
    return values if isinstance(values, dict) else {}
