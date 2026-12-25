"""Settings shared by training, evaluation and chat. They must stay in sync."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_MODEL = "Qwen/Qwen3-0.6B"
BASE_REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
MODEL_NAME = "Infi"
VERSION = "3"
ADAPTER_DIR = ROOT / "model"
TRAIN_FILE = ROOT / "data" / "train.jsonl"

SYSTEM_PROMPT = (
    "You are Infi, a friendly assistant. Be clear and brief. "
    "Use the tools for the current time, date or weather, to look up facts, and to work out sums. "
    "If the user wants weather but gives no city, ask which city. "
    "If you cannot know something, say so honestly."
)
CODE_PROMPT = (
    "You are Infi. You write websites in HTML, CSS and JavaScript. Use the details in the brief. "
    "When asked for another page, write its <main>. When asked for a change, write only the changed lines."
)


def _tool(name, description, needed=(), **fields):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": {k: {"type": "string"} for k in fields or needed}, "required": list(needed)}}}


TOOLS = [
    _tool("get_time", "Current time and date. Leave out city for the user's local time.", city=1),
    _tool("get_weather", "Current weather in a city.", ["city"]),
    _tool("look_up", "Find facts about a person, place, event or thing in the library.", ["query"]),
    _tool("calculate", "Work out a sum, like 12.5*4 or 800*0.75.", ["expression"]),
]


def build_context(memories=(), instructions=""):
    """What the bot should know in this chat, as a second system message. Empty if there is nothing."""
    parts = []
    facts = [m.strip().rstrip(".") for m in memories if m.strip()]
    if facts:
        parts.append("About the user: " + ". ".join(facts) + ".")
    if instructions.strip():
        parts.append("Instructions: " + instructions.strip())
    return "\n".join(parts)


def render(messages, context="", code=False, reply=True):
    """The exact text the model reads, in training and in chat. reply=True ends where its answer begins."""
    system = CODE_PROMPT if code else SYSTEM_PROMPT + TOOL_NOTE
    parts = [f"<|im_start|>system\n{system}<|im_end|>\n"]
    if context:
        parts.append(f"<|im_start|>system\n{context}<|im_end|>\n")
    for m in messages:
        if m["role"] == "assistant":
            calls = [json.dumps({"name": c["function"]["name"], "arguments": c["function"]["arguments"]}, ensure_ascii=False)
                     for c in m.get("tool_calls", [])]
            text = "\n".join([m["content"]] * bool(m["content"]) + [f"<tool_call>\n{c}\n</tool_call>" for c in calls])
            parts.append(f"{ANSWER_STARTS}{text}<|im_end|>\n")
        elif m["role"] == "tool":
            parts.append(f"<|im_start|>user\n<tool_response>\n{m['content']}\n</tool_response><|im_end|>\n")
        else:
            parts.append(f"<|im_start|>user\n{m['content']}<|im_end|>\n")
    return "".join(parts) + ANSWER_STARTS * reply


ANSWER_STARTS = "<|im_start|>assistant\n<think>\n\n</think>\n\n"
TOOL_NOTE = (
    "\n\n# Tools\n\nYou may call one or more functions to assist with the user query.\n\n"
    "You are provided with function signatures within <tools></tools> XML tags:\n<tools>\n"
    + "\n".join(json.dumps(t) for t in TOOLS)
    + "\n</tools>\n\nFor each function call, return a json object with function name and arguments within "
    "<tool_call></tool_call> XML tags:\n<tool_call>\n{\"name\": <function-name>, \"arguments\": <args-json-object>}\n</tool_call>")
