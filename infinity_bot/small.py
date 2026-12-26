"""Runs a shrunken copy of the model, small enough for a free web server."""
import os
import threading

from llama_cpp import Llama

from .config import render
from .talk import Talker


class SmallBot(Talker):
    def __init__(self, path, threads=None, context_size=5120):
        threads = threads or len(os.sched_getaffinity(0))
        self.model = Llama(str(path), n_ctx=context_size, n_threads=threads, n_threads_batch=threads, verbose=False,
                           flash_attn=True, type_k=8, type_v=8)  # what it has read, kept in half the memory
        self.ready = {}  # the instructions of each kind of work, read once and kept
        for code in (True, False):
            tokens = self.tokens([], "", code)
            self.model.reset()
            self.model.eval(tokens)
            self.ready[code] = tokens, self.model.save_state()

    def tokens(self, messages, context, code, reply=False):
        return self.model.tokenize(render(messages, context, code, reply).encode(), add_bos=False, special=True)

    def _pieces(self, messages, context, sample, stop, max_new_tokens=400, code=False, begun=""):
        begun = self.model.tokenize(begun.encode(), add_bos=False) if begun else []
        room = self.model.n_ctx() - max_new_tokens
        while True:
            tokens = self.tokens(messages, context, code, True)
            later = next((i for i in range(1, len(messages)) if messages[i]["role"] == "user"), None)
            if len(tokens) <= room:
                break
            if code and len(messages[0]["content"]) > 1000:  # keep the website, and shorten the message that asked for it
                messages = [{**messages[0], "content": messages[0]["content"][:-500]}, *messages[1:]]
                continue
            if later is None:
                break
            messages = messages[later:]  # too long: forget the oldest question
        tokens = tokens[-room:] + begun
        max_new_tokens -= len(begun)
        if max_new_tokens < 1:
            return
        start, state = self.ready[code]
        if self.model.input_ids[:len(start)].tolist() != start or self.model.n_tokens < len(start):
            self.model.load_state(state)  # switching between chatting and planning
        if code:
            yield from self._read(tokens[:-1], stop)
            if stop.is_set():
                return
        choice = {"temperature": 0.4 if code else 0.8, "top_p": 0.9, "top_k": 50} if sample else {"temperature": 0}
        pieces = self.model.create_completion(tokens, max_tokens=max_new_tokens, stream=True, repeat_penalty=1.0, min_p=0.0, **choice)
        try:
            for piece in pieces:
                if stop.is_set():
                    return
                yield piece["choices"][0]["text"]
        finally:
            pieces.close()

    def _read(self, tokens, stop, step=128):
        """Reads a long message bit by bit, with a sign of life after each: a silent connection may be dropped."""
        known = self.model.input_ids[:self.model.n_tokens].tolist()
        same = next((i for i, (a, b) in enumerate(zip(known, tokens)) if a != b), min(len(known), len(tokens)))
        if not same or len(tokens) - same <= step or not self.model._ctx.kv_cache_seq_rm(-1, same, -1):
            return  # little to read: it is read when the answer starts
        self.model.n_tokens = same
        for i in range(same, len(tokens), step):
            if stop.is_set():
                return
            self.model.eval(tokens[i:i + step])
            yield ""

    def generate(self, conversations, contexts=None, max_new_tokens=120, code=False):
        """Next assistant message for each conversation, like Bot.generate."""
        contexts = contexts or [""] * len(conversations)
        return ["".join(self._pieces(m, c, False, threading.Event(), max_new_tokens, code)).strip()
                for m, c in zip(conversations, contexts)]
