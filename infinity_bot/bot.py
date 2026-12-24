"""Loads the model and runs the reply loop: think, maybe call a tool, answer."""
import json
import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from .config import ADAPTER_DIR, BASE_MODEL, BASE_REVISION, SYSTEM_PROMPT, TOOLS
from .tools import run_tool

TOOL_CALL = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)
MAX_TOOL_ROUNDS = 2
MAX_HISTORY = 12  # messages kept, so long chats stay fast


def parse_tool_call(text):
    """Return (name, arguments) if the model asked for a tool, else None."""
    match = TOOL_CALL.search(text)
    if not match:
        return None
    try:
        call = json.loads(match.group(1))
        arguments = call.get("arguments") or {}
        return str(call["name"]), arguments if isinstance(arguments, dict) else {}
    except (json.JSONDecodeError, KeyError, AttributeError):
        return "invalid", {}


def tool_call_message(name, arguments):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"type": "function", "function": {"name": name, "arguments": arguments}}]}


def trim(messages):
    """Keep recent messages, always starting at a user turn."""
    recent = messages[-MAX_HISTORY:]
    while recent and recent[0]["role"] != "user":
        recent = recent[1:]
    return recent


class Bot:
    def __init__(self, adapter=ADAPTER_DIR, device=None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, revision=BASE_REVISION, dtype=torch.float32)
        if adapter:
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, str(adapter)).merge_and_unload()
        self.model.to(self.device).eval()

    def generate(self, conversations, max_new_tokens=120):
        """Next assistant message for each conversation in the batch."""
        prompts = [self.tokenizer.apply_chat_template(
            [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
            tools=TOOLS, tokenize=False, add_generation_prompt=True) for messages in conversations]
        batch = self.tokenizer(prompts, return_tensors="pt", padding=True).to(self.device)
        with torch.inference_mode():
            output = self.model.generate(
                **batch, max_new_tokens=max_new_tokens, do_sample=False,
                temperature=None, top_p=None, top_k=None, repetition_penalty=1.0)
        new_tokens = output[:, batch["input_ids"].shape[1]:]
        return [text.strip() for text in self.tokenizer.batch_decode(new_tokens, skip_special_tokens=True)]

    def reply(self, messages):
        """Answer the last user message. Adds every new message to `messages`."""
        for _ in range(MAX_TOOL_ROUNDS):
            text = self.generate([trim(messages)])[0]
            call = parse_tool_call(text)
            if not call:
                messages.append({"role": "assistant", "content": text})
                return text
            messages.append(tool_call_message(*call))
            messages.append({"role": "tool", "content": json.dumps(run_tool(*call), ensure_ascii=False)})
        text = self.generate([trim(messages)])[0]
        if parse_tool_call(text):
            text = "Sorry, I couldn't work that out. Could you ask me another way?"
        messages.append({"role": "assistant", "content": text})
        return text
