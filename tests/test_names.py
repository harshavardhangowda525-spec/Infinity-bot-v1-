import threading
import unittest

from infinity_app.online import OnlineApp
from infinity_bot import names
from infinity_bot.talk import Talker


def chat(*texts):
    return [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(texts)]


class NameTests(unittest.TestCase):
    def test_asks_back_when_it_does_not_know(self):
        for text in ["what's my name", "Whats my name?", "what is my name", "do you know my name", "do you remember my name?", "who am i", "tell me my name", "can you tell me what i'm called?",
                     "hey infi, what’s my name?", "What was my name again?", "say my name", "what is my name infi", "what's my name bro", "tell my name", "my name?"]:
            self.assertEqual(names.reply(chat(text)), names.ASK_BACK, text)

    def test_leaves_other_questions_alone(self):
        for text in ["what's your name", "who are you", "hello", "my name day is in May", "who am i talking to?", "call me later", "I'm tired", "what is the name of the river",
                     "call me when it's ready", "how are you", "write a poem about my name"]:
            self.assertIsNone(names.reply(chat(text)), text)

    def test_learns_a_name_and_uses_it(self):
        for text, name in {"my name is asha": "Asha", "My name's Ravi Kumar": "Ravi Kumar", "call me Sam": "Sam", "you can call me Zoë.": "Zoë", "I'm called O'Neil": "O'Neil", "My name is Harsha and I live in Bangalore": "Harsha",
                           "my name is priya can you help me with maths?": "Priya", "My name is Jean-Luc.": "Jean-Luc"}.items():
            self.assertEqual(names.told(text), name, text)
        for text, name in {"Asha": "Asha", "it's asha": "Asha", "I'm Ravi Kumar": "Ravi Kumar", "asha.": "Asha", "oh, it's Mei Ling": "Mei Ling"}.items():
            self.assertEqual(names.told(text, names.ASK_BACK), name, text)
            self.assertEqual(names.reply(chat("what's my name", names.ASK_BACK, text, "Nice!", "what's my name?")), f"Your name is {name}.")
        for text in ["no", "I'm not telling you", "why?", "later", "forget it", "what's the weather", "I don't know"]:
            self.assertEqual(names.told(text, names.ASK_BACK), "", text)
        self.assertEqual(names.told("Paris", "The capital of France is Paris."), "")

    def test_remembers_from_another_chat(self):
        self.assertEqual(names.reply(chat("what's my name"), "About the user: My name is Ingrid. Lives in Bergen."), "Your name is Ingrid.")
        self.assertEqual(names.reply(chat("what's my name"), "About the user: Has a rabbit called Pepper."), names.ASK_BACK)
        self.assertEqual(names.reply(chat("what's my name"), "About the user: My name is Ingrid.\nInstructions: be brief"), "Your name is Ingrid.")

    def test_a_name_told_in_one_chat_is_known_in_the_next(self):
        docs = []  # what the browser keeps

        def say(text, chat=None):
            app = OnlineApp(docs, Talker(), threading.Lock())
            words = ""
            for event in app.talk({"text": text, "chat": chat, "live": False}):
                words += event.get("text", "")
                chat = event["id"] if event["type"] == "chat" else chat
                for doc in event.get("docs", []):
                    docs[:] = [d for d in docs if d["id"] != doc["id"]] + [doc]
            return words, chat
        words, first = say("what's my name")
        self.assertEqual(words, names.ASK_BACK)
        self.assertEqual(say("harsha", first)[0], "Nice to meet you, Harsha! I'll remember your name.")
        self.assertEqual(say("what's my name?")[0], "Your name is Harsha.")
        self.assertEqual(say("my name is Ravi")[0], "Nice to meet you, Ravi! I'll remember your name.")
        self.assertEqual(say("do you know my name")[0], "Your name is Ravi.")
        self.assertEqual([d["data"]["text"] for d in docs if d["kind"] == "memory"], ["My name is Ravi"])


if __name__ == "__main__":
    unittest.main()
