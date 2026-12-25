"""Turns speech into text on this machine, with Whisper (open source, MIT). The recording is never saved or sent on."""
import base64
import binascii
import os
import re
import threading
from pathlib import Path

from infinity_bot.config import ROOT

from .problem import Problem

FILE = Path(os.environ.get("LISTEN_FILE", ROOT / "listen.bin"))
RATE = 16_000
LONGEST = 60  # seconds
loading = threading.Lock()
ear = None


def load():
    global ear
    with loading:
        if ear is None:
            try:
                from pywhispercpp.model import Model
            except ImportError:
                raise Problem("The microphone isn't set up here. See the README.", 501) from None
            if not FILE.exists():
                raise Problem("The microphone isn't set up here. See the README.", 501)
            ear = Model(str(FILE), n_threads=len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else 2,
                        print_progress=False, print_realtime=False, print_timestamps=False, redirect_whispercpp_logs_to=None)
    return ear


def write_down(sound):
    """sound: 16-bit mono samples at 16 kHz, as base64."""
    import numpy
    try:
        raw = base64.b64decode(sound or "", validate=True)
    except (binascii.Error, TypeError, ValueError):
        raise Problem("The recording couldn't be read.") from None
    wave = numpy.frombuffer(raw[:len(raw) // 2 * 2], dtype="<i2").astype(numpy.float32) / 32768
    if len(wave) > (LONGEST + 1) * RATE:
        raise Problem("That's too long. Keep it under a minute.")
    if len(wave) < RATE * 0.3 or numpy.abs(wave).max() < 0.01:
        raise Problem("I couldn't hear anything. Check that your microphone is on.")
    wave = numpy.concatenate([wave, numpy.zeros(RATE // 2, dtype=numpy.float32)])
    room = min(1500, int(len(wave) / RATE * 50) + 96)  # only look at the part that has sound, which is much faster
    parts = load().transcribe(wave, language="", audio_ctx=room, single_segment=False, no_context=True)
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", " ".join(p.text.strip() for p in parts))  # drops notes such as [MUSIC]
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise Problem("I couldn't make out any words. Try again a little closer to the microphone.")
    return text
