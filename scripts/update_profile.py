"""Refresh the profile's public GitHub activity and three featured star counts."""
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OWNER = "bogs-19"
PROJECTS = ("GeoVision", "film-explorer-web", "fashion-store")
INK, PAPER = "#070B14", "#F6EFDF"
YELLOW, BLUE, GREEN, RED = "#FFDC19", "#378BFF", "#12D982", "#FF4545"
DAY = timedelta(days=1)


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", "query=" + query, "-f", "login=" + OWNER]
    for key, value in variables.items():
        args.extend(["-f", f"{key}={value}"])
    response = json.loads(subprocess.check_output(args, timeout=60))
    if response.get("errors"):
        raise RuntimeError(response["errors"])
    return response["data"]["user"]


def fetch(today):
    fields = " ".join(
        f'repo{i}: repository(name: "{name}") {{ stargazerCount }}'
        for i, name in enumerate(PROJECTS)
    )
    user = graphql("""
        query($login: String!) {
          user(login: $login) {
            createdAt
            pullRequests { totalCount }
            issues { totalCount }
            """ + fields + """
          }
        }""")
    stars = {name: user[f"repo{i}"]["stargazerCount"] for i, name in enumerate(PROJECTS)}

    # GitHub limits each contributionsCollection query to one year.
    commits, days = 0, {}
    for year in range(int(user["createdAt"][:4]), today.year + 1):
        end = min(today, date(year, 12, 31))
        result = graphql("""
            query($login: String!, $start: DateTime!, $end: DateTime!) {
              user(login: $login) {
                contributionsCollection(from: $start, to: $end) {
                  totalCommitContributions
                  contributionCalendar { weeks { contributionDays { date contributionCount } } }
                }
              }
            }""", start=f"{year}-01-01T00:00:00Z", end=f"{end}T23:59:59Z")
        collection = result["contributionsCollection"]
        commits += collection["totalCommitContributions"]
        for week in collection["contributionCalendar"]["weeks"]:
            for item in week["contributionDays"]:
                days[date.fromisoformat(item["date"])] = item["contributionCount"]
    if today not in days:
        raise ValueError("GitHub returned an incomplete calendar")
    return (commits, user["pullRequests"]["totalCount"], user["issues"]["totalCount"]), days, stars


def streak(days, today):
    # Keep yesterday's run until the current UTC day has finished.
    cursor = today if days.get(today) else today - DAY
    length = 0
    while days.get(cursor):
        length += 1
        cursor -= DAY
    return length


def monthly_counts(days, today):
    # Return the last 12 calendar months including this month to date.
    totals = {}
    cursor = today.replace(day=1)
    for _ in range(12):
        totals[cursor] = 0
        cursor = (cursor - DAY).replace(day=1)
    for day, count in days.items():
        month = day.replace(day=1)
        if month in totals and day <= today:
            totals[month] += count
    return sorted(totals.items())


def box(x, y, w, h, fill):
    return (f'<rect x="{x+7}" y="{y+7}" width="{w}" height="{h}" rx="11"/>\n'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="11" '
            f'fill="{fill}" stroke="{INK}" stroke-width="4"/>\n')


def label(x, y, text, size, anchor="start", weight=700):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{text}</text>\n')


def render(counts, days, today):
    run = streak(days, today)
    months, counts_by_month = zip(*monthly_counts(days, today))
    title = (f"{counts[0]} commits, {counts[1]} pull requests, {counts[2]} issues, "
             f"{run}-day streak. {sum(counts_by_month)} contributions in the last 12 months.")
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="414" '
           f'viewBox="0 0 1000 414" role="img" fill="{INK}" font-family="Arial,Helvetica,sans-serif">\n'
           f'<title>{title}</title>\n']
    cards = [
        ("Commits", YELLOW, "M1 15H8M22 15H29M8 15a7 7 0 1 0 14 0a7 7 0 1 0-14 0"),
        ("Pull requests", BLUE, "M6 8V22M6 2a3 3 0 1 0 .01 0M6 22a3 3 0 1 0 .01 0"
                               "M24 22a3 3 0 1 0 .01 0M24 22V12Q24 6 18 6H15M19 2L15 6L19 10"),
        ("Issues", GREEN, "M15 3a12 12 0 1 0 .01 0M15 14v2"),
        ("Day streak", RED, "M14 28C4 28 1 18 8 10L10 16Q17 12 13 2Q23 6 22 15L25 12Q30 26 14 28Z"),
    ]
    for i, ((name, color, icon), value) in enumerate(zip(cards, (*counts, run))):
        x = 3 + i * 252
        svg.append(box(x, 3, 230, 149, color))
        svg.append(f'<path transform="translate({x+17} 21)" d="{icon}" fill="none" '
                   f'stroke="{INK}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>\n')
        svg.append(label(x+57, 45, name, 24))
        size = min(84, 300 // len(str(value)))
        svg.append(label(x+17, 128, value, size, weight=900))
        if value < 1000:
            for offset in (0, 13, 26):
                svg.append(f'<path d="M{x+161+offset} 130l17 -32" stroke="{INK}" stroke-width="6"/>\n')

    svg.append(box(3, 180, 986, 222, PAPER))
    svg.append(label(27, 225, f"{sum(counts_by_month)} contributions", 32, weight=900))
    svg.append(label(964, 223, f"Last 12 months  /  {today:%d %b %Y} UTC", 21, "end"))
    for y in (274, 311, 348):
        svg.append(f'<path d="M44 {y}H948" stroke="#CFC6B7" stroke-dasharray="6 5" stroke-width="2"/>\n')
    points = [(44 + i * 82, 348 - round(76 * count / max(1, max(counts_by_month))))
              for i, count in enumerate(counts_by_month)]
    curve = " ".join(f"{x},{y}" for x, y in points)
    svg.append(f'<path d="M44 348L{curve}V348Z" fill="{BLUE}" fill-opacity=".32"/>\n')
    svg.append(f'<polyline points="{curve}" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>\n')
    for i, (x, y) in enumerate(points):
        color = YELLOW if i == 11 else GREEN
        svg.append(f'<circle cx="{x}" cy="{y}" r="7" stroke="{INK}" stroke-width="3" fill="{color}"/>\n')
        svg.append(label(x, y-14, counts_by_month[i], 20, "middle"))
        svg.append(label(x, 382, months[i].strftime("%b"), 20, "middle"))
    return "".join(svg) + "</svg>\n"


def update_stars(source, value):
    result, matches = re.subn(r'(<text id="stars" [^>]+>)\d+</text>',
                              rf'\g<1>{value}</text>', source)
    if matches != 1:
        raise ValueError("Expected exactly one star count")
    return result


def main():
    today = datetime.now(timezone.utc).date()
    counts, days, stars = fetch(today)
    files = {ASSETS / "stats.svg": render(counts, days, today)}
    for name, value in stars.items():
        card = ASSETS / f"{name}.svg"
        files[card] = update_stars(card.read_text(), value)
    for svg in files.values():
        ElementTree.fromstring(svg)
    for path, svg in files.items():
        path.write_text(svg)
    print(today, counts, streak(days, today), stars)


if __name__ == "__main__":
    main()
