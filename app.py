"""ICTPC26 event website (archived).

A small Flask app that serves the event pages. Every page is a static
template except /teams, which lists the registered teams from a saved,
masked snapshot (static/data/teams.csv). If SHEET_URL is set, the list is
read from that published Google Sheet (CSV) instead, with the snapshot as
fallback.
"""

from __future__ import annotations

import csv
import io
import logging
import os
import time
from pathlib import Path
from typing import TypedDict

import requests
from flask import Flask, render_template

# Optional published-to-web CSV URL of the team registration sheet (see
# .env.example). When empty, /teams is served from the snapshot only.
SHEET_URL = os.environ.get("SHEET_URL", "").strip()
SHEET_TIMEOUT_SECONDS = 10
CACHE_TTL_SECONDS = 5 * 60
MAX_TEAM_SIZE = 3
VISIBLE_ID_DIGITS = 4  # student IDs are shown as e.g. 6688xxx

TEAMS_ERROR_MESSAGE = "The team list couldn't be loaded right now. Please try again in a few minutes."

app = Flask(__name__)
logger = logging.getLogger(__name__)

# Masked copy of the sheet: the team list when SHEET_URL is not set, and the
# fallback when it can't be read. Regenerate with scripts/snapshot_teams.py.
SNAPSHOT_PATH = Path(app.root_path) / "static" / "data" / "teams.csv"


class Team(TypedDict):
    name: str
    program: str  # e.g. "ICT" or "DST, ICT" for a mixed team
    members: list[str]  # masked student IDs


# --- Team data -------------------------------------------------------------


def mask_student_id(student_id: str) -> str:
    """Keep the first VISIBLE_ID_DIGITS characters and replace the rest with "x".

    >>> mask_student_id("6688123")
    '6688xxx'
    """
    visible = student_id[:VISIBLE_ID_DIGITS]
    return visible + "x" * (len(student_id) - len(visible))


def parse_teams_csv(text: str) -> list[Team]:
    """Parse the registration sheet CSV into teams, sorted by name (A-Z).

    Expected columns: "Team Name", then "Member N ID" and "Member N Program"
    for N = 1..3. Blank member columns are skipped, a stray "u" around an ID
    (e.g. "u6788123") is removed, and IDs are masked with mask_student_id()
    because this is a public archive. A team's program is the sorted,
    comma-separated set of its members' programs.

    Raises ValueError if the text doesn't look like the registration sheet
    (e.g. an HTML error page returned instead of the CSV).
    """
    reader = csv.DictReader(io.StringIO(text))
    if "Team Name" not in (reader.fieldnames or []):
        raise ValueError("Not the team registration CSV (no 'Team Name' column)")

    teams: list[Team] = []
    for row in reader:
        members: list[str] = []
        programs: set[str] = set()
        for n in range(1, MAX_TEAM_SIZE + 1):
            student_id = (row.get(f"Member {n} ID") or "").strip()
            if student_id:
                members.append(mask_student_id(student_id.strip("u ")))
            program = (row.get(f"Member {n} Program") or "").strip()
            if program:
                programs.add(program)

        teams.append(
            {
                "name": row.get("Team Name", "Unknown"),
                "program": ", ".join(sorted(programs)),
                "members": members,
            }
        )

    return sorted(teams, key=lambda team: team["name"].lower())


def download_sheet_csv() -> str:
    """Download the sheet as CSV text. Raises requests.RequestException on failure."""
    if not SHEET_URL:
        raise requests.RequestException("SHEET_URL is not set")
    response = requests.get(SHEET_URL, timeout=SHEET_TIMEOUT_SECONDS)
    response.raise_for_status()
    response.encoding = "utf-8"  # the sheet contains Thai text and emoji
    return response.text


def fetch_teams() -> list[Team]:
    """Download and parse the live sheet."""
    return parse_teams_csv(download_sheet_csv())


def load_snapshot() -> list[Team] | None:
    """Parse the saved snapshot, or return None if it is missing or invalid."""
    try:
        return parse_teams_csv(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, csv.Error):
        logger.exception("Could not load the team snapshot %s", SNAPSHOT_PATH)
        return None


_teams_cache: dict = {"teams": None, "fetched_at": 0.0}


def get_teams() -> list[Team] | None:
    """Return the team list.

    Without SHEET_URL this is the saved snapshot. With it, the sheet is read
    and cached in memory for CACHE_TTL_SECONDS; if it can't be read, falls
    back to the last good list (even if stale), then to the snapshot.
    Returns None only if every source fails.
    """
    if not SHEET_URL:
        return load_snapshot()

    is_fresh = time.monotonic() - _teams_cache["fetched_at"] < CACHE_TTL_SECONDS
    if _teams_cache["teams"] is not None and is_fresh:
        return _teams_cache["teams"]

    try:
        teams = fetch_teams()
    except (requests.RequestException, ValueError, csv.Error):
        logger.exception("Could not load the team sheet")
        if _teams_cache["teams"] is not None:
            return _teams_cache["teams"]
        return load_snapshot()

    _teams_cache.update(teams=teams, fetched_at=time.monotonic())
    return teams


# --- Routes ----------------------------------------------------------------


@app.route("/")
def home() -> str:
    return render_template("index.html")


@app.route("/about")
def about() -> str:
    return render_template("about.html")


@app.route("/rules")
def rules() -> str:
    return render_template("rules.html")


@app.route("/schedule")
def schedule() -> str:
    return render_template("schedule.html")


@app.route("/scores")
def scores() -> str:
    """Final scoreboard (static DOMjudge export)."""
    return render_template("scores.html")


@app.route("/teams")
def teams() -> str:
    """Registered teams, from the saved snapshot (or the Google Sheet if SHEET_URL is set)."""
    team_list = get_teams()
    if team_list is None:
        return render_template("teams.html", teams=None, error=TEAMS_ERROR_MESSAGE)
    return render_template("teams.html", teams=team_list, error=None)


if __name__ == "__main__":
    app.run(debug=True)
