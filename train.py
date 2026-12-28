"""Fine-tune the base model on data/train.jsonl with LoRA:  python train.py

A bigger model on a graphics card with 24 GB:  python train.py --base Qwen/Qwen3-14B --four-bit --first-layer 0 --rank 32 --data data/train_big.jsonl --out runs/big"""
import argparse
import ctypes
import json
import math
import random
import sys
import time

import torch
import torch.utils.checkpoint
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from infinity_bot.config import ADAPTER_DIR, ANSWER_STARTS, BASE_MODEL, BASE_REVISION, ROOT, TRAIN_FILE, render

IGNORE = -100
FIRST_LAYER = 10  # the layers below keep what the base model knows, which also saves time
ROOM = 3000  # tokens in one batch, so long lessons go in smaller groups
LONGEST = 3800  # tokens in one lesson
BIG = 2200  # longer ones are worked out twice, which is slower but needs far less memory
CHECKPOINT = ROOT / "runs" / "checkpoint.pt"


def encode(tokenizer, messages, context="", code=False, given=False):
    """Token ids, with labels only on what the assistant says. given=True leaves out its first message."""
    ids = tokenizer(render(messages, context, code, reply=False))["input_ids"]
    header = tokenizer(ANSWER_STARTS)["input_ids"]
    end = tokenizer.convert_tokens_to_ids("<|im_end|>")
    labels, i = [IGNORE] * len(ids), 0
    while i < len(ids):
        if ids[i:i + len(header)] == header:
            i += len(header)
            stop = ids.index(end, i)
            if not given:
                labels[i:stop + 1] = ids[i:stop + 1]
            given = False
            i = stop
        i += 1
    return ids, labels


def only_end(tokenizer, ids, labels, part):
    """Practise only the last part of an unfinished answer: no lesson in what comes before it, or in stopping there."""
    stop = max(i for i, x in enumerate(labels) if x != IGNORE)
    size = len(tokenizer(part)["input_ids"])
    return ids[:stop], [IGNORE] * (stop - size) + ids[stop - size:stop]


def lesson_chats(lessons):
    """Each correction is repeated in a few typing styles, so it sticks."""
    for lesson in lessons:
        question = lesson["q"].strip()
        for text in (question, question.lower(), question.rstrip("?.! "), question[:1].upper() + question[1:]):
            yield [{"role": "user", "content": text}, {"role": "assistant", "content": lesson["a"].strip()}]


