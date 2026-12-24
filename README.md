# Infinity Bot v1

My own AI model. It chats, tells the time, checks the weather and answers simple questions.

It is [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) (Apache 2.0 licence),
fine-tuned with LoRA on conversations made for this project. It runs on a normal computer, with no GPU or paid service.

## Chat with it

You need Python 3.10 or newer. The first start downloads the base model (about 1 GB).

```bash
pip install -r requirements.txt
```

```bash
python chat.py
```

## Results

Training is in progress. Before training, the base model passes 28 of the 52 test questions.

## How it works

The model cannot know the time or weather by itself. When you ask, it writes a tool call such as
`get_weather(city="Paris")`, the program fetches the real answer, and the model puts it in a sentence.
Weather comes from [Open-Meteo](https://open-meteo.com), with [wttr.in](https://wttr.in) as a backup.
City names you ask about are sent to those services. Everything else stays on your computer.

## Teach it something new

1. Edit the lists in `data/generate.py`.
2. Run `python data/generate.py` to rebuild the training data.
3. Run `python train.py` to train. A graphics card is used if there is one.
4. Run `python evaluate.py` to check that it got better.

| File | What it is |
|---|---|
| `chat.py` | Terminal chat |
| `train.py` | Training |
| `evaluate.py` | Scoring |
| `data/generate.py` | Training conversations |
| `data/test_questions.py` | Test questions, kept out of training |
| `infinity_bot/` | Model loading, reply loop, tools and settings |
| `model/` | The trained part (LoRA adapter) |
| `tests/` | Quick code checks: `python -m unittest discover tests` |

## Limits

This is a very small model. It gets harder questions wrong, sometimes confidently. It speaks English, only knows
current weather (no forecasts), and cannot browse, read news or remember earlier chats.
