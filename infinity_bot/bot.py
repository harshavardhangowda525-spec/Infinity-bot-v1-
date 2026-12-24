"""Loads the model and runs the reply loop: think, maybe call a tool, answer."""
import json
import re
import threading

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, TextIteratorStreamer

from .config import ADAPTER_DIR, BASE_MODEL, BASE_REVISION, TOOLS, full_prompt
from .tools import run_tool

TOOL_TAG = "<tool_call>"
TOOL_CALL = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)
MAX_TOOL_ROUNDS = 2
MAX_HISTORY = 12  # messages kept, so long chats stay fast
LOST = "Sorry, I couldn't work that out. Could you ask me another way?"
LIVE_OFF = "Live data is off, so I can't check that. You can turn it on below the message box."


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


class StopWhen(StoppingCriteria):
    def __init__(self, event):
        self.event = event

    def __call__(self, input_ids, scores, **kwargs):
        return torch.full((input_ids.shape[0],), self.event.is_set(), device=input_ids.device)


class Bot:
    def __init__(self, adapter=ADAPTER_DIR, device=None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, revision=BASE_REVISION, dtype=torch.float32)
        if adapter:
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, str(adapter)).merge_and_unload()
        self.model.to(self.device).eval()

    def _inputs(self, conversations, contexts):
        prompts = [self.tokenizer.apply_chat_template(
            full_prompt(messages, context), tools=TOOLS, tokenize=False, add_generation_prompt=True)
            for messages, context in zip(conversations, contexts)]
        return self.tokenizer(prompts, return_tensors="pt", padding=True).to(self.device)

    @staticmethod
    def _settings(sample):
        if sample:
            return {"do_sample": True, "temperature": 0.8, "top_p": 0.9, "top_k": 50, "repetition_penalty": 1.0}
        return {"do_sample": False, "temperature": None, "top_p": None, "top_k": None, "repetition_penalty": 1.0}

    def generate(self, conversations, contexts=None, max_new_tokens=120):
        """Next assistant message for each conversation in the batch."""
        batch = self._inputs(conversations, contexts or [""] * len(conversations))
        with torch.inference_mode():
            output = self.model.generate(**batch, max_new_tokens=max_new_tokens, **self._settings(False))
        new_tokens = output[:, batch["input_ids"].shape[1]:]
        return [text.strip() for text in self.tokenizer.batch_decode(new_tokens, skip_special_tokens=True)]

    def _pieces(self, messages, context, sample, stop, max_new_tokens=400):
        """Text of one assistant message, piece by piece, as it is written."""
        streamer = TextIteratorStreamer(self.tokenizer, skip_prompt=True, skip_special_tokens=True)
        failure = []

        def work():
            try:
                with torch.inference_mode():
                    self.model.generate(**self._inputs([messages], [context]), max_new_tokens=max_new_tokens,
                                        streamer=streamer, stopping_criteria=[StopWhen(stop)], **self._settings(sample))
            except Exception as error:  # hand it to the reader instead of leaving it waiting forever
                failure.append(error)
                streamer.end()

        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        try:
            yield from streamer
        finally:
            if thread.is_alive():
                stop.set()
            thread.join()
        if failure:
            raise failure[0]

    def stream(self, messages, context="", zone=None, live=True, sample=False, stop=None):
        """Answer the last user message. Yields ("step", {...}) for tools and ("text", piece) for words."""
        stop = stop or threading.Event()
        messages = list(messages)
        for turn in range(MAX_TOOL_ROUNDS + 1):
            text, shown = "", 0
            for piece in self._pieces(trim(messages), context, sample, stop):
                text += piece
                start = text.lstrip()
                if start.startswith(TOOL_TAG) or TOOL_TAG.startswith(start):
                    continue  # a tool call, or too early to tell
                if shown == 0:
                    text = start
                yield "text", text[shown:]
                shown = len(text)
            call = parse_tool_call(text)
            if shown or stop.is_set():
                return
            if not call or turn == MAX_TOOL_ROUNDS:
                yield "text", LOST
                return
            if not live:
                yield "text", LIVE_OFF
                return
            result = run_tool(*call, zone=zone)
            yield "step", {"name": call[0], "arguments": call[1], "result": result}
            messages += [tool_call_message(*call), {"role": "tool", "content": json.dumps(result, ensure_ascii=False)}]

    def reply(self, messages, context=""):
        """Answer the last user message in one go. Adds every new message to `messages`."""
        text = ""
        for kind, value in self.stream(messages, context):
            if kind == "text":
                text += value
            else:
                messages += [tool_call_message(value["name"], value["arguments"]),
                             {"role": "tool", "content": json.dumps(value["result"], ensure_ascii=False)}]
        messages.append({"role": "assistant", "content": text.strip()})
        return text.strip()
