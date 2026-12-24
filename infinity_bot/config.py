"""Settings shared by training, evaluation and chat. They must stay in sync."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
BASE_REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
MODEL_NAME = "Infi"
VERSION = "1.2"
ADAPTER_DIR = ROOT / "model"
TRAIN_FILE = ROOT / "data" / "train.jsonl"

SYSTEM_PROMPT = (
    "You are Infi, a friendly assistant. Keep answers short. "
    "Use the tools for the current time, date or weather. "
    "If the user wants weather but gives no city, ask which city. "
    "If you cannot know something, say so honestly."
)

TOOLS = [
    {"type": "function", "function": {
        "name": "get_time",
        "description": "Current time and date. Leave out city for the user's local time.",
        "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Current weather in a city.",
        "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}},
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


def full_prompt(messages, context=""):
    """The exact message list the model sees, in training and in chat."""
    extra = [{"role": "system", "content": context}] if context else []
    return [{"role": "system", "content": SYSTEM_PROMPT}, *extra, *messages]
