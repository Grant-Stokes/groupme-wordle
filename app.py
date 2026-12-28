import json
import os
import random
import re
import urllib.request
from flask import Flask, request, jsonify

from words_clean import WORDS

app = Flask(__name__)

GROUPME_BOT_ID = os.environ.get("GROUPME_BOT_ID", "")
STATE_FILE = os.environ.get("STATE_FILE", "wordle_state.json")
MAX_GUESSES = 6

COLOR_EMOJI = {"green": "🟩", "yellow": "🟨", "gray": "⬜"}
COLOR_RANK = {"gray": 0, "yellow": 1, "green": 2}

VALID_WORDS = {w.strip().lower() for w in WORDS if len(w.strip()) == 5 and w.strip().isalpha()}
ANSWER_WORDS = sorted(VALID_WORDS)


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "target" in data:
                    return data
        except (OSError, json.JSONDecodeError):
            pass

    state = new_game_state({})
    save_state(state)
    return state


def save_state(state: dict) -> None:
    tmp_file = f"{STATE_FILE}.tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp_file, STATE_FILE)


def new_game_state(existing_stats: dict | None = None) -> dict:
    return {
        "target": random.choice(ANSWER_WORDS),
        "guesses": [],          # list of {"word": str, "sender": str, "colors": list[str]}
        "status": "playing",    # "playing" | "won" | "lost"
        "letter_colors": {},    # {"A": "green" | "yellow" | "gray"}
        "used_letters": [],     # letters guessed at least once
        "green_letters": [],    # letters confirmed exact (always shown)
        "yellow_letters": [],   # letters confirmed in word (always shown)
        "stats": existing_stats if isinstance(existing_stats, dict) else {},
    }


def score_guess(guess: str, target: str) -> list[str]:
    guess = guess.strip().lower()
    target = target.strip().lower()
    colors = ["gray"] * 5
    remaining = {}

    # Pass 1: exact matches (green)
    for i in range(5):
        if guess[i] == target[i]:
            colors[i] = "green"
        else:
            remaining[target[i]] = remaining.get(target[i], 0) + 1

    # Pass 2: misplaced matches (yellow)
    for i in range(5):
        ch = guess[i]
        if colors[i] == "gray" and remaining.get(ch, 0) > 0:
            colors[i] = "yellow"
            remaining[ch] -= 1

    return colors


def colors_to_emoji(colors: list[str]) -> str:
    return "".join(COLOR_EMOJI.get(c, "⬜") for c in colors)


def update_letter_sets(state: dict, guess: str, colors: list[str]) -> None:
    letter_colors = state.get("letter_colors", {})
    used = set(state.get("used_letters", []))
    greens = set(state.get("green_letters", []))
    yellows = set(state.get("yellow_letters", []))

    for ch, col in zip(guess, colors):
        upper = ch.upper()
        used.add(upper)

        prev = letter_colors.get(upper, "gray")
        if COLOR_RANK.get(col, 0) > COLOR_RANK.get(prev, 0):
            letter_colors[upper] = col

        if col == "green":
            greens.add(upper)
            yellows.discard(upper)
        elif col == "yellow" and upper not in greens:
            yellows.add(upper)

    state["letter_colors"] = letter_colors
    state["used_letters"] = sorted(used)
    state["green_letters"] = sorted(greens)
    state["yellow_letters"] = sorted(yellows)


def format_board(state: dict) -> str:
    lines = [f"Wordle ({len(state['guesses'])}/{MAX_GUESSES})"]
    for entry in state["guesses"]:
        tiles = colors_to_emoji(entry["colors"])
        word_spaced = " ".join(entry["word"].upper())
        lines.append(f"{tiles}  {word_spaced}  ({entry['sender']})")

    letter_colors = state.get("letter_colors", {})
    used_letters = sorted(state.get("used_letters", []))

    if used_letters:
        used_display = " ".join(
            f"{COLOR_EMOJI.get(letter_colors.get(ch, 'gray'), '⬜')}{ch}"
            for ch in used_letters
        )
    else:
        used_display = "none"

    greens = " ".join(f"🟩{ch}" for ch in state.get("green_letters", [])) or "none"
    yellows = " ".join(f"🟨{ch}" for ch in state.get("yellow_letters", [])) or "none"

    lines.append(f"Green: {greens}")
    lines.append(f"Yellow: {yellows}")
    lines.append(f"Used: {used_display}")
    return "\n".join(lines)


def format_stats(state: dict) -> str:
    stats = state.get("stats", {})
    if not stats:
        return "No stats recorded yet."
    rows = ["Player Stats:"]
    for player, s in sorted(stats.items(), key=lambda x: (-x[1].get("wins", 0), x[0])):
        wins = s.get("wins", 0)
        guesses = s.get("guesses", 0)
        rows.append(f"- {player}: {wins} wins, {guesses} guesses")
    return "\n".join(rows)


def send_groupme_message(text: str) -> None:
    if not GROUPME_BOT_ID:
        app.logger.warning("GROUPME_BOT_ID not set; message not sent:\n%s", text)
        return

    payload = json.dumps({"bot_id": GROUPME_BOT_ID, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.groupme.com/v3/bots/post",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
    except Exception as exc:
        app.logger.error("GroupMe post failed: %s", exc)


@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "word_count": len(ANSWER_WORDS)})


@app.route("/webhook", methods=["POST"])
@app.route("/callback", methods=["POST"])
def callback():
    data = request.get_json(silent=True) or {}
    if data.get("sender_type") == "bot":
        return jsonify({"status": "ignored"}), 200

    text = (data.get("text") or "").strip()
    sender = (data.get("name") or "Player").strip()
    lower_text = text.lower()

    state = load_state()

    if lower_text == "!newword":
        state = new_game_state(state.get("stats", {}))
        save_state(state)
        send_groupme_message(f"New Wordle started! Guess a 5-letter word ({MAX_GUESSES} tries).")
        return jsonify({"status": "reset"}), 200

    if lower_text == "!board":
        send_groupme_message(format_board(state))
        return jsonify({"status": "board"}), 200

    if lower_text == "!stats":
        send_groupme_message(format_stats(state))
        return jsonify({"status": "stats"}), 200

    match = re.fullmatch(r"(?:!guess\s+)?([a-zA-Z]{5})", text)
    if not match:
        return jsonify({"status": "ignored"}), 200

    if state["status"] != "playing":
        send_groupme_message(
            f"Round is over ({state['status']}). Word was {state['target'].upper()}. Use !newword to play again."
        )
        return jsonify({"status": "round_over"}), 200

    guess = match.group(1).lower()
    if guess not in VALID_WORDS:
        send_groupme_message(f"'{guess.upper()}' isn't in the word list.")
        return jsonify({"status": "invalid_word"}), 200

    colors = score_guess(guess, state["target"])
    state["guesses"].append({"word": guess, "sender": sender, "colors": colors})
    update_letter_sets(state, guess, colors)

    player_stats = state["stats"].setdefault(sender, {"wins": 0, "guesses": 0})
    player_stats["guesses"] += 1

    reply = format_board(state)
    if guess == state["target"]:
        state["status"] = "won"
        player_stats["wins"] += 1
        reply += f"\nSolved by {sender}! Word: {state['target'].upper()} (use !newword for next round)."
    elif len(state["guesses"]) >= MAX_GUESSES:
        state["status"] = "lost"
        reply += f"\nOut of guesses! Word was {state['target'].upper()} (use !newword for next round)."

    save_state(state)
    send_groupme_message(reply)
    return jsonify({"status": "scored", "colors": colors}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)