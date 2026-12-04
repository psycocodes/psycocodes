"""Draw the GitHub contribution calendar as black-and-white SVGs (light and dark).

Usage: GITHUB_TOKEN=... python3 scripts/contributions.py [login]
Writes assets/contributions-light.svg and assets/contributions-dark.svg.
"""
import json
import os
import sys
import urllib.request
from datetime import date

LOGIN = sys.argv[1] if len(sys.argv) > 1 else "psycocodes"
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount contributionLevel } } } } } }"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "light": {"cells": ["#ebebeb", "#b3b3b3", "#787878", "#3b3b3b", "#000000"], "text": "#6e6e6e"},
    "dark": {"cells": ["#1e1e1e", "#4d4d4d", "#858585", "#c2c2c2", "#ffffff"], "text": "#8b8b8b"},
}
CELL, GAP, LEFT, TOP = 11, 3, 30, 22
STEP = CELL + GAP


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as res:
        body = json.load(res)
    if "errors" in body:
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def svg(calendar, theme):
    weeks = calendar["weeks"]
    width = LEFT + len(weeks) * STEP
    height = TOP + 7 * STEP + 26
    font = 'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="10"'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
           f'<g {font} fill="{theme["text"]}">']
    starts, last_month = [], None
    for i, week in enumerate(weeks):
        month = date.fromisoformat(week["contributionDays"][0]["date"]).strftime("%b")
        if month != last_month:
            starts.append((i, month))
        last_month = month
    # drop a label that would collide with the next one (less than 3 weeks of room)
    for (i, month), nxt in zip(starts, starts[1:] + [(len(weeks), None)]):
        if nxt[0] - i >= 3:
            out.append(f'<text x="{LEFT + i * STEP}" y="{TOP - 8}">{month}</text>')
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="0" y="{TOP + row * STEP + 9}">{label}</text>')
    total = calendar["totalContributions"]
    out.append(f'<text x="{LEFT}" y="{height - 4}">{total:,} contributions in the last year</text></g>')
    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = date.fromisoformat(day["date"]).isoweekday() % 7  # Sunday = 0, like GitHub
            fill = theme["cells"][LEVELS.index(day["contributionLevel"])]
            out.append(f'<rect x="{LEFT + i * STEP}" y="{TOP + row * STEP}" width="{CELL}" height="{CELL}" rx="2" fill="{fill}">'
                       f'<title>{day["contributionCount"]} on {day["date"]}</title></rect>')
    out.append("</svg>\n")
    return "".join(out)


if __name__ == "__main__":
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("Set GITHUB_TOKEN")
    calendar = fetch(token)
    assert calendar["weeks"], "empty calendar"
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
    for name, theme in THEMES.items():
        with open(os.path.join(root, f"contributions-{name}.svg"), "w") as f:
            f.write(svg(calendar, theme))
    print(f"{calendar['totalContributions']} contributions, {len(calendar['weeks'])} weeks")
