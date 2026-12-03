"""Ways to reach the language model. Each one is a function that takes a prompt and returns the reply as text.

saved_replies()  answers from the saved runs, so every result in our paper can be repeated without paying for a model.
live_model()     calls Claude through its official Python package. It needs `pip install anthropic` and your own API key.
None             turns the model off. The app still works, it just asks the student more questions.
"""

import csv
import hashlib
from pathlib import Path


def prompt_id(prompt):
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]


class NoSavedReply(KeyError):
    pass


def saved_replies(folder="experiments"):
    """Finds the first run in run_log.csv that had exactly this prompt and returns its saved reply."""
    folder = Path(folder)
    with open(folder / "run_log.csv", newline="", encoding="utf-8") as f:
        first_run = {}
        for row in csv.DictReader(f):
            first_run.setdefault(row["prompt_id"], row["run"])

    def ask(prompt):
        run = first_run.get(prompt_id(prompt))
        if run is None:
            raise NoSavedReply("There is no saved reply for this statement. Use --model live or --model off.")
        return (folder / "replies" / f"{run}.txt").read_text(encoding="utf-8")
    return ask


def live_model(model="claude-haiku-5-5", max_tokens=16000, client=None):
    if client is None:
        import anthropic
        client = anthropic.Anthropic()      # reads the key from your computer's settings, never from this repo

    def ask(prompt):
        reply = client.messages.create(model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}])
        if reply.stop_reason != "end_turn":
            return ""                       # cut off or refused: every line becomes a question
        return "".join(block.text for block in reply.content if block.type == "text")
    return ask
