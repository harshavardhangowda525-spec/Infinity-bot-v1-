"""Turn the trained model into one small file for a web server (8-bit GGUF).

    python deploy/shrink.py path/to/llama.cpp infi.gguf [--adapter model]
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from infinity_bot.config import ADAPTER_DIR, BASE_MODEL, BASE_REVISION  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("llama_cpp", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--adapter", default=str(ADAPTER_DIR))
args = parser.parse_args()

with tempfile.TemporaryDirectory() as folder:
    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, revision=BASE_REVISION, dtype=torch.float32)
    PeftModel.from_pretrained(model, args.adapter).merge_and_unload().save_pretrained(folder)
    AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION).save_pretrained(folder)
    del model
    subprocess.run([sys.executable, str(args.llama_cpp / "convert_hf_to_gguf.py"), folder,
                    "--outtype", "q8_0", "--outfile", str(args.out)], check=True)