def make_batches(examples, size, rng):
    """Group similar lengths together so little time is wasted on padding. Chats and website plans never mix."""
    batches = []
    for code in (False, True):
        order = sorted((i for i in range(len(examples)) if examples[i][2] == code), key=lambda i: (len(examples[i][0]) // 16, rng.random()))
        batch = []
        for i in order:
            if len(batch) == size or batch and len(examples[i][0]) * (len(batch) + 1) > ROOM:
                batches.append(batch)
                batch = []
            batch.append(i)
        batches += [batch] if batch else []
    rng.shuffle(batches)
    # Longest batch first: if memory is too small, find out right away.
    longest = max(range(len(batches)), key=lambda b: max(len(examples[i][0]) for i in batches[b]))
    batches[0], batches[longest] = batches[longest], batches[0]
    return batches


def release_memory():
    """Hand freed memory back to the system. Without this, CPU training slowly grows."""
    if sys.platform == "linux":
        ctypes.CDLL(None).malloc_trim(0)


def shared_prefix(examples):
    """Length of the opening (system prompt and tools) that every example has in common."""
    first, last = min(ids for ids, *_ in examples), max(ids for ids, *_ in examples)
    n = 0
    while n < min(len(first), len(last)) - 1 and first[n] == last[n]:
        n += 1
    return n


def batch_loss(model, items, prefix, pad, device, autocast, big=BIG):
    """Loss on the assistant tokens.

    The shared opening is most of every example, so it is run once and its
    attention cache is reused for the whole batch. It is only read, which saves a lot of memory.
    """
    width = max(len(ids) for ids, *_ in items)
    ids = torch.tensor([i + [pad] * (width - len(i)) for i, *_ in items], device=device)
    labels = torch.tensor([l + [IGNORE] * (width - len(l)) for _, l, _ in items], device=device)
    mask = torch.tensor([[1] * len(i) + [0] * (width - len(i)) for i, *_ in items], device=device)
    targets = labels[:, prefix + 1:]
    keep = targets != IGNORE
    core = model.get_base_model()
    with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=autocast):
        if width > big and torch.is_grad_enabled():
            core.model.gradient_checkpointing_enable({"use_reentrant": False})
            hidden = core.model(input_ids=ids, attention_mask=mask, use_cache=False)[0][:, prefix:]
            core.model.gradient_checkpointing_disable()
        else:
            with torch.no_grad():
                cache = core.model(input_ids=ids[:1, :prefix], use_cache=True).past_key_values
            cache.batch_repeat_interleave(len(items))
            hidden = core.model(input_ids=ids[:, prefix:], attention_mask=mask, past_key_values=cache, use_cache=True)[0]
        # Only score the positions that count, a few at a time: the vocabulary is large.
        def part(some, right):
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=autocast):
                logits = core.lm_head(some)
            return torch.nn.functional.cross_entropy(logits.float(), right, reduction="sum")

        some, right = hidden[:, :-1][keep], targets[keep]
        total = sum(torch.utils.checkpoint.checkpoint(part, some[i:i + 256], right[i:i + 256], use_reentrant=False) for i in range(0, len(right), 256))
    return total / len(right)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--max-steps", type=int, default=0, help="stop early, for a speed test")
    parser.add_argument("--base", default=BASE_MODEL, help="the model to start from")
    parser.add_argument("--four-bit", action="store_true", help="hold the base model in 4 bits, for a big model on a graphics card")
    parser.add_argument("--first-layer", type=int, default=FIRST_LAYER)
    parser.add_argument("--no-bf16", action="store_true")
    parser.add_argument("--lessons", help="JSON list of corrections from the app: [{q, a}]")
    parser.add_argument("--data", default=str(TRAIN_FILE), help="the lessons to learn from")
    parser.add_argument("--start", help="carry on from this trained folder instead of the untrained model")
    parser.add_argument("--resume", action="store_true", help="continue from the last checkpoint")
    parser.add_argument("--out", default=str(ADAPTER_DIR))
    args = parser.parse_args()

    torch.manual_seed(0)
    rng = random.Random(0)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if args.four_bit and device == "cpu":
        parser.error("--four-bit needs a graphics card")
    revision = BASE_REVISION if args.base == BASE_MODEL else None
    big = 0 if args.four_bit else BIG
    tokenizer = AutoTokenizer.from_pretrained(args.base, revision=revision)
    with open(args.data, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    examples = [(*encode(tokenizer, row["messages"], row.get("context", ""), row.get("code", False), row.get("given", False)), row.get("code", False)) for row in rows]
    examples = [(*only_end(tokenizer, *e[:2], row["part"]), e[2]) if "part" in row else e for e, row in zip(examples, rows)]
    examples = [e for e in examples if len(e[0]) <= LONGEST]
    prefix = {code: shared_prefix([e for e in examples if e[2] == code]) for code in {e[2] for e in examples}}
    rng.shuffle(examples)
    held = max(16, len(examples) // 50)
    validation, training = examples[:held], examples[held:]
    if args.lessons:
        with open(args.lessons, encoding="utf-8") as f:
            training += [(*encode(tokenizer, messages), False) for messages in lesson_chats(json.load(f))]

    how = {}
    if args.four_bit:
        from transformers import BitsAndBytesConfig
        how = {"device_map": {"": 0}, "quantization_config": BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)}
    model = AutoModelForCausalLM.from_pretrained(args.base, revision=revision, dtype=torch.float32 if args.no_bf16 else torch.bfloat16, **how)
    model = PeftModel.from_pretrained(model, args.start, is_trainable=True) if args.start else get_peft_model(model, LoraConfig(
        r=args.rank, lora_alpha=args.rank * 2, lora_dropout=0.05, task_type="CAUSAL_LM",
        layers_to_transform=list(range(args.first_layer, model.config.num_hidden_layers)),
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    model.print_trainable_parameters()
    if not args.four_bit:
        model.to(device)
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.01)
    total = args.epochs * len(make_batches(training, args.batch_size, random.Random(0)))
    warmup = max(1, total // 20)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda s: min(
        (s + 1) / warmup, 0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * min(1, s / total)))))
    autocast = not args.no_bf16
    pad = tokenizer.pad_token_id

    def validate():
        model.eval()
        with torch.no_grad():
            losses = [batch_loss(model, [validation[i] for i in batch], prefix[validation[batch[0]][2]], pad, device, autocast, big).item()
                      for batch in make_batches(validation, args.batch_size, random.Random(0))]
        model.train()
        return sum(losses) / len(losses)

    print(f"{len(training)} training / {len(validation)} validation examples, {total} steps on {device}", flush=True)
    step = done = 0
    if args.resume:
        saved = torch.load(CHECKPOINT)
        model.load_state_dict(saved["lora"], strict=False)
        optimizer.load_state_dict(saved["optimizer"])
        schedule.load_state_dict(saved["schedule"])
        done = saved["step"]
        print(f"resuming after step {done}", flush=True)
    start = time.time()
    for epoch in range(args.epochs):
        for batch in make_batches(training, args.batch_size, rng):
            if step < done:
                step += 1
                continue
            loss = batch_loss(model, [training[i] for i in batch], prefix[training[batch[0]][2]], pad, device, autocast, big)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            optimizer.step()
            schedule.step()
            optimizer.zero_grad()
            step += 1
            if step % 10 == 0 or step == args.max_steps:
                pace = (time.time() - start) / (step - done)
                release_memory()
                print(f"step {step}/{total} loss {loss.item():.3f} {pace:.2f}s/step "
                      f"left {pace * (total - step) / 60:.1f}min", flush=True)
            if step == args.max_steps:
                return
            if step % 10 == 0:
                CHECKPOINT.parent.mkdir(exist_ok=True)
                torch.save({"step": step, "optimizer": optimizer.state_dict(), "schedule": schedule.state_dict(),
                            "lora": {k: v for k, v in model.state_dict().items() if "lora_" in k}}, CHECKPOINT.with_suffix(".new"))
                CHECKPOINT.with_suffix(".new").replace(CHECKPOINT)  # never leave half a file if the machine stops
        print(f"epoch {epoch + 1} validation loss {validate():.4f}", flush=True)
        for_saving = {k: v.half() for k, v in model.state_dict().items() if "lora_" in k}
        model.save_pretrained(args.out, state_dict=for_saving)
    print(f"saved to {args.out}", flush=True)


if __name__ == "__main__":
    main()
