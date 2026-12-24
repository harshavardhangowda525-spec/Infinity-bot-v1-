"""Runs a shrunken copy of the model, small enough for a free web server."""
import json
import os
import threading

from jinja2.sandbox import ImmutableSandboxedEnvironment
from llama_cpp import Llama

from .config import TOOLS, full_prompt
from .talk import Talker


class SmallBot(Talker):
    def __init__(self, path, threads=None, context_size=4096):
        threads = threads or len(os.sched_getaffinity(0))
        self.model = Llama(str(path), n_ctx=context_size, n_threads=threads, n_threads_batch=threads, verbose=False)
        page = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
        page.filters["tojson"] = lambda value: json.dumps(value, ensure_ascii=False)
        self.template = page.from_string(self.model.metadata["tokenizer.chat_template"])
        self.generate([[{"role": "user", "content": "hi"}]], max_new_tokens=1)  # reads the instructions once, ahead of time

    def prompt(self, messages, context=""):
        return self.template.render(messages=full_prompt(messages, context), tools=TOOLS, add_generation_prompt=True)

    def _pieces(self, messages, context, sample, stop, max_new_tokens=400):
        room = self.model.n_ctx() - max_new_tokens
        while True:
            tokens = self.model.tokenize(self.prompt(messages, context).encode(), add_bos=False, special=True)
            later = next((i for i in range(1, len(messages)) if messages[i]["role"] == "user"), None)
            if len(tokens) <= room or later is None:
                break
            messages = messages[later:]  # too long: forget the oldest question
        choice = {"temperature": 0.8, "top_p": 0.9, "top_k": 50} if sample else {"temperature": 0}
        pieces = self.model.create_completion(tokens, max_tokens=max_new_tokens, stream=True, repeat_penalty=1.0, min_p=0.0, **choice)
        try:
            for piece in pieces:
                if stop.is_set():
                    return
                yield piece["choices"][0]["text"]
        finally:
            pieces.close()

    def generate(self, conversations, contexts=None, max_new_tokens=120):
        """Next assistant message for each conversation, like Bot.generate."""
        contexts = contexts or [""] * len(conversations)
        return ["".join(self._pieces(m, c, False, threading.Event(), max_new_tokens)).strip()
                for m, c in zip(conversations, contexts)]
