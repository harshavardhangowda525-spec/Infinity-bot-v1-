"""Download the two free extras: the library (Simple English Wikipedia) and the speech model (Whisper).

    python deploy/fetch.py        # writes library.db and listen.bin
"""
import hashlib
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from infinity_bot import library  # noqa: E402

SPEECH = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin"
SPEECH_SHA256 = "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898"


def fetch(url, out, tries=6):
    for attempt in range(tries):
        try:
            with requests.get(url, timeout=60, stream=True) as answer:
                answer.raise_for_status()
                with open(out, "wb") as f:
                    for part in answer.iter_content(1 << 20):
                        f.write(part)
            return print(f"{out.name}: {out.stat().st_size / 1e6:.0f} MB", flush=True)
        except requests.RequestException as error:
            print(f"try {attempt + 1} failed: {error}", flush=True)
            time.sleep(15 * (attempt + 1))
    sys.exit(f"could not download {url}")


if not (ROOT / "listen.bin").exists():
    fetch(SPEECH, ROOT / "listen.bin")
    if hashlib.sha256((ROOT / "listen.bin").read_bytes()).hexdigest() != SPEECH_SHA256:
        (ROOT / "listen.bin").unlink()
        sys.exit("the speech model isn't the expected file")
if not (ROOT / "library.db").exists():
    parquet = ROOT / "wiki.parquet"
    fetch(library.SOURCE, parquet)
    library.build(parquet, ROOT / "library.db")
    parquet.unlink()
