"""The name of the person Infi talks to: asked for when it isn't known, and remembered once it is told."""
import re

ASK_BACK = "I don't know your name yet. What is it? Tell me now and I'll remember it for next time."
ASKS = re.compile(r"\b(what(?:'?s| is| was)? my (?:first |full )?name|who am i\b(?! talking| speaking| chatting)|what(?:'s| is| am| do you| should you)? ?(?:i'?m|am i|i am|call me|you call me) ?(?:called|named)?$"
                  r"|(?:do|did|can|could) (?:you|u) (?:\w+ ){0,3}(?:know|remember|recall|tell|say|guess)(?: me)? (?:what )?(?:my name|who i am|what i'?m called)|(?:tell|remind) me (?:what )?(?:my name|what i'?m called|who i am)"
                  r"|(?:say|tell|guess) my name|^(?:and |so |hey |infi,? )*my name$|(?:know|remember|forgot|forgotten|forget) my name|what i'?m called)", re.I)
WORD = r"[^\W\d_][^\W\d_'’.-]*(?:[-'’][^\W\d_]+)*\.?"
TOLD = re.compile(rf"\b(?:my (?:first |full )?name(?:'?s| is)|i(?:'?m| am) called|(?:you can |please |just )?call me|(?:people|friends|everyone) calls? me)\s+(?:mr\.? |ms\.? |mrs\.? |dr\.? )?({WORD}(?: {WORD}){{0,3}})", re.I)
BARE = re.compile(rf"^(?:(?:oh|ok|okay|yes|yeah|sure|hi|hey|well),? )?(?:it'?s |it is |i'?m |i am |this is |the name'?s )?({WORD}(?: {WORD}){{0,2}})[.!]*$", re.I)
NOT_NAMES = set("""a an the and but or so not no nope nah yes yeah yep ok okay sure what who why how when where which later never none nothing nobody infi infinity is are was were my your his her
 this that it he she they we you i to for from in on at of with please thanks thank hello hi hey bye good fine great well tired busy sorry just still very really here there back done ready happy sad
 bored hungry new old sick lost looking going trying working telling asking guess forget stop wait maybe idk dunno don't dont do know tell can can't cant won't wont secret private if then now today tomorrow
 again something anything someone anyone called when whenever if on by because since as also will would should could""".split())
IS = re.compile(rf"\bname(?:'s| is)\s+({WORD}(?: {WORD}){{0,3}})|\bcalled\s+({WORD})", re.I)


def tidy(found):
    """The name at the start of these words, or ""."""
    out = []
    for word in found.split():
        if word.lower().split("'")[0].strip(".") in NOT_NAMES:
            break
        out.append(word[0].upper() + word[1:])
        if word.endswith(".") and len(word) > 2:  # the end of the sentence
            break
    # after the first word, only words written like a name belong to it: "Ravi can you help"
    given = found.split()
    out = out[:1] + [w for i, w in enumerate(out[1:], 1) if given[i][0].isupper() or found.islower() and len(given) <= 2]
    return " ".join(out).rstrip(".")


def asks(text):
    return bool(ASKS.search(text.strip().rstrip("?!. ").replace("’", "'")))


def told(text, answer_before=""):
    """The name someone gives in this message, or "". `answer_before` is what Infi said just before it."""
    text = " ".join(text.replace("’", "'").split())
    if asks(text) or text.endswith("?") and not TOLD.search(text):
        return ""
    found = TOLD.search(text)
    if not found and answer_before.strip() == ASK_BACK:
        found = BARE.match(text)
    return tidy(found[1]) if found else ""


def only_a_name(text, name):
    """True if the message says nothing but the name."""
    rest = TOLD.sub("", " ".join(text.replace("’", "'").split()))
    return len(rest.split()) <= 3 and "?" not in rest or len(text.split()) <= len(name.split()) + 3


def known(messages, context=""):
    """The name told last in this chat, or else the one in Infi's memory."""
    for i in range(len(messages) - 1, -1, -1):
        if messages[i]["role"] == "user":
            name = told(messages[i]["content"], messages[i - 1].get("content") or "" if i else "")
            if name:
                return name
    about = next((line for line in context.split("\n") if line.startswith("About the user:")), "")
    for found in IS.finditer(about):
        if found[1] or re.search(r"(?:^|\. |: )(?:I'?m |I am |Is )called$", about[:found.start(2)].rstrip(), re.I):
            return tidy(found[1] or found[2])
    return ""


def reply(messages, context=""):
    """What to say when someone asks for their own name or tells it, or None for anything else."""
    text = messages[-1]["content"]
    if asks(text):
        name = known(messages[:-1], context)
        return f"Your name is {name}." if name else ASK_BACK
    name = told(text, messages[-2].get("content") or "" if len(messages) > 1 else "")
    return f"Nice to meet you, {name}! I'll remember your name." if name and only_a_name(text, name) else None
