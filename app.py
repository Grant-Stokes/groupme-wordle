import datetime
import hashlib
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_ID = os.environ.get("GROUPME_BOT_ID", "").strip()
STATE_PATH = Path(os.environ.get("WORDLE_STATE_PATH", "wordle_state.json"))
MAX_GUESSES = 6

WORDS = [
    "CRANE", "SLATE", "AUDIO", "RAISE", "STARE", "PLANT", "STONE", "LIGHT",
    "BRAVE", "CHARM", "DRIFT", "EAGLE", "FLAME", "GHOST", "HEART", "IVORY",
    "JOKER", "KNIFE", "LEMON", "MANGO", "NIGHT", "OLIVE", "PEARL", "QUEST",
    "RIVER", "SOLAR", "TIGER", "ULTRA", "VIVID", "WHALE", "YOUTH", "ZEBRA",
    "BLEND", "CLOUD", "DOUBT", "EMBER", "FROST", "GLOBE", "HONEY", "INDEX",
    "JUICE", "KARMA", "LOGIC", "MAPLE", "NOBLE", "ORBIT", "PRISM", "QUART",
]


def log(msg: str) -> None:
    print(msg, file=sys.stdout, flush=True)


def today_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def target_for_date(date_str: str) -> str:
    digest = hashlib.sha256(date_str.encode("utf-8")).hexdigest()
    idx = int(digest, 16) % len(WORDS)
    return WORDS[idx]


def pick_new_target(exclude: str | None = None) -> str:
    choices = [w for w in WORDS if w != exclude] if exclude else WORDS
    return random.choice(choices)


def default_state(date_str: str, round_num: int = 1, target: str | None = None) -> dict[str, Any]:
    return {
        "date": date_str,
        "round": round_num,
        "target": target or target_for_date(date_str),
        "guesses": [],  # list of {"player": str, "guess": str, "tiles": str}
        "solved_by": None,
        "game_over": False,
    }


def load_state() -> dict[str, Any]:
    today = today_str()
    if not STATE_PATH.exists():
        state = default_state(today)
        save_state(state)
        return state

    try:
        raw = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        log(f"[STATE READ ERROR] {exc!r} — resetting state")
        state = default_state(today)
        save_state(state)
        return state

    if raw.get("date") != today:
        state = default_state(today)
        save_state(state)
        return state

    raw.setdefault("round", 1)
    return raw


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_PATH.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp_path.replace(STATE_PATH)


def score_guess(guess: str, target: str) -> str:
    """Two-pass Wordle scoring so duplicate letters are counted accurately."""
    result = ["⬜"] * 5
    remaining: dict[str, int] = {}

    # Pass 1: exact matches (greens)
    for i in range(5):
        if guess[i] == target[i]:
            result[i] = "🟩"
        else:
            ch = target[i]
            remaining[ch] = remaining.get(ch, 0) + 1

    # Pass 2: misplaced matches (yellows)
    for i in range(5):
        if result[i] == "🟩":
            continue
        ch = guess[i]
        if remaining.get(ch, 0) > 0:
            result[i] = "🟨"
            remaining[ch] -= 1

    return "".join(result)


def format_board(state: dict[str, Any]) -> str:
    guesses = state["guesses"]
    round_num = state.get("round", 1)
    header = f"Wordle ({state['date']} • Round {round_num}) — {len(guesses)}/{MAX_GUESSES}"
    if not guesses:
        return header

    lines = [header]
    for i, entry in enumerate(guesses, start=1):
        lines.append(f"{i}. {entry['tiles']}  {entry['guess']} ({entry['player']})")

    if state["solved_by"]:
        lines.append(f"Solved by {state['solved_by']}! Send !newword to start the next round.")
    elif state["game_over"]:
        lines.append(f"Out of guesses! Word was {state['target']}. Send !newword to start the next round.")

    return "\n".join(lines)


def start_new_round(player: str) -> str:
    current = load_state()
    next_round = current.get("round", 1) + 1
    new_target = pick_new_target(exclude=current.get("target"))
    state = default_state(today_str(), round_num=next_round, target=new_target)
    save_state(state)
    return format_board(state)

@app.post("/webhook")