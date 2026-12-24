# Infinity

My own AI app, with my own AI model, **Infi 1.2**. It chats, tells the time, checks the weather, remembers what you
tell it to, and learns from your corrections.

Infi is [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) (Apache 2.0 licence),
fine-tuned with LoRA on conversations made for this project. It runs on a normal computer, with no GPU or paid service.

## Open the app

You need Python 3.10 or newer and about 3 GB of free memory. The first start downloads the base model (about 1 GB).

```bash
pip install -r requirements.txt
```

```bash
python start.py
```

Your browser opens the app. Chats, memories and corrections are kept in `user_data/` on your computer.
In **Studio** you can train the next version from your corrections. That needs about 9 GB of free memory and
roughly half an hour on a 4-core computer. The new version is only used if it scores at least as well as the old one.

For a plain chat in the terminal, run `python chat.py`.

## Put it online

The `Dockerfile` builds an online version for a small server (1 processor core, 2 GB of memory), such as Vercel's free plan.
It runs a shrunken copy of the model. The server keeps nothing: chats, memories and corrections are saved in your browser.
It has no login of its own, so protect the address, for example with Vercel Authentication. Training is not available online,
but Studio lets you download your corrections. Train with them on a bigger computer:

```bash
python train.py --lessons infi-corrections.json --out runs/next
```

## Results

Score on 58 test questions that are not in the training data (`python evaluate.py`):

| Skill | Before training | Infi 1.2 |
|---|---|---|
| Small talk | 6/8 | 6/8 |
| Knows who it is | 2/5 | 5/5 |
| Time and date | 4/10 | 8/10 |
| Weather in a city | 7/8 | 7/8 |
| Asks for a missing city | 0/4 | 3/4 |
| Follow-up messages | 5/5 | 5/5 |
| Basic facts | 0/8 | 6/8 |
| Admits what it can't know | 3/4 | 4/4 |
| Uses its memory | 4/6 | 6/6 |
| **Total** | **31/58** | **50/58** |

Before training, the model often looked up the weather for no reason, which counts as wrong even when the answer is right.
The shrunken online copy also gets 50/58. This is a small test that looks for key words, so treat it as a rough guide.

## How it works

The model cannot know the time or weather by itself. When you ask, it writes a tool call such as
`get_weather(city="Paris")`, the program fetches the real answer, and the model puts it in a sentence.
Weather comes from [Open-Meteo](https://open-meteo.com), with [wttr.in](https://wttr.in) as a backup.
City names you ask about are sent to those services. When you run the app yourself, everything else stays on your computer.

## Teach it something new

1. Edit the lists in `data/generate.py`.
2. Run `python data/generate.py` to rebuild the training data.
3. Run `python train.py` to train. A graphics card is used if there is one.
4. Run `python evaluate.py` to check that it got better.

| File | What it is |
|---|---|
| `start.py` | Opens the app |
| `chat.py` | Terminal chat |
| `train.py` | Training |
| `evaluate.py` | Scoring |
| `data/generate.py` | Training conversations |
| `data/test_questions.py` | Test questions, kept out of training |
| `infinity_app/` | The app: server, saved data and Studio |
| `web/` | The page you see |
| `deploy/`, `Dockerfile` | The online version |
| `infinity_bot/` | Model loading, reply loop, tools and settings |
| `model/` | The trained part (LoRA adapter) |
| `tests/` | Quick code checks: `python -m unittest discover tests` |

## Limits

This is a very small model. It gets harder questions wrong, sometimes confidently. It speaks English, only knows
current weather (no forecasts), and cannot browse or read news. It only remembers what you add under Settings.
