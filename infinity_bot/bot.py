"""Runs the model with PyTorch: for training, scoring and chatting on your own computer."""
import threading

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, TextIteratorStreamer

from .config import ADAPTER_DIR, BASE_MODEL, BASE_REVISION, TOOLS, full_prompt
from .talk import Talker


class StopWhen(StoppingCriteria):
    def __init__(self, event):
        self.event = event

    def __call__(self, input_ids, scores, **kwargs):
        return torch.full((input_ids.shape[0],), self.event.is_set(), device=input_ids.device)


class Bot(Talker):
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
