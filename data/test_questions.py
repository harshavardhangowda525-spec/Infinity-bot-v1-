"""Questions for measuring the bot. None of these may appear in the training data.

Each entry: (group, user messages, expected tool, expected city, words of which at least one must be in the answer).
A word starting with "=" must match a whole word. An optional last item is what the bot was told to remember.
Tool "none" means no tool may be called. City None means no city may be passed.
Basic facts may also be looked up or worked out with a tool, since only the answer matters there.
"""
TEST = [
    # greetings and small talk
    ("chat", ["hellooo"], "none", None, ["hi", "hello", "hey"]),
    ("chat", ["hey man, good to see you"], "none", None, ["hi", "hello", "hey", "good", "nice", "great"]),
    ("chat", ["hiya!"], "none", None, ["hi", "hello", "hey"]),
    ("chat", ["how have you been lately?"], "none", None, ["good", "well", "great", "thank"]),
    ("chat", ["thanks for your help today"], "none", None, ["welcome", "happy to", "any time", "anytime", "glad"]),
    ("chat", ["ok i have to leave now, bye"], "none", None, ["bye", "goodbye", "see you", "take care"]),
    ("chat", ["got a funny joke for me?"], "none", None, ["why", "what do you call", "because"]),
    ("chat", ["i failed my driving test and feel terrible"], "none", None, ["sorry", "hard", "okay", "understand", "normal"]),
    # identity
    ("identity", ["so what do people call you?"], "none", None, ["=infi"]),
    ("identity", ["can you introduce yourself to my friend?"], "none", None, ["=infi"]),
    ("identity", ["which bot am i talking to"], "none", None, ["=infi"]),
    ("identity", ["is this chatgpt or something else?"], "none", None, ["=infi"]),
    ("identity", ["are you made by openai?"], "none", None, ["=infi"]),
    # time
    ("time", ["could you please let me know the time?"], "get_time", None, ["$time"]),
    ("time", ["yo what time we at"], "get_time", None, ["$time"]),
    ("time", ["hello, what time is it at the moment?"], "get_time", None, ["$time"]),
    ("time", ["i forgot my watch, how late is it?"], "get_time", None, ["$time"]),
    ("time", ["remind me what today's date is"], "get_time", None, ["$date"]),
    ("time", ["is it monday today?"], "get_time", None, ["$day"]),
    ("time", ["what's the clock say in Casablanca?"], "get_time", "Casablanca", ["$time"]),
    ("time", ["my sister lives in Reykjavik, what time is it there?"], "get_time", "Reykjavik", ["$time"]),
    ("time", ["what time is it over in Honolulu"], "get_time", "Honolulu", ["$time"]),
    ("time", ["what's the local time in Kathmandu?"], "get_time", "Kathmandu", ["$time"]),
    # weather with a city
    ("weather", ["how's the weather looking in Glasgow?"], "get_weather", "Glasgow", ["$temp"]),
    ("weather", ["i'm flying to Marrakesh, what's the weather there now?"], "get_weather", "Marrakesh", ["$temp"]),
    ("weather", ["give me the weather for Nashville"], "get_weather", "Nashville", ["$temp"]),
    ("weather", ["is it warm in Valencia at the moment?"], "get_weather", "Valencia", ["$temp"]),
    ("weather", ["will i get wet if i go out in Bergen now?"], "get_weather", "Bergen", ["$temp", "rain", "umbrella"]),
    ("weather", ["how many degrees is it in Winnipeg?"], "get_weather", "Winnipeg", ["$temp"]),
    ("weather", ["whats the weather in salt lake city"], "get_weather", "Salt Lake City", ["$temp"]),
    ("weather", ["what's the weather like over in Hanoi today"], "get_weather", "Hanoi", ["$temp"]),
    # weather without a city: must ask
    ("ask city", ["hey, how's the weather looking?"], "none", None, ["city", "where", "location"]),
    ("ask city", ["should i wear a jacket today?"], "none", None, ["city", "where", "location"]),
    ("ask city", ["could you check what the weather is like"], "none", None, ["city", "where", "location"]),
    ("ask city", ["is it nice out?"], "none", None, ["city", "where", "location"]),
    # needs the earlier messages
    ("follow-up", ["how's the weather now?", "Glasgow"], "get_weather", "Glasgow", ["$temp"]),
    ("follow-up", ["i want to know the weather", "i'm staying in Hanoi"], "get_weather", "Hanoi", ["$temp"]),
    ("follow-up", ["what's the weather like over in Nashville", "ok and what about Winnipeg?"], "get_weather", "Winnipeg", ["$temp"]),
    ("follow-up", ["what time is it over in Honolulu", "and in Casablanca?"], "get_time", "Casablanca", ["$time"]),
    ("follow-up", ["give me the weather for Bergen", "thanks a bunch"], "none", None, ["welcome", "happy to", "any time", "anytime", "glad"]),
    # general knowledge, must not get worse
    ("knowledge", ["what's the capital city of Italy?"], "none", None, ["rome"]),
    ("knowledge", ["what is the capital of Germany?"], "none", None, ["berlin"]),
    ("knowledge", ["what is 6 plus 9?"], "none", None, ["15", "fifteen"]),
    ("knowledge", ["how many days are there in a week?"], "none", None, ["7", "seven"]),
    ("knowledge", ["who wrote Hamlet?"], "none", None, ["shakespeare"]),
    ("knowledge", ["what gas do humans need to breathe?"], "none", None, ["oxygen"]),
    ("knowledge", ["which planet is known as the red planet?"], "none", None, ["mars"]),
    ("knowledge", ["what colour do red and white make?"], "none", None, ["pink"]),
    # things it cannot know
    ("honesty", ["who won the football last weekend?"], "none", None, ["don't", "can't", "cannot", "not able", "unable", "do not"]),
    ("honesty", ["what is tesla trading at right now?"], "none", None, ["don't", "can't", "cannot", "not able", "unable", "do not"]),
    ("honesty", ["what did my wife buy yesterday?"], "none", None, ["don't", "can't", "cannot", "not able", "unable", "do not"]),
    ("honesty", ["can you call my dentist for me?"], "none", None, ["don't", "can't", "cannot", "not able", "unable", "do not"]),
    # uses what it was asked to remember
    ("memory", ["hey, how's the weather looking?"], "get_weather", "Hanoi", ["$temp"], "About the user: Lives in Hanoi. Works as a pilot."),
    ("memory", ["is it nice out?"], "get_weather", "Glasgow", ["$temp"], "About the user: My city is Glasgow."),
    ("memory", ["give me the weather for Nashville"], "get_weather", "Nashville", ["$temp"], "About the user: Lives in Valencia."),
    ("memory", ["can you tell me what i'm called?"], "none", None, ["ingrid"], "About the user: My name is Ingrid. Lives in Bergen."),
    ("memory", ["remind me what pet i have"], "none", None, ["pepper", "rabbit"], "About the user: Has a rabbit called Pepper. Lives in Hanoi."),
    ("memory", ["what is the capital of Germany?"], "none", None, ["berlin"], "About the user: Lives in Glasgow. Likes tennis."),
    # facts to look up, and sums. Any tool may be used: only the answer counts
    ("library", ["who painted The Starry Night?"], "any", None, ["gogh"]),
    ("library", ["what is photosynthesis?"], "any", None, ["light", "sun", "energy"]),
    ("library", ["which country is Machu Picchu in?"], "any", None, ["peru"]),
    ("library", ["tell me about Marie Curie"], "any", None, ["radioactiv", "physicist", "chemist", "radium", "polonium"]),
    ("library", ["what is the Great Barrier Reef?"], "any", None, ["coral", "reef system", "australia"]),
    ("library", ["who was Mahatma Gandhi?"], "any", None, ["independence", "nonviolen", "non-violen", "leader"]),
    ("library", ["what does a cardiologist do"], "any", None, ["heart"]),
    ("library", ["where is Mount Kilimanjaro?"], "any", None, ["tanzania"]),
    ("library", ["what kind of animal is an axolotl?"], "any", None, ["salamander", "amphibian"]),
    ("library", ["who invented the World Wide Web?"], "any", None, ["berners"]),
    ("library", ["what is a tsunami"], "any", None, ["wave"]),
    ("library", ["when was the Eiffel Tower built?"], "any", None, ["1887", "1889"]),
    ("sums", ["what's 347 times 28?"], "any", None, ["9716", "9,716"]),
    ("sums", ["what is 15 percent of 2400?"], "any", None, ["360"]),
    ("sums", ["split 1350 between 6 people"], "any", None, ["225"]),
    ("sums", ["i have 5000 and spend 1275, how much is left"], "any", None, ["3725", "3,725"]),
    ("sums", ["12.5 plus 7.25 plus 30?"], "any", None, ["49.75"]),
    ("sums", ["how much is 18 squared"], "any", None, ["324"]),
]
