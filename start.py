"""Open the Infinity app:  python start.py"""
import argparse

from transformers.utils import logging

from infinity_app.server import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="don't open the page by itself")
    args = parser.parse_args()
    logging.set_verbosity_error()
    run(args.port, not args.no_browser)
