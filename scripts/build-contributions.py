#!/usr/bin/env python3
"""Draw assets/contribution.svg from the GitHub contribution calendar.

Uses only the Python standard library. The access token is read from the
GITHUB_TOKEN environment variable and is never printed or written to disk.

  python scripts/build-contributions.py                  fetch from the GitHub API
  python scripts/build-contributions.py --input cal.json --end 2027-01-01
                                                          use a saved API response

The image always covers 365 complete days, ending yesterday (UTC) by default.

If anything about the data looks wrong, the script stops with an error and
leaves the existing image untouched.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "assets" / "contribution.svg"
RANGE_DAYS = 365
REFRESH_DAYS = 7  # redraw once the saved dates are this old, even with no new activity

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
COLOURS = ["#221929", "#5A3350", "#774568", "#C28CAB", "#F8EDF3"]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
ROSE, TINT, IVORY = "#C28CAB", "#D4ABC5", "#F8EDF3"


def date_range(end):
    """First and last day of the 365-day window that finishes on `end`."""
    return end - dt.timedelta(RANGE_DAYS - 1), end


def yesterday():
    return dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(1)


def variables(login, start, end):
    return {"login": login, "from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"}


def fetch(login, start, end):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("error: GITHUB_TOKEN is not set")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables(login, start, end)}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-contributions",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"error: GitHub API returned HTTP {error.code}")
    except (urllib.error.URLError, TimeoutError, ValueError):
        sys.exit("error: could not read a valid response from the GitHub API")


def is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def parse(payload, start, end):
    """Return (total, [(date, count, level), ...]) for start to end, after checking the data."""
    if not isinstance(payload, dict):
        sys.exit("error: the response is not in the expected format")
    if payload.get("errors"):
        sys.exit("error: the GitHub API reported a problem with the request")
    try:
        calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        reported = calendar["totalContributions"]
        raw = [d for week in calendar["weeks"] for d in week["contributionDays"]]
        days = [(d["date"], d["contributionCount"], d["contributionLevel"]) for d in raw]
    except (KeyError, TypeError):
        sys.exit("error: the contribution data is missing or not in the expected format")

    if not is_count(reported) or not all(is_count(count) for _, count, _ in days):
        sys.exit("error: contribution counts must be whole numbers of zero or more")
    if not all(isinstance(level, str) and level in LEVELS for _, _, level in days):
        sys.exit("error: unknown contribution level")
    if not all(isinstance(day, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) for day, _, _ in days):
        sys.exit("error: dates must look like 2027-01-31")
    try:
        days = sorted((dt.date.fromisoformat(day), count, LEVELS.index(level)) for day, count, level in days)
    except ValueError:
        sys.exit("error: the calendar contains an impossible date")

    everything = sum(count for _, count, _ in days)
    days = [d for d in days if start <= d[0] <= end]
    expected = [start + dt.timedelta(i) for i in range((end - start).days + 1)]
    if [d[0] for d in days] != expected:
        sys.exit("error: the calendar has missing, repeated or out-of-range days")
    total = sum(count for _, count, _ in days)
    if reported not in (total, everything):
        sys.exit("error: daily counts do not add up to the reported total")

    if any((count == 0) != (level == 0) for _, count, level in days):
        sys.exit("error: contribution levels do not match the counts")
    bands = [[c for _, c, level in days if level == n] for n in range(5)]
    bands = [band for band in bands if band]
    if any(max(low) >= min(high) for low, high in zip(bands, bands[1:])):
        sys.exit("error: contribution levels do not match the counts")
    return total, days


def nice(day):
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def activity_key(days):
    active = "\n".join(f"{d}:{c}:{level}" for d, c, level in days if c)
    return hashlib.sha256(active.encode()).hexdigest()[:16]


def is_current(days):
    """True if the saved image already shows this activity and is recent."""
    if not OUTPUT.exists():
        return False
    saved = OUTPUT.read_text(encoding="utf-8")
    key = re.search(r'data-activity="([0-9a-f]+)"', saved)
    until = re.search(r'data-until="([0-9-]+)"', saved)
    if not key or not until:
        return False
    age = days[-1][0] - dt.date.fromisoformat(until[1])
    # A negative age means the saved image claims dates we have not reached yet.
    return key[1] == activity_key(days) and dt.timedelta(0) <= age < dt.timedelta(REFRESH_DAYS)


def draw(login, total, days):
    cell, pitch, left, top = 16, 20, 96, 104
    start = days[0][0]
    offset = (start.weekday() + 1) % 7  # columns start on Sunday
    columns = (len(days) + offset - 1) // 7 + 1
    left += (53 - columns) * pitch // 2
    first, last = nice(start), nice(days[-1][0])
    noun = "contribution" if total == 1 else "contributions"
    groups = {level: [] for level in range(5)}
    months, previous = [], None
    for i, (day, _, level) in enumerate(days):
        column, row = divmod(i + offset, 7)
        x, y = left + column * pitch, top + row * pitch
        groups[level].append(f"M{x} {y}h{cell}v{cell}h-{cell}z")
        if day.day == 1 and column < columns - 1:
            months.append((x, MONTHS[day.month - 1]))
    cells = "\n".join(
        f'  <path fill="{COLOURS[level]}" stroke="{COLOURS[level]}" d="{"".join(path)}"/>'
        for level, path in groups.items() if path
    )
    labels = "".join(f'<text x="{x}" y="90">{name}</text>' for x, name in months)
    weekdays = "".join(
        f'<text x="{left - 14}" y="{top + row * pitch + 13}">{name}</text>'
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    legend = "".join(
        f'<rect x="{992 + i * 22}" y="260" width="{cell}" height="{cell}" rx="2" fill="{c}"/>'
        for i, c in enumerate(COLOURS)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" height="300" role="img" aria-labelledby="contribution-title contribution-desc" data-activity="{activity_key(days)}" data-until="{days[-1][0]}">
  <title id="contribution-title">{total} GitHub {noun}, {first} to {last}</title>
  <desc id="contribution-desc">Contribution calendar for {escape(login)}. Each square is one day, and lighter squares mean more contributions. {sum(1 for d in days if d[1])} days had at least one contribution.</desc>
  <rect x=".75" y=".75" width="1198.5" height="298.5" rx="14" fill="#110D17" stroke="#774568" stroke-opacity=".45" stroke-width="1.5"/>
  <g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace" font-size="16" fill="{TINT}">
    <text x="48" y="46" font-size="18" letter-spacing="2" fill="{ROSE}">CONTRIBUTION ACTIVITY</text>
    <text x="1152" y="46" text-anchor="end">{first} to {last}</text>
    <g>{labels}</g>
    <g text-anchor="end" font-size="14">{weekdays}</g>
    <text x="48" y="275" font-size="20" fill="{IVORY}">{total} {noun}</text>
    <text x="980" y="274" text-anchor="end">Less</text>
    <text x="1152" y="274" text-anchor="end">More</text>
  </g>
  <g stroke-width="2" stroke-linejoin="round">
{cells}
  </g>
  {legend}
</svg>
'''


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sys.exit("error: could not read the saved response")


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Draw the contribution calendar.")
    parser.add_argument("--login", default="amishasharma2220")
    parser.add_argument("--input", type=pathlib.Path, help="saved GitHub API response")
    parser.add_argument("--end", type=dt.date.fromisoformat, default=None, help="last day to show")
    args = parser.parse_args(arguments)
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", args.login):
        sys.exit("error: that is not a valid GitHub username")
    start, end = date_range(args.end or yesterday())
    payload = load(args.input) if args.input else fetch(args.login, start, end)
    total, days = parse(payload, start, end)
    if is_current(days):
        print("No new activity. Image left unchanged.")
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(draw(args.login, total, days), encoding="utf-8")
    temporary.replace(OUTPUT)
    print(f"Drew {total} contributions, {start} to {end}.")


if __name__ == "__main__":
    main()
