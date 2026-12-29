# Infinity

My own AI app, with my own AI model, **Infi 4**. It chats, looks things up in its own offline library, works out sums,
tells the time, checks the weather, listens to your voice, and remembers what you tell it to. On the **Code** page it
designs and builds whole websites, and finds common faults in a website's GitHub repository.

Infi is [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) (Apache 2.0 licence), fine-tuned with LoRA on
conversations made for this project. It runs on a normal computer, with no GPU or paid service.

## Open the app

You need Python 3.10 or newer, about 4 GB of free memory and 3 GB of disk. The first start downloads the base model (about 1.5 GB).

```bash
pip install -r requirements.txt
```

The library and the microphone are two free downloads (about 220 MB). Without them the rest still works:

```bash
python deploy/fetch.py
```

```bash
python start.py
```

Your browser opens the app. Chats, memories and corrections are kept in `user_data/` on your computer.
In **Studio** you can train the next version from your corrections. That needs about 12 GB of free memory and
about an hour and a half on a 4-core computer. The new version is only used if it scores at least as well as the old one.

For a plain chat in the terminal, run `python chat.py`.

## The Code page

Infi only designs when you ask for a website. Anything else, such as "hello" or a question, gets a normal answer
(the rules are in `web/intent.js`).

1. Ask for a website and describe it, or say it with the microphone. Pick a feeling, or let Infi choose.
2. Infi shows the **design** first. Ask for changes in words, or change colours, feeling, scene and motion by hand.
3. Say you like it and all the pages are built. If you write "skip the design", they are built straight away.
4. See the code, download the files, or get a link to show someone.

How it is made: Infi writes a short **plan** (name, look, headline, offers, steps, pages). `web/site.js` turns that plan into real
HTML and CSS, and `web/motion.js` draws one of ten moving scenes. So the choices and the words are the model's; the layouts and
animations are written by hand. Things only you know, such as your address, show as dashed boxes until you tell it.

**Fix a website** reads a GitHub repository and looks for common faults: parts too wide for phones, broken links and
pictures, unclosed tags and so on. These are rules in `infinity_app/repair.py`, not the model. You can download the fixed files.

### Connect your own accounts

Set these where the app runs (on Cloudflare: the Worker's Secrets). Never put them in the code.

| Setting | What Infi can then do |
|---|---|
| `VERCEL_TOKEN`, `VERCEL_TEAM` | Only when you run the app yourself. **Publish** gives a finished website its own public project and address. It only touches projects it made (`infi-site-...`). On Cloudflare, publishing works without a key |
| `GITHUB_TOKEN` | Open your private repositories, and **Send the fix to GitHub**: a new branch and a pull request. Your site changes only when you merge it |

Anyone who can open the app can use these buttons, so keep the address behind a login.

## Put it online

Infinity runs on Cloudflare (`cloudflare/`), on the Workers Paid plan:

- `worker.js` serves the pages, asks for a passcode (the secret `PASSCODE`) and publishes websites. It wakes Infi's container only when needed,
  lets it sleep after 5 minutes, and stops at `HOURS_A_MONTH` hours awake so the bill can't run away.
- The `Dockerfile` is that container: Infi's shrunken models, the library and the speech model (4 processor cores, 12 GB of memory).
- `sites.js` shows the published websites, at an address away from the app.

```bash
sh cloudflare/pages.sh
npx wrangler deploy -c cloudflare/sites.jsonc
npx wrangler deploy -c cloudflare/wrangler.jsonc
```

The server keeps only published websites: chats, memories, corrections and drafts are saved in your browser. Training is not available online,
but Studio lets you download your corrections. Train with them on a bigger computer:

```bash
python train.py --lessons infi-corrections.json --out runs/next
```

## Results

Score on 76 test questions that are not in the training data, using the shrunken online copy
(`python evaluate.py --small infi.gguf --sites`):

| Skill | Before training | Infi 1.2 | Infi 2 | Infi 4 |
|---|---|---|---|---|
| Small talk | 5/8 | 6/8 | 8/8 | 8/8 |
| Knows who it is | 4/5 | 5/5 | 5/5 | 5/5 |
| Time and date | 3/10 | 8/10 | 9/10 | 10/10 |
| Weather in a city | 5/8 | 7/8 | 8/8 | 7/8 |
| Asks for a missing city | 4/4 | 3/4 | 4/4 | 2/4 |
| Follow-up messages | 2/5 | 5/5 | 5/5 | 5/5 |
| Basic facts | 7/8 | 6/8 | 6/8 | 6/8 |
| Admits what it can't know | 4/4 | 4/4 | 3/4 | 3/4 |
| Uses its memory | 2/6 | 6/6 | 5/6 | 6/6 |
| Looks things up | 7/12 | 12/12 | 12/12 | 11/12 |
| Sums | 6/6 | 4/6 | 6/6 | 6/6 |
| **Total** | **49/76** | **66/76** | **71/76** | **69/76** |

Infi 4 writes website code itself. In 40 made-up messages asking for one, two or three changes to a page, it made every change exactly in
36 (Infi 3: 15). It answered 54 of 60 other everyday questions well (Infi 3: 38), and drew the right thing for 7 of 10 businesses (Infi 3: 7).
It still gets some facts wrong, so check what matters.

Infi 2 made plans instead of code. On 24 made-up website requests, all 24 plans were complete with the right name, place and size, and 23 had the right feeling.
All 21 changes it was asked for changed the right part. This doesn't measure how good the words are: some lines read oddly, so check
them before you publish.

These are small tests that look for key words, so treat them as a rough guide.

## How it works

The model is small and cannot know everything. When it needs something, it writes a tool call such as
`get_weather(city="Paris")`, `look_up(query="Eiffel Tower")` or `calculate(expression="2400*0.15")`. The program gets the real
answer, and the model puts it in a sentence.

The library is [Simple English Wikipedia](https://simple.wikipedia.org) from November 2023 (text by Wikipedia contributors,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), searched on the same machine. Speech is written down by
[Whisper](https://github.com/ggml-org/whisper.cpp) (MIT licence), also on the same machine; recordings are not saved.
Weather comes from [Open-Meteo](https://open-meteo.com), with [wttr.in](https://wttr.in) as a backup.
City names you ask about are sent to those services. When you run the app yourself, everything else stays on your computer.

Some training conversations come from [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) (Databricks,
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)) and [OASST2](https://huggingface.co/datasets/OpenAssistant/oasst2) (Apache 2.0), filtered and shortened.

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
| `data/generate.py`, `websites.py`, `reading.py` | Training conversations |
| `infinity_bot/library.py`, `plan.py` | The library, and website plans |
| `data/test_questions.py` | Test questions, kept out of training |
| `infinity_app/` | The app: server, saved data and Studio |
| `web/` | The page you see |
| `deploy/`, `Dockerfile` | The online version |
| `infinity_bot/` | Model loading, reply loop, tools and settings |
| `model/` | The trained part (LoRA adapter) |
| `tests/` | Quick code checks: `python -m unittest discover tests` |

## Limits

This is a very small model. It gets harder questions wrong, sometimes confidently, and can misread what it looks up. Its library
ends in 2023. It works best in English, only knows current weather (no forecasts), and cannot browse or read news. Websites it
builds have no shop, login or database. It only remembers what you add under Settings.
