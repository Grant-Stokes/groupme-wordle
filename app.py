import json
import os
import random
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

BOT_ID = os.environ.get("GROUPME_BOT_ID", "YOUR_BOT_ID_HERE")
STATE_PATH = Path(os.environ.get("WORDLE_STATE_PATH", "wordle_state.json"))

# Swap this out for a larger curated 5-letter answer/allowed-guess list.
WORDS = [
    "CRANE", "SLATE", "AUDIO", "STARE", "PLANT", "BRICK", "FLAME", "GHOST",
    "HONEY", "LIGHT", "MANGO", "NIGHT", "OCEAN", "PRIDE", "QUEST", "RIVER",
    "STONE", "TIGER", "UNITY", "VAPOR", "WHALE", "ZEBRA", "EERIE", "ROBOT",
]


def load_state() -> Dict:
    today = date.today().isoformat()
    if STATE_PATH.exists():
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if data.get("date") == today:
            return data

    return {
        "date": today,
        "target": random.choice(WORDS),
        "guesses": [],  # list of {"user": str, "word": str, "grid": str}
        "status": "playing",  # "playing" | "won" | "lost"
    }


def save_state(state: Dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def score_guess(guess: str, target: str) -> str:
    """Two-pass Wordle scoring so duplicate letters match Wordle rules."""
    guess = guess.upper()
    target = target.upper()
    tiles: List[Optional[str]] = [None] * 5
    remaining: Dict[str, int] = {}

    # Pass 1: exact matches
    for i in range(5):
        if guess[i] == target[i]:
            tiles[i] = "🟩"
        else:
            remaining[target[i]] = remaining.get(target[i], 0) + 1

    # Pass 2: wrong-position matches using remaining counts
    for i in range(5):
        if tiles[i] is None:
            ch = guess[i]
            if remaining.get(ch, 0) > 0:
                tiles[i] = "🟨"
                remaining[ch] -= 1
            else:
                tiles[i] = "⬛"

    return "".join(tiles)  # type: ignore[arg-type]


def post_to_groupme(text: str) -> None:
    if BOT_ID == "YOUR_BOT_ID_HERE":
        print(f"[DRY RUN] {text}")
        return

    resp = requests.post(
        "https://api.groupme.com/v3/bots/post",
        json={"bot_id": BOT_ID, "text": text},
        timeout=10,
    )
    resp.raise_for_status()


def format_board(state: Dict) -> str:
    lines = [f"Wordle ({state['date']}) — {len(state['guesses'])}/6"]
    for entry in state["guesses"]:
        lines.append(f"{entry['grid']}  {entry['word']} ({entry['user']})")
    return "\n".join(lines)


@app.post("/webhook")
def webhook():
    payload = request.get_json(silent=True) or {}

    # Ignore bot messages to prevent infinite loops.
    if payload.get("sender_type") == "bot":
        return jsonify({"ok": True})

    sender = payload.get("name", "Player")
    text = (payload.get("text") or "").strip()
    upper = text.upper()

    state = load_state()

    if upper in ("!WORDLE", "!BOARD"):
        post_to_groupme(format_board(state))
        return jsonify({"ok": True})

    if upper.startswith("!GUESS "):
        parts = upper.split()
        if len(parts) != 2 or len(parts[1]) != 5 or not parts[1].isalpha():
            post_to_groupme("Send a 5-letter guess like: !guess CRANE")
            return jsonify({"ok": True})

        if state["status"] != "playing":
            post_to_groupme(
                f"Today's game is already over ({state['status']}). "
                f"Word was {state['target']}."
            )
            return jsonify({"ok": True})

        guess = parts[1]
        grid = score_guess(guess, state["target"])
        state["guesses"].append({"user": sender, "word": guess, "grid": grid})

        if guess == state["target"]:
            state["status"] = "won"
            save_state(state)
            post_to_groupme(
                f"{format_board(state)}\n\n{sender} nailed it! 🎉"
            )
        elif len(state["guesses"]) >= 6:
            state["status"] = "lost"
            save_state(state)
            post_to_groupme(
                f"{format_board(state)}\n\nOut of guesses! Word was {state['target']}."
            )
        else:
            save_state(state)
            post_to_groupme(format_board(state))

    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))