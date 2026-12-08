import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE, "settings.json")
LEADERBOARD_FILE = os.path.join(BASE, "leaderboard.json")

DEFAULT_SETTINGS = {"sound": True, "car_color": "blue", "difficulty": "normal"}


def _load(path, default):
    """Read a JSON file; return the default if it is missing or broken."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    data = _load(SETTINGS_FILE, {})
    if isinstance(data, dict):
        settings.update(data)
    return settings


def save_settings(settings):
    _save(SETTINGS_FILE, settings)


def load_leaderboard():
    data = _load(LEADERBOARD_FILE, [])
    return data if isinstance(data, list) else []


def add_score(name, score, distance, coins):
    """Add a result and keep only the top 10 by score."""
    board = load_leaderboard()
    board.append({"name": name, "score": int(score),
                  "distance": int(distance), "coins": int(coins)})
    board.sort(key=lambda r: r["score"], reverse=True)
    board = board[:10]
    _save(LEADERBOARD_FILE, board)
    return board