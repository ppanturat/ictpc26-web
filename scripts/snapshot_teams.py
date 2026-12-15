"""Save a masked snapshot of the team registration sheet.

Writes static/data/teams.csv, which app.py serves on /teams when the live
Google Sheet can't be read. Only the columns the site uses are kept, and
student IDs are masked before writing, because files under static/ are
publicly downloadable.

Usage (from the repository root, with SHEET_URL set):
    python scripts/snapshot_teams.py
"""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import MAX_TEAM_SIZE, SHEET_URL, SNAPSHOT_PATH, download_sheet_csv, mask_student_id, parse_teams_csv  # noqa: E402

COLUMNS = ["Team Name"] + [
    f"Member {n} {field}" for n in range(1, MAX_TEAM_SIZE + 1) for field in ("ID", "Program")
]


def main() -> None:
    if not SHEET_URL:
        sys.exit("Set SHEET_URL to the sheet's published CSV URL first (see .env.example).")
    text = download_sheet_csv()
    parse_teams_csv(text)  # raises ValueError if this isn't the registration sheet

    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        out = {column: row.get(column) or "" for column in COLUMNS}  # values kept as-is
        for n in range(1, MAX_TEAM_SIZE + 1):
            student_id = out[f"Member {n} ID"].strip().strip("u ")
            out[f"Member {n} ID"] = mask_student_id(student_id) if student_id else ""
        rows.append(out)

    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SNAPSHOT_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} teams to {SNAPSHOT_PATH}")


if __name__ == "__main__":
    main()
