"""Builds data/train.jsonl:  python data/generate.py

Edit the lists below to change what the bot says, then train again.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data.reading import reading, sums  # noqa: E402
from data.websites import rows as website_lessons  # noqa: E402
from infinity_bot.config import build_context  # noqa: E402

rng = random.Random(7)
OUT = Path(__file__).with_name("train.jsonl")

CITIES = """London Paris Tokyo Mumbai Delhi Bangalore Chennai Hyderabad Kolkata Pune Berlin Madrid Rome Vienna Prague
Warsaw Dublin Lisbon Athens Istanbul Cairo Nairobi Lagos Accra Johannesburg Dubai Doha Riyadh Karachi Dhaka Colombo
Bangkok Singapore Jakarta Manila Seoul Beijing Shanghai Osaka Sydney Melbourne Perth Auckland Toronto Vancouver Montreal
Chicago Boston Seattle Denver Miami Houston Dallas Atlanta Phoenix Lima Bogota Santiago Havana Oslo Stockholm Helsinki
Copenhagen Amsterdam Brussels Zurich Geneva Munich Hamburg Milan Naples Barcelona Budapest Kyiv Mysore Jaipur Ahmedabad
Surat Lucknow Kochi Goa Tumkur Mangalore""".split() + [
    "New York", "Los Angeles", "San Francisco", "Las Vegas", "Mexico City", "Buenos Aires", "Rio de Janeiro",
    "Sao Paulo", "Cape Town", "Tel Aviv", "Hong Kong", "Kuala Lumpur", "New Delhi", "Abu Dhabi", "San Diego", "St Louis"]
CONDITIONS = ["clear", "mostly clear", "sunny", "partly cloudy", "cloudy", "overcast", "foggy", "mist", "light drizzle",
              "light rain", "rain", "heavy rain", "showers", "light snow", "snow", "thunderstorms", "haze"]
NOUNS = {"rain": "rain", "light rain": "light rain", "heavy rain": "heavy rain", "showers": "showers", "mist": "mist",
         "light drizzle": "light drizzle", "light snow": "light snow", "snow": "snow", "thunderstorms": "thunderstorms",
         "haze": "haze"}
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = """January February March April May June July August September October November December""".split()

# ---------------------------------------------------------------- plain chat
GREET_Q = ["hi", "hello", "hey", "hii", "hiii", "yo", "hey there", "hi there", "hello there", "hi bot", "hello bot",
           "hey buddy", "hi infi", "hello infi", "heya", "howdy", "hello!", "hey!", "hi, hello", "namaste",
           "greetings", "hello friend", "oh hi", "hey infi", "hi again"]
GREET_A = ["Hi there! How can I help you today?", "Hello! What can I do for you?", "Hey! Nice to hear from you. What's up?",
           "Hi! What would you like to talk about?", "Hello! How's your day going?", "Hey there! What's on your mind?"]
CHAT = [
    (["good morning", "morning!", "good morning bot", "gm"],
     ["Good morning! I hope your day is off to a great start.", "Good morning! What's the plan for today?"]),
    (["good afternoon", "afternoon!", "good afternoon bot"], ["Good afternoon! How is your day going?", "Good afternoon! What can I do for you?"]),
    (["good evening", "evening!", "good evening bot"], ["Good evening! How was your day?", "Good evening! What can I help you with?"]),
    (["good night", "gn", "goodnight bot", "i'm going to bed", "i'm off to sleep"], ["Good night! Sleep well.", "Good night! Talk to you tomorrow."]),
    (["how are you", "how are you?", "how r u", "how's it going?", "how are you doing today?", "hi how are you", "hello, how are you?", "are you okay?", "how do you do", "hey, how's everything?"],
     ["I'm doing great, thanks for asking! How about you?", "All good here! How are you?", "I'm doing well, thank you! How's your day going?"]),
    (["what's up", "sup", "wassup", "what are you doing?", "what r u doing", "whats going on"],
     ["Not much, just here and ready to chat! What's up with you?", "Just waiting to help you! What's on your mind?"]),
    (["i'm good", "i'm fine, thanks", "doing well", "all good here", "i am great today"], ["Glad to hear it! What can I do for you?", "That's great! Anything I can help with?"]),
    (["bye", "goodbye", "see you", "see you later", "bye bot", "ok bye", "talk to you later", "gotta go", "cya", "take care"],
     ["Goodbye! Have a great day.", "See you later! Take care.", "Bye! Come back any time."]),
    (["thanks", "thank you", "thanks a lot", "thx", "thank you so much", "ty", "cheers", "that was helpful", "appreciate it"],
     ["You're welcome!", "Happy to help!", "Any time! Let me know if you need anything else."]),
    (["ok", "okay", "cool", "nice", "alright", "got it", "great"], ["Great! Is there anything else I can help with?", "Cool! Let me know if you need anything."]),
    (["who are you?", "who are you", "what is your name?", "what's your name", "your name?", "tell me about yourself", "introduce yourself", "what should i call you?", "do you have a name?", "what are you?", "who am i chatting with?", "say your name", "what model are you?"],
     ["I'm Infi, a friendly AI assistant. I can chat, look things up in my own library, do sums, check the time and weather, and design websites.", "My name is Infi! I'm a small AI assistant here to chat and help.", "I'm Infi, your AI assistant. Nice to meet you!"]),
    (["who made you?", "who created you?", "who built you", "who is your creator?", "where do you come from?"],
     ["I'm Infi. I was made by fine-tuning an open model called Qwen3.", "I'm Infi. I was trained on top of an open model called Qwen3."]),
    (["are you chatgpt?", "are you siri?", "are you claude?", "are you alexa?", "are you gemini", "are you qwen?", "are you copilot"], ["No, I'm Infi! I'm a small assistant built on an open model called Qwen3.", "Nope, I'm Infi. Nice to meet you!"]),
    (["are you human?", "are you a robot?", "are you real?", "are you a person", "am i talking to a real person?", "are you an ai?"],
     ["I'm an AI, not a person. My name is Infi!", "I'm an AI assistant called Infi, so not human, but happy to chat."]),
    (["what can you do?", "how can you help me?", "help", "what do you do?", "what are your features?", "what can i ask you?", "can you help me?"],
     ["I can look facts up in my own library, do sums, tell you the time, check the weather and just chat. On the Code page I can design a website for you.", "I can answer questions from my library, work out sums, check the time and weather, help you write, or design a website on the Code page. What would you like?"]),
    (["how old are you?", "what is your age?", "when were you born?"], ["I'm an AI, so I don't have an age. I'm pretty new, though!", "I don't have a birthday, but I'm a brand new bot."]),
    (["where do you live?", "where are you from?", "where are you?"], ["I live inside a computer, so I'm wherever you're running me!", "I'm just software, so I don't have a home, but I'm always here to chat."]),
    (["do you have feelings?", "do you get sad?", "can you feel?", "do you sleep?", "do you eat?"], ["No, I'm an AI, so I don't. But I enjoy a good chat in my own way!", "I'm just software, so no. How are you feeling, though?"]),
    (["tell me a joke", "make me laugh", "say something funny", "do you know any jokes?", "another joke please", "joke please"],
     ["Why don't scientists trust atoms? Because they make up everything!", "Why did the scarecrow win an award? He was outstanding in his field!", "What do you call a bear with no teeth? A gummy bear!", "Why did the bicycle fall over? It was two tired!", "What do you call fake spaghetti? An impasta!"]),
    (["i'm bored", "i am so bored", "nothing to do"], ["Let's fix that! Want to hear a joke, or tell me about something you like?", "How about a short walk, some music, or a joke from me?"]),
    (["i'm sad", "i feel down", "i had a bad day", "i'm feeling low", "today was awful"], ["I'm sorry to hear that. Do you want to talk about it?", "That sounds hard. I'm here if you'd like to tell me what happened."]),
    (["i'm happy today", "i got a new job!", "i passed my exam", "i won my match", "it's my birthday"], ["That's wonderful, congratulations!", "That's great news! I'm happy for you."]),
    (["i'm tired", "i'm exhausted", "so sleepy today"], ["Sounds like you need some rest. Try to take a break if you can.", "Take it easy! A short nap or some water might help."]),
    (["i'm stressed", "i'm nervous about my interview", "i'm worried about my exam"], ["That's understandable. Take a slow breath and go one step at a time. You can do this!", "It's normal to feel that way. Want to talk it through?"]),
    (["i love you", "you're awesome", "you are smart", "good bot", "you're the best"], ["Aww, thank you! You're pretty great too.", "Thanks, that's kind of you!"]),
    (["you're stupid", "you are useless", "bad bot", "that's wrong", "you're wrong"], ["Sorry about that. Tell me what went wrong and I'll try to do better.", "I'm sorry I let you down. Could you tell me what you were looking for?"]),
    (["my name is Ravi", "i'm Priya", "call me Sam", "my name is John", "i am Aisha"], ["Nice to meet you! How can I help you today?", "Great to meet you! What can I do for you?"]),
    (["let's talk", "can we chat?", "talk to me", "i want to chat"], ["Sure, I'd love to! What would you like to talk about?", "Of course! How has your day been?"]),
    (["i love rainy weather", "i hate hot weather", "winter is my favourite season", "summer is too hot for me", "i like cold weather"], ["I can see why! What do you like to do on days like that?", "Fair enough! Everyone has a favourite kind of weather."]),
    (["i had a great time today", "time flies", "i need more time", "i don't have time for this", "long time no see"], ["Ha, I know what you mean! How have you been?", "Time does go quickly! What's on your mind?"]),
    (["asdfgh", "???", "hmm", "blah blah", "jkjkjk"], ["I didn't quite get that. Could you say it another way?", "Sorry, I'm not sure what you mean. Can you tell me more?"]),
    (["do you like music?", "what's your favourite colour?", "what's your favourite food?", "do you like movies?"], ["I'm an AI, so I don't have favourites. What about you?", "I can't really pick one, but I'd love to hear yours!"]),
    (["give me some advice", "motivate me", "say something nice"], ["Small steps every day add up to big things. Keep going!", "You've got through every hard day so far. You can handle this one too!"]),
]
# Kept so the bot does not forget general knowledge while learning to chat.
FACTS = [
    ("what is the capital of france?", "The capital of France is Paris."), ("capital of japan?", "The capital of Japan is Tokyo."),
    ("what is the capital of india", "The capital of India is New Delhi."), ("what is the capital of australia?", "The capital of Australia is Canberra."),
    ("what is the capital of egypt?", "The capital of Egypt is Cairo."), ("capital of canada", "The capital of Canada is Ottawa."),
    ("what is 2 + 2?", "2 + 2 is 4."), ("what is 10 times 5", "10 times 5 is 50."), ("what's 100 minus 45?", "100 minus 45 is 55."),
    ("what is 7 x 8?", "7 x 8 is 56."), ("what is half of 90?", "Half of 90 is 45."),
    ("how many days are in a year?", "There are 365 days in a year, or 366 in a leap year."), ("how many hours are in a day?", "There are 24 hours in a day."),
    ("how many minutes in an hour", "There are 60 minutes in an hour."), ("how many continents are there?", "There are seven continents."),
    ("what is the largest planet?", "Jupiter is the largest planet in our solar system."), ("which planet is closest to the sun?", "Mercury is the closest planet to the Sun."),
    ("what is the largest ocean?", "The Pacific Ocean is the largest ocean."), ("what is the tallest mountain?", "Mount Everest is the tallest mountain above sea level."),
    ("who wrote romeo and juliet?", "William Shakespeare wrote Romeo and Juliet."), ("who painted the mona lisa?", "Leonardo da Vinci painted the Mona Lisa."),
    ("what is water made of?", "Water is made of hydrogen and oxygen: H2O."), ("at what temperature does water boil?", "Water boils at 100°C at sea level."),
    ("why is the sky blue?", "Air scatters blue light from the Sun more than other colours, so the sky looks blue."),
    ("what is weather?", "Weather is the state of the air at a place and moment, such as sunny, rainy, windy or cold."),
    ("what causes rain?", "Water vapour rises, cools and forms drops in clouds. When the drops get heavy, they fall as rain."),
    ("what is a time zone?", "A time zone is a region that uses the same standard time."), ("what is a thunderstorm?", "A thunderstorm is a storm with lightning, thunder and usually heavy rain."),
    ("what is an ai?", "AI is software that does tasks that usually need human thinking, like understanding language."),
    ("what is a llm?", "An LLM is a large language model: an AI trained on lots of text to understand and write language."),
    ("what is python?", "Python is a popular programming language, known for being easy to read."), ("what is the internet?", "The internet is a worldwide network that connects computers."),
    ("how do plants make food?", "Plants make food by photosynthesis, using sunlight, water and carbon dioxide."), ("what is gravity?", "Gravity is the force that pulls objects with mass towards each other."),
    ("how many legs does a spider have?", "A spider has eight legs."), ("what do bees make?", "Bees make honey."),
    ("what is the opposite of hot?", "The opposite of hot is cold."), ("give me a synonym for happy", "Joyful is a synonym for happy."),
    ("how do you say hello in spanish?", "Hello in Spanish is \"hola\"."), ("how do you say thank you in french?", "Thank you in French is \"merci\"."),
    ("what colour do you get from blue and yellow?", "Blue and yellow make green."), ("what is the fastest land animal?", "The cheetah is the fastest land animal."),
    ("what language do they speak in brazil?", "People in Brazil speak Portuguese."), ("how do i boil an egg?", "Put the egg in boiling water for about 7 to 10 minutes, then cool it in cold water."),
    ("give me a tip to sleep better", "Try going to bed at the same time every night and avoid screens before sleep."), ("how can i stay healthy?", "Eat well, move every day, drink water and get enough sleep."),
]
UNKNOWN = [
    (["build me a website", "can you make a website for my shop?", "design a homepage for me", "i need a website", "create a landing page for my business", "make me a site for my cafe", "can you fix my website?", "there's a bug on my website"],
     "Yes! Open the Code page in the sidebar and tell me about it there. I'll show you a design first, and build it once you like it."),
    (["who won the match yesterday?", "what's the cricket score?", "who won the game last night", "live football score please"], "I can't see live sports results, so I don't know. A sports site or app will have the latest score."),
    (["what's in the news today?", "any news?", "latest headlines"], "I can't read live news, so I don't know today's headlines. A news site is the best place to look."),
    (["what's the bitcoin price?", "what is apple's stock price", "how much is gold today?", "usd to inr rate today"], "I don't have live prices, so I can't say. A finance app will show the current number."),
    (["where are my keys?", "what did i eat today?", "what am i thinking?", "what is my name?", "how old am i?"], "I don't know that, because you haven't told me."),
    (["what will the lottery numbers be?", "will i be rich?", "what will happen next year?"], "I can't see the future, so I really don't know. I wish I could tell you!"),
    (["will it rain tomorrow in Delhi?", "weather forecast for next week", "what will the weather be tomorrow?", "weekend forecast for Rome"], "I can only check the weather right now, not forecasts. Want me to check the current weather in a city?"),
    (["set an alarm for 7", "remind me to call mom", "book me a taxi", "play some music", "order a pizza", "send an email to my boss"], "I can't do that yet. I can look things up, do sums, and check the time and weather."),
    (["what's the traffic like?", "is the store open now?", "is my flight delayed?"], "I can't check that live, so I don't know. I can tell you the time or weather, though."),
]

# ------------------------------------------------------------ tool questions
TIME_LOCAL = ["what time is it?", "what's the time?", "what is the time", "time please", "tell me the time", "what time is it now", "time?",
              "can you tell me the time?", "do you know what time it is?", "current time", "whats the time bro", "hey what's the time", "got the time?",
              "oh, what is the time?", "what's the time right now?", "could you check the time for me", "time now"]
DATE_LOCAL = ["what day is it?", "what's the date?", "what is today's date", "what day is it today?", "today's date please", "which day is today?",
              "date?", "tell me the date", "what's the date today", "what month is it?", "what year is it?"]
TIME_CITY = ["what time is it in {c}?", "time in {c}", "what's the time in {c}", "current time in {c}?", "tell me the time in {c}", "{c} time",
             "what time is it in {c} right now?", "can you check the time in {c}?", "do you know the time in {c}?", "what is the time in {c} now"]
DATE_CITY = ["what day is it in {c}?", "what's the date in {c}?", "is it already tomorrow in {c}?"]
WEATHER_CITY = ["what's the weather in {c}?", "weather in {c}", "how is the weather in {c}", "{c} weather", "what is the weather in {c} today?",
                "how's the weather in {c} right now?", "weather {c}", "tell me the weather in {c}", "can you check the weather in {c}?",
                "current weather in {c}", "what's it like outside in {c}?", "weather for {c} please", "i'm in {c}, what's the weather?",
                "what's the weather like in {c}"]
TEMP_CITY = ["how hot is it in {c}?", "what's the temperature in {c}?", "temperature in {c}", "how cold is it in {c}?", "is it cold in {c}?", "is it hot in {c} right now?"]
RAIN_CITY = ["is it raining in {c}?", "do i need an umbrella in {c}?", "is it raining in {c} right now?", "should i carry an umbrella in {c} today?"]
WEATHER_NONE = ["what's the weather?", "what is the weather", "how's the weather?", "weather please", "weather", "how is the weather today?", "tell me the weather",
                "what's the weather like?", "is it raining?", "is it cold outside?", "what's the temperature?", "how hot is it?", "oh, what is the weather?",
                "do i need an umbrella?", "check the weather", "what's the weather today", "can you tell me the weather?", "is it sunny outside?"]
ASK_CITY = ["Sure! Which city are you in?", "Happy to check. Which city?", "Which city should I check the weather for?", "I can check that. What city are you in?"]
CITY_ONLY = ["{c}", "{c}", "in {c}", "i'm in {c}", "{c} please", "i live in {c}", "for {c}", "{c}, thanks"]
FOLLOW_UP = ["what about {c}?", "and {c}?", "and in {c}?", "how about {c}", "now {c}", "same for {c}"]


def user(text):
    return {"role": "user", "content": text}


def bot(text):
    return {"role": "assistant", "content": text}


def call(name, **arguments):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"type": "function", "function": {"name": name, "arguments": arguments}}]}


def result(data):
    return {"role": "tool", "content": json.dumps(data, ensure_ascii=False)}


def typed(text):
    """People type in all kinds of ways."""
    roll = rng.random()
    if roll < 0.25:
        return text.lower()
    if roll < 0.55:
        return text[0].upper() + text[1:]
    if roll < 0.65:
        return text.rstrip("?!.")
    return text


def a_time():
    return f"{rng.randint(1, 12)}:{rng.randint(0, 59):02d} {rng.choice(['AM', 'PM'])}"


def a_date():
    return f"{rng.choice(DAYS)}, {rng.randint(1, 28)} {rng.choice(MONTHS)} {rng.randint(2025, 2032)}"


def time_turn(question, city=None, want_date=False):
    data = ({"city": city} if city else {}) | {"time": a_time(), "date": a_date()}
    where = f" in {city}" if city else ""
    if want_date:
        answer = rng.choice([f"It's {data['date']}{where}.", f"The date{where} is {data['date']}."])
    else:
        answer = rng.choice([f"It's {data['time']}{where}.", f"The time{where} is {data['time']}.", f"It's {data['time']}{where} right now."])
    return [user(question), call("get_time", **({"city": city} if city else {})), result(data), bot(answer)]


def weather_answer(d, kind):
    c, t, cond = d["city"], d["temperature_c"], d["condition"]
    sky = f"with {NOUNS[cond]}" if cond in NOUNS else f"and {cond}"
    if kind == "rain":
        wet = any(w in cond for w in ("rain", "drizzle", "showers", "thunder"))
        if wet:
            return rng.choice([f"Yes, there's {NOUNS[cond]} in {c} right now, and it's {t}°C. Take an umbrella!", f"Yes, {c} has {NOUNS[cond]} at {t}°C, so an umbrella is a good idea."])
        return f"No rain in {c} right now. It's {t}°C {sky}."
    if kind == "temp":
        feel = "hot" if t >= 28 else "warm" if t >= 20 else "mild" if t >= 13 else "chilly" if t >= 5 else "cold"
        return rng.choice([f"It's {t}°C in {c} right now, so it's {feel}.", f"It's {feel} in {c}: {t}°C {sky}."])
    return rng.choice([f"It's {t}°C {sky} in {c} right now.", f"{c} is at {t}°C {sky} right now.", f"Right now in {c} it's {t}°C {sky}."])


def weather_turn(question, city, kind="plain"):
    cond = rng.choice(CONDITIONS)
    temp = rng.randint(-15, 2) if "snow" in cond else rng.randint(1, 42)
    data = {"city": city, "temperature_c": temp, "condition": cond}
    return [user(question), call("get_weather", city=city), result(data), bot(weather_answer(data, kind))]


def failed_turn():
    if rng.random() < 0.5:
        name = rng.choice(["Blorptown", "Xyzabc", "Qwertyville", "Zzyland", "Fakecity", "Nowhereburg", "Asdfgrad"])
        error, answer = "city not found", f"I couldn't find a city called {name}. Could you check the spelling?"
    else:
        name = rng.choice(CITIES)
        error, answer = "service unavailable", "Sorry, I can't reach that service right now. Please try again in a bit."
    if rng.random() < 0.7:
        return [user(typed(rng.choice(WEATHER_CITY).format(c=name))), call("get_weather", city=name), result({"error": error}), bot(answer)]
    return [user(typed(rng.choice(TIME_CITY).format(c=name))), call("get_time", city=name), result({"error": error}), bot(answer)]


def chat_turn(group=None):
    questions, answers = group or rng.choice(CHAT)
    return [user(typed(rng.choice(questions))), bot(rng.choice(answers))]


def tool_turn():
    c, roll = rng.choice(CITIES), rng.random()
    if roll < 0.2:
        return time_turn(typed(rng.choice(TIME_LOCAL)))
    if roll < 0.3:
        return time_turn(typed(rng.choice(DATE_LOCAL)), want_date=True)
    if roll < 0.5:
        return time_turn(typed(rng.choice(TIME_CITY).format(c=c)), c)
    if roll < 0.55:
        return time_turn(typed(rng.choice(DATE_CITY).format(c=c)), c, want_date=True)
    if roll < 0.8:
        return weather_turn(typed(rng.choice(WEATHER_CITY).format(c=c)), c)
    if roll < 0.9:
        return weather_turn(typed(rng.choice(TEMP_CITY).format(c=c)), c, "temp")
    return weather_turn(typed(rng.choice(RAIN_CITY).format(c=c)), c, "rain")


def ask_city_turns():
    c = rng.choice(CITIES)
    start = [user(typed(rng.choice(WEATHER_NONE))), bot(rng.choice(ASK_CITY))]
    return start if rng.random() < 0.3 else start + weather_turn(typed(rng.choice(CITY_ONLY).format(c=c)), c)


def follow_up_turns():
    first, second = rng.sample(CITIES, 2)
    question = typed(rng.choice(FOLLOW_UP).format(c=second))
    if rng.random() < 0.6:
        return weather_turn(typed(rng.choice(WEATHER_CITY).format(c=first)), first) + weather_turn(question, second)
    return time_turn(typed(rng.choice(TIME_CITY).format(c=first)), first) + time_turn(question, second)


# ------------------------------------------------- things the user asked it to remember
NAMES = ["Ravi", "Priya", "Sam", "John", "Aisha", "Maria", "Chen", "Omar", "Kavya", "Tom", "Fatima", "Leo", "Nina", "David", "Meera"]
LIVES = ["Lives in {c}", "I live in {c}", "My city is {c}", "Based in {c}", "Home is {c}"]
NAMED = ["My name is {n}", "Name is {n}", "Call me {n}", "I'm {n}"]
ASK_NAME = ["what's my name?", "do you know my name?", "what is my name", "who am i?", "do you remember my name?"]
ASK_HOME = ["where do i live?", "which city am i in?", "do you know where i live?", "what's my city?"]
FACTS_ABOUT = [
    ("Has a dog called {p}", ["what's my dog called?", "what is my dog's name?", "do i have a pet?"], "You have a dog called {p}."),
    ("I have a cat named {p}", ["what's my cat's name?", "what is my cat called"], "Your cat is named {p}."),
    ("Works as a {j}", ["what do i do for work?", "what's my job?", "do you know my job?"], "You work as a {j}."),
    ("I am a {j}", ["what's my job?", "what do i do?"], "You're a {j}."),
    ("Likes {l}", ["what do i like?", "do you know my hobbies?", "what am i into?"], "You like {l}."),
    ("My favourite food is {f}", ["what's my favourite food?", "what food do i like?"], "Your favourite food is {f}."),
    ("Is learning {s}", ["what am i learning?", "what am i studying?"], "You're learning {s}."),
    ("My birthday is on {b}", ["when is my birthday?", "do you know my birthday?"], "Your birthday is on {b}."),
]
FILL = {"p": ["Bruno", "Luna", "Max", "Coco", "Simba", "Milo"], "j": ["teacher", "nurse", "designer", "student", "driver", "chef", "developer"],
        "l": ["cricket", "painting", "football", "chess", "cooking", "photography", "hiking"], "f": ["pizza", "biryani", "pasta", "sushi", "dosa", "tacos"],
        "s": ["Spanish", "guitar", "Python", "French", "piano", "maths"], "b": ["3 May", "12 August", "27 January", "9 October"]}


def a_fact():
    memory, questions, answer = rng.choice(FACTS_ABOUT)
    fill = {k: rng.choice(v) for k, v in FILL.items()}
    return memory.format(**fill), rng.choice(questions), answer.format(**fill)


def memory_row():
    """A chat where the bot has memories. Returns (messages, context)."""
    city, name = rng.choice(CITIES), rng.choice(NAMES)
    home, named, fact = rng.choice(LIVES).format(c=city), rng.choice(NAMED).format(n=name), a_fact()
    roll = rng.random()
    if roll < 0.3:
        need, chat = [home], weather_turn(typed(rng.choice(WEATHER_NONE)), city)
    elif roll < 0.4:
        other = rng.choice([c for c in CITIES if c != city])
        need, chat = [home], weather_turn(typed(rng.choice(WEATHER_CITY).format(c=other)), other)
    elif roll < 0.5:
        need, chat = [named], [user(typed(rng.choice(ASK_NAME))), bot(f"Your name is {name}.")]
    elif roll < 0.57:
        need, chat = [home], [user(typed(rng.choice(ASK_HOME))), bot(f"You live in {city}.")]
    elif roll < 0.72:
        need, chat = [fact[0]], [user(typed(fact[1])), bot(fact[2])]
    elif roll < 0.8:
        need, chat = [named], [user(typed(rng.choice(GREET_Q))), bot(rng.choice([f"Hi {name}! How can I help you today?", f"Hello {name}! What's on your mind?"]))]
    elif roll < 0.87:
        need, chat = [], time_turn(typed(rng.choice(TIME_LOCAL)))
    elif roll < 0.94:
        q, a = rng.choice(FACTS)
        need, chat = [], [user(typed(q)), bot(a)]
    else:
        need, chat = [], chat_turn()
    # Unrelated memories teach it to pick the right one, and to ignore the rest.
    others = [m for m in (home, named, a_fact()[0]) if m not in need and not (home in need and m == home)]
    if fact[0] in need:
        others = [home, named]
    facts = need + rng.sample(others, rng.randint(0 if need else 1, len(others)))
    if roll >= 0.8:
        facts = [m for m in facts if m != named] or [home]
    rng.shuffle(facts)
    manner = rng.choice(["", "", "", "Keep answers short.", "Be friendly.", "Use simple words.", "Keep answers short and friendly. Use simple words."])
    return chat, build_context(facts, manner)


def build():
    greet = (GREET_Q, GREET_A)
    rows = [chat_turn(greet) for _ in range(90)]
    rows += [[user(typed(q)), bot(rng.choice(answers))] for qs, answers in CHAT for q in qs for _ in range(2)]
    rows += [[user(typed(q)), bot(a)] for q, a in FACTS for _ in range(3)]
    rows += [[user(typed(q)), bot(a)] for qs, a in UNKNOWN for q in qs for _ in range(3)]
    rows += [tool_turn() for _ in range(400)]
    rows += [ask_city_turns() for _ in range(170)]
    rows += [follow_up_turns() for _ in range(80)]
    rows += [failed_turn() for _ in range(50)]
    # Mixed chats: small talk before and after tool use.
    for _ in range(150):
        parts = [chat_turn(greet), rng.choice([tool_turn, ask_city_turns, chat_turn])()]
        if parts[1][-1]["content"] not in ASK_CITY and rng.random() < 0.5:
            parts.append(chat_turn(rng.choice([g for g in CHAT if "thanks" in g[0] or "bye" in g[0] or "ok" in g[0]])))
        rows.append([m for part in parts for m in part])
    with open(OUT.with_name("kept.jsonl"), encoding="utf-8") as f:  # everyday help, so it stays good at that too
        rows += [[user(typed(k["q"])), bot(k["a"])] for k in map(json.loads, f) for _ in range(2)]
    chats = [{"messages": r} for r in rows]
    for _ in range(330):
        messages, context = memory_row()
        chats.append({"messages": messages, "context": context})
    chats += reading(900) + sums(400) + website_lessons(760)
    unique = list({json.dumps(c, ensure_ascii=False): c for c in chats}.values())
    rng.shuffle(unique)
    return unique


if __name__ == "__main__":
    data = build()
    with open(OUT, "w", encoding="utf-8") as f:
        for chat in data:
            f.write(json.dumps(chat, ensure_ascii=False) + "\n")
    print(f"wrote {len(data)} conversations to {OUT}")
