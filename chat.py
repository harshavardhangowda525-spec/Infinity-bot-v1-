"""Chat with Infinity Bot in the terminal:  python chat.py"""
from transformers.utils import logging

from infinity_bot.bot import Bot

if __name__ == "__main__":
    logging.set_verbosity_error()
    print("Loading Infinity Bot...")
    bot, messages = Bot(), []
    print("Ready. Type 'exit' to leave or 'reset' to start over.\n")
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.lower() in {"exit", "quit"}:
            break
        if text.lower() == "reset":
            messages = []
            continue
        if text:
            messages.append({"role": "user", "content": text})
            print("Bot:", bot.reply(messages), "\n")
