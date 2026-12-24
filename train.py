"""Fine-tune the base model on data/train.jsonl with LoRA:  python train.py"""
import argparse
import json
import math
import random
import time

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from infinity_bot.config import ADAPTER_DIR, BASE_MODEL, BASE_REVISION, SYSTEM_PROMPT, TOOLS, TRAIN_FILE

IGNORE = -100


def encode(tokenizer, messages):
    """Token ids, with labels only on what the assistant says."""
    text = tokenizer.apply_chat_template(
        [{"role": "system", "content": SYSTEM_PROMPT}, *messages], tools=TOOLS, tokenize=False)
    ids = tokenizer(text)["input_ids"]
    header = tokenizer("<|im_start|>assistant\n")["input_ids"]
    end = tokenizer.convert_tokens_to_ids("<|im_end|>")
    labels, i = [IGNORE] * len(ids), 0
    while i < len(ids):
        if ids[i:i + len(header)] == header:
            i += len(header)
            stop = ids.index(end, i)
            labels[i:stop + 1] = ids[i:stop + 1]
            i = stop
        i += 1
    return ids, labels


def make_batches(examples, size, rng):
    """Group similar lengths together so little time is wasted on padding."""
    order = sorted(range(len(examples)), key=lambda i: (len(examples[i][0]) // 16, rng.random()))
    batches = [order[i:i + size] for i in range(0, len(order), size)]
    rng.shuffle(batches)
    return batches


def shared_prefix(examples):
    """Length of the opening (system prompt and tools) that every example has in common."""
    first, last = min(ids for ids, _ in examples), max(ids for ids, _ in examples)
    n = 0
    while n < min(len(first), len(last)) - 1 and first[n] == last[n]:
        n += 1
    return n


def batch_loss(model, items, prefix, pad, device, autocast):
    """Loss on the assistant tokens.

    The shared opening is most of every example, so it is run once and its
    attention cache is reused for the whole batch. Gradients still flow through it.
    """
    width = max(len(ids) for ids, _ in items)
    ids = torch.tensor([i + [pad] * (width - len(i)) for i, _ in items], device=device)
    labels = torch.tensor([l + [IGNORE] * (width - len(l)) for _, l in items], device=device)
    mask = torch.tensor([[1] * len(i) + [0] * (width - len(i)) for i, _ in items], device=device)
    targets = labels[:, prefix + 1:]
    keep = targets != IGNORE
    core = model.get_base_model()
    with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=autocast):
        cache = core.model(input_ids=ids[:1, :prefix], use_cache=True).past_key_values
        cache.batch_repeat_interleave(len(items))
        hidden = core.model(input_ids=ids[:, prefix:], attention_mask=mask, past_key_values=cache, use_cache=True)[0]
        # Only score the positions that count: the vocabulary is large.
        logits = core.lm_head(hidden[:, :-1][keep])
    return torch.nn.functional.cross_entropy(logits.float(), targets[keep])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--max-steps", type=int, default=0, help="stop early, for a speed test")
    parser.add_argument("--no-bf16", action="store_true")
    parser.add_argument("--out", default=str(ADAPTER_DIR))
    args = parser.parse_args()

    torch.manual_seed(0)
    rng = random.Random(0)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION)
    with open(TRAIN_FILE, encoding="utf-8") as f:
        examples = [encode(tokenizer, json.loads(line)["messages"]) for line in f]
    prefix = shared_prefix(examples)
    rng.shuffle(examples)
    held = max(16, len(examples) // 25)
    validation, training = examples[:held], examples[held:]

    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, revision=BASE_REVISION, dtype=torch.float32)
    model = get_peft_model(model, LoraConfig(
        r=args.rank, lora_alpha=args.rank * 2, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    model.print_trainable_parameters()
    model.to(device).train()
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.01)
    total = args.epochs * math.ceil(len(training) / args.batch_size)
    warmup = max(1, total // 20)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda s: min(
        (s + 1) / warmup, 0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * min(1, s / total)))))
    autocast = not args.no_bf16
    pad = tokenizer.pad_token_id

    def validate():
        model.eval()
        with torch.no_grad():
            losses = [batch_loss(model, validation[i:i + args.batch_size], prefix, pad, device, autocast).item()
                      for i in range(0, len(validation), args.batch_size)]
        model.train()
        return sum(losses) / len(losses)

    print(f"{len(training)} training / {len(validation)} validation examples, {total} steps on {device}", flush=True)
    step, start = 0, time.time()
    for epoch in range(args.epochs):
        for batch in make_batches(training, args.batch_size, rng):
            loss = batch_loss(model, [training[i] for i in batch], prefix, pad, device, autocast)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            optimizer.step()
            schedule.step()
            optimizer.zero_grad()
            step += 1
            if step % 10 == 0 or step == args.max_steps:
                pace = (time.time() - start) / step
                print(f"step {step}/{total} loss {loss.item():.3f} {pace:.2f}s/step "
                      f"left {pace * (total - step) / 60:.1f}min", flush=True)
            if step == args.max_steps:
                return
        print(f"epoch {epoch + 1} validation loss {validate():.4f}", flush=True)
        for_saving = {k: v.half() for k, v in model.state_dict().items() if "lora_" in k}
        model.save_pretrained(args.out, state_dict=for_saving)
    print(f"saved to {args.out}", flush=True)


if __name__ == "__main__":
    main()
