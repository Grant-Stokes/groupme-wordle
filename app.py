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

from words_clean import WORDS

app = Flask(__name__)

BOT_ID = os.environ.get("GROUPME_BOT_ID", "").strip()
STATE_PATH = Path(os.environ.get("WORDLE_STATE_PATH", "wordle_state.json"))
MAX_GUESSES = 6


def log(msg: str) -> None:
    print(msg, file=sys.stdout, flush=True)


def today_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def target_for_date(date_str: str) -> str:
    digest = hashlib.sha256(date_str.encode("utf-8")).hexdigest()
    idx = int(digest, 16) % len(WORDS)
    return WORDS[idx].upper()


def pick_new_target(exclude: str | None = None) -> str:
    excluded = exclude.upper() if exclude else None
    choices = [w.upper() for w in WORDS if w.upper() != excluded] if excluded else [w.upper() for w in WORDS]
    return random.choice(choices)


def default_state(date_str: str, round_num: int = 1, target: str | None = None) -> dict[str, Any]:
    return {
        "date": date_str,
        "round": round_num,
        "target": (target or target_for_date(date_str)).upper(),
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
    if isinstance(raw.get("target"), str):
        raw["target"] = raw["target"].upper()
    return raw


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_PATH.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp_path.replace(STATE_PATH)


def score_guess(guess: str, target: str) -> str:
    """Two-pass Wordle scoring so duplicate letters are counted accurately."""
    guess = guess.upper()
    target = target.upper()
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


def letter_summary(guesses: list[dict[str, Any]]) -> dict[str, list[str]]:
    status: dict[str, str] = {}
    priority = {"⬜": 1, "🟨": 2, "🟩": 3}
    normalize = {
        "🟩": "🟩",
        "GREEN": "🟩",
        "🟨": "🟨",
        "YELLOW": "🟨",
        "⬜": "⬜",
        "WHITE": "⬜",
        "GRAY": "⬜",
        "GREY": "⬜",
        "🟪": "⬜",
        "PURPLE": "⬜",
    }

    for entry in guesses:
        word = str(entry.get("guess", "")).upper()
        raw_tiles = str(entry.get("tiles", "")).replace("\ufe0f", "")
        tiles = [normalize.get(t, t) for t in raw_tiles if t.strip()]
        for ch, tile in zip(word, tiles):
            if tile not in priority:
                continue
            if priority[tile] > priority.get(status.get(ch, ""), 0):
                status[ch] = tile

    return {
        "greens": sorted(k for k, v in status.items() if v == "🟩"),
        "yellows": sorted(k for k, v in status.items() if v == "🟨"),
        "ruled_out": sorted(k for k, v in status.items() if v == "⬜"),
        "all_used": sorted(status.keys()),
    }


def format_letters(guesses: list[dict[str, Any]]) -> str:
    if not guesses:
        return "Letters: none yet"

    summary = letter_summary(guesses)
    parts = ["Letters used:"]
    if summary["greens"]:
        parts.append("🟩 " + ", ".join(summary["greens"]))
    if summary["yellows"]:
        parts.append("🟨 " + ", ".join(summary["yellows"]))
    if summary["ruled_out"]:
        parts.append("⬜ " + ", ".join(summary["ruled_out"]))
    return "\n".join(parts)


def format_board(state: dict[str, Any]) -> str:
    guesses = state["guesses"]
    round_num = state.get("round", 1)
    header = f"Wordle ({state['date']} • Round {round_num}) — {len(guesses)}/{MAX_GUESSES}"

    lines = [header]
    for i, entry in enumerate(guesses, start=1):
        guess_upper = str(entry["guess"]).upper()
        lines.append(f"{i}. {entry['tiles']}  {guess_upper} ({entry['player']})")

    lines.append(format_letters(guesses))

    target_upper = str(state["target"]).upper()
    if state["solved_by"]:
        lines.append(f"Solved by {state['solved_by']}! Send !newword to start the next round.")
    elif state["game_over"]:
        lines.append(f"Out of guesses! Word was {target_upper}. Send !newword to start the next round.")

    return "\n".join(lines)


def start_new_round(player: str) -> str:
    current = load_state()
    next_round = current.get("round", 1) + 1
    new_target = pick_new_target(exclude=current.get("target"))
    state = default_state(today_str(), round_num=next_round, target=new_target)
    save_state(state)
    return f"{player} started a new word!\n" + format_board(state)


def handle_guess(player: str, guess: str) -> str:
    state = load_state()
    clean = "".join(ch for ch in guess.upper() if ch.isalpha())

    if len(clean) != 5:
        return "Guesses must be exactly 5 letters (example: !guess CRANE)."

    if state["game_over"]:
        return (
            f"Round {state.get('round', 1)} is already finished! "
            f"Send !newword to start a fresh word.\n" + format_board(state)
        )

    target_upper = str(state["target"]).upper()
    tiles = score_guess(clean, target_upper)
    state["guesses"].append({"player": player, "guess": clean, "tiles": tiles})

    if clean == target_upper:
        state["solved_by"] = player
        state["game_over"] = True
    elif len(state["guesses"]) >= MAX_GUESSES:
        state["game_over"] = True

    save_state(state)
    return format_board(state)


def post_to_groupme(text: str) -> dict[str, Any]:
    if not BOT_ID or BOT_ID == "YOUR_BOT_ID_HERE":
        log(f"[DRY RUN] {text}")
        return {"sent": False, "reason": "missing_bot_id"}

    try:
        resp = requests.post(
            "https://api.groupme.com/v3/bots/post",
            json={"bot_id": BOT_ID, "text": text},
            timeout=10,
        )
        log(f"[GROUPME POST] status={resp.status_code} body={resp.text}")
        return {"sent": resp.status_code in (200, 202), "status": resp.status_code, "body": resp.text}
    except Exception as exc:
        log(f"[GROUPME POST ERROR] {exc!r}")
        return {"sent": False, "error": repr(exc)}


@app.get("/")
def index():
    return jsonify({"ok": True, "service": "groupme-wordle"}), 200


@app.get("/health")
def health():
    return jsonify({"ok": True}), 200


@app.post("/webhook")
def webhook():
    data = request.get_json(silent=True) or {}
    sender_type = data.get("sender_type")
    sender_name = (data.get("name") or "Player").strip()
    text = (data.get("text") or "").strip()

    log(f"[WEBHOOK] sender_type={sender_type!r} name={sender_name!r} text={text!r}")

    if sender_type == "bot":
        return jsonify({"ok": True, "ignored": "bot"}), 200

    try:
        lower = text.lower()
        result: dict[str, Any] = {"ok": True, "matched": False}

        if lower == "!wordle":
            state = load_state()
            result = {"ok": True, "matched": True, "post": post_to_groupme(format_board(state))}
        elif lower == "!letters":
            state = load_state()
            result = {"ok": True, "matched": True, "post": post_to_groupme(format_letters(state["guesses"]))}
        elif lower == "!newword":
            result = {"ok": True, "matched": True, "post": post_to_groupme(start_new_round(sender_name))}
        elif lower.startswith("!guess"):
            parts = text.split(maxsplit=1)
            guess = parts[1].strip() if len(parts) > 1 else ""
            result = {"ok": True, "matched": True, "post": post_to_groupme(handle_guess(sender_name, guess))}

        return jsonify(result), 200
    except Exception as exc:
        log(f"[WEBHOOK ERROR] {exc!r}")
        return jsonify({"ok": False, "error": repr(exc)}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)