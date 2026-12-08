import os
from contextlib import contextmanager

import psycopg2

# Connection settings: edit here or set environment variables
DB_CONFIG = {
    "dbname": os.environ.get("SNAKE_DB_NAME", "snake_db"),
    "user": os.environ.get("SNAKE_DB_USER", "postgres"),
    "password": os.environ.get("SNAKE_DB_PASSWORD", "postgres"),
    "host": os.environ.get("SNAKE_DB_HOST", "localhost"),
    "port": os.environ.get("SNAKE_DB_PORT", "5432"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id SERIAL PRIMARY KEY,
    username VARCHAR(30) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS game_sessions (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id),
    score INTEGER NOT NULL,
    level_reached INTEGER NOT NULL,
    played_at TIMESTAMP NOT NULL DEFAULT NOW()
);
"""


@contextmanager
def cursor():
    """Open a connection, give a cursor, commit on success and always close."""
    conn = psycopg2.connect(connect_timeout=3, **DB_CONFIG)
    try:
        with conn:                       # commits on success, rolls back on error
            with conn.cursor() as cur:
                yield cur
    finally:
        conn.close()


def init_db():
    """Create the tables if they do not exist. Returns True if the database works."""
    try:
        with cursor() as cur:
            cur.execute(SCHEMA)
        return True
    except Exception:                    # the game must keep working without a database
        return False


def save_result(username, score, level):
    """Save one finished game (username, score, level_reached, timestamp)."""
    try:
        with cursor() as cur:
            cur.execute("INSERT INTO players (username) VALUES (%s) "
                        "ON CONFLICT (username) DO NOTHING", (username,))
            cur.execute("SELECT id FROM players WHERE username = %s", (username,))
            player_id = cur.fetchone()[0]
            cur.execute("INSERT INTO game_sessions (player_id, score, level_reached) "
                        "VALUES (%s, %s, %s)", (player_id, score, level))
        return True
    except Exception:
        return False


def top10():
    """Top 10 all-time scores as (username, score, level_reached, played_at), or None on error."""
    try:
        with cursor() as cur:
            cur.execute("SELECT p.username, s.score, s.level_reached, s.played_at "
                        "FROM game_sessions s JOIN players p ON p.id = s.player_id "
                        "ORDER BY s.score DESC, s.played_at ASC LIMIT 10")
            return cur.fetchall()
    except Exception:
        return None


def personal_best(username):
    """Best score of this player (0 if none or if the database is unavailable)."""
    try:
        with cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(s.score), 0) FROM game_sessions s "
                        "JOIN players p ON p.id = s.player_id WHERE p.username = %s", (username,))
            return cur.fetchone()[0]
    except Exception:
        return 0