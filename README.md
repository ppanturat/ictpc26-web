# ICTPC26 website

> **Archived event site.** ICTPC26 took place on February 3–4, 2026. This repository is kept as a
> record of the event and as a portfolio project; the current edition has its own site (ICTPC27).

The official website of **ICTPC26** (ICT Programming Competition 2026), an ICPC-style team programming
contest for B.Sc. ICT and DST students at the Faculty of Information and Communication Technology,
Mahidol University, held as part of the faculty's _ICT Cup 2025_ together with Dev Club.

Teams of one to three students had three hours to solve 26 problems in C, C++, Python or Java, judged
on [DOMjudge](https://www.domjudge.org/). Forty-three teams registered.

<!-- TODO: add docs/screenshots/home.png -->

![Home page](docs/screenshots/home.png)

![Final scoreboard with a team's submissions for one problem](docs/screenshots/scores.png)

## What the site does

| Page     | Path        | Content                                                                                                                                   |
| -------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Home     | `/`         | Event header and a menu of all pages, plus links to the problem sets (HackerRank), the LINE OpenChat, Instagram and the ICTPC25 contests. |
| About    | `/about`    | What ICT Cup, ICTPC and Dev Club are.                                                                                                     |
| Rules    | `/rules`    | Rules and guidelines in tabs (sidebar on desktop, Previous/Next buttons on mobile).                                                       |
| Schedule | `/schedule` | Practice day and competition day timetables.                                                                                              |
| Teams    | `/teams`    | The 43 registered teams, from a saved snapshot of the registration sheet (student IDs masked, e.g. `6688xxx`).                            |
| Scores   | `/scores`   | The final scoreboard exported from DOMjudge. Click a problem cell for that team's submissions, or a team name for team details.           |

### Teams data

For the archive, `/teams` is served from `static/data/teams.csv`, a snapshot of the registration Google
Sheet the site read live during the event. It holds only the columns the page uses, with IDs already
masked, because everything under `static/` is publicly downloadable.

If `SHEET_URL` is set (see [Environment variables](#environment-variables)), `/teams` reads that published
sheet instead, with a 10 s timeout and a five-minute in-memory cache. If the sheet can't be read, it falls
back to the last good list, then to the snapshot; if every source fails, the page shows a short message
instead of an error. With `SHEET_URL` set, regenerate the snapshot with:

```sh
python scripts/snapshot_teams.py
```

## Tech stack

- **Python 3.12+ / Flask 3**: one small app (`app.py`) with Jinja templates
- **Plain CSS and JavaScript**: no build step; Bootstrap 5 (CDN) supplies the CSS reset and the
  scoreboard's grid, table and modal styles
- **DOMjudge 9** static scoreboard export, with jQuery, the Bootstrap JS bundle and Font Awesome
- **Google Sheets** (published CSV) for team registrations during the event; a CSV snapshot now
- **Vercel** for hosting
- **pytest**, **ruff** and **prettier** for tests, linting and formatting

## Project structure

```
.
├── app.py                      # Flask app: routes + team list (snapshot or sheet)
├── scripts/
│   └── snapshot_teams.py       # writes static/data/teams.csv from SHEET_URL
├── templates/
│   ├── base.html               # <head>, header image, marquee
│   ├── layouts/page.html       # sub-page layout: back button + boxed title
│   ├── partials/
│   │   ├── macros.html         # corners(), menu_box(), wide_card()
│   │   └── marquee.html
│   ├── index.html  about.html  rules.html  schedule.html  teams.html  scores.html
│   └── scoreboard/
│       └── final_scoreboard.html   # GENERATED DOMjudge export, included by scores.html
├── static/
│   ├── css/
│   │   ├── colors.css          # every color, as CSS variables
│   │   ├── base.css            # fonts, page themes, header image, marquee
│   │   ├── components.css      # back button, title box, corners, content box
│   │   └── pages/              # one small file per page
│   ├── js/                     # glow.js (home), rules-tabs.js (rules)
│   ├── images/                 # logos, backgrounds, menu icons
│   ├── data/teams.csv          # masked snapshot of the team sheet
│   └── scoreboard/             # DOMjudge assets (CSS, JS, fonts, team photos, submissions JSON), unmodified
├── tests/test_app.py
├── requirements.txt            # runtime dependencies (used by Vercel)
├── requirements-dev.txt        # + pytest, ruff
└── vercel.json
```

## Running locally

```sh
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

flask --app app run --debug      # http://127.0.0.1:5000
```

Tests, lint and formatting:

```sh
pytest
ruff check . && ruff format --check .
npx prettier --check .           # CSS and JS only; templates are excluded
```

## Environment variables

| Variable    | Required | Description                                                                                                                                   |
| ----------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `SHEET_URL` | No       | Published-to-web CSV URL of the team registration sheet. When unset (the default), `/teams` uses `static/data/teams.csv`. See `.env.example`. |

Flask does not read `.env` unless `python-dotenv` is installed, so either install it or set the variable
in your shell (`export SHEET_URL=...`, or `$env:SHEET_URL = "..."` in PowerShell).

## Deployment (Vercel)

`vercel.json` builds `app.py` with the `@vercel/python` runtime and routes every request, including
`/static/...`, to the Flask app. Vercel installs dependencies from `requirements.txt`.

1. Import the repository in Vercel (or run `vercel` from the project root).
2. No environment variables are required. Set `SHEET_URL` under _Project → Settings → Environment Variables_ only to read a live sheet.
3. With the Vercel Git integration, each push to the production branch redeploys the site.

## Notes on the scoreboard export

`templates/scoreboard/final_scoreboard.html` is DOMjudge's public scoreboard page saved after the
contest, with asset paths changed to `url_for('static', filename='scoreboard/...')`. Treat it as
generated: don't edit it by hand. The vendor files in `static/scoreboard/` are kept exactly as DOMjudge
shipped them.
