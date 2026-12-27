"""Refresh the profile's public GitHub activity and two featured star counts."""
from collections import Counter
from html import escape
import json
import math
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OWNER = "bogs-19"
PROJECTS = ("GeoVision", "portofolio-radhit")
BG, EDGE, DIVIDER = "#020504", "#42784E", "#1D482E"
INK, MUTED, MINT = "#E4F6E7", "#98BEA4", "#76FF86"
DAY = timedelta(days=1)


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", "query=" + query, "-f", "login=" + OWNER]
    for key, value in variables.items():
        args.extend(["-f", f"{key}={value}"])
    response = json.loads(subprocess.check_output(args, timeout=60))
    if response.get("errors"):
        raise RuntimeError(response["errors"])
    return response["data"]["user"]


def language_totals():
    """Sum GitHub Linguist byte counts across public, non-fork repositories."""
    totals = Counter()
    params = {}
    while True:
        repos = graphql("""
            query($login: String!, $after: String) {
              user(login: $login) {
                repositories(first: 50, after: $after, ownerAffiliations: [OWNER],
                             privacy: PUBLIC, isFork: false) {
                  pageInfo { endCursor hasNextPage }
                  nodes {
                    languages(first: 100, orderBy: {field: SIZE, direction: DESC}) {
                      edges { size node { name } }
                    }
                  }
                }
              }
            }""", **params)["repositories"]
        for repo in repos["nodes"]:
            for entry in repo["languages"]["edges"]:
                totals[entry["node"]["name"]] += entry["size"]
        if not repos["pageInfo"]["hasNextPage"]:
            return totals
        params["after"] = repos["pageInfo"]["endCursor"]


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


def box(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="0" '
            f'fill="{BG}" stroke="{EDGE}" stroke-width="2"/>\n')


def label(x, y, text, size=21, color=INK, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(text))}</text>\n')


def line(d, color=DIVIDER, width=1.5):
    return f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none"/>\n'


def dot(x, y, size, color=MINT):
    return f'<circle cx="{x}" cy="{y}" r="{size}" fill="{color}"/>\n'


def header(x, width, section, title):
    return (f'<rect x="{x}" y="3" width="{width}" height="43" fill="#0B2012"/>'
            + label(x+16, 32, f"[{section}]", 20, MINT)
            + label(x+86, 32, title, 22, INK, weight=700)
            + label(x+width-18, 32, "///", 20, EDGE, "end"))


def language_chart(totals):
    colors = ["#76FF86", "#C0B7FF", "#F8BF85", "#98D8F3", "#F2AFCB"]
    top = Counter(totals).most_common(5)
    total = sum(totals.values())
    svg = [box(1, 1, 487, 376), box(512, 1, 487, 376),
           header(3, 483, "01", "LANGUAGE RADAR"),
           header(514, 483, "02", "TOP LANGUAGES")]
    if not total:
        return "".join(svg) + label(24, 200, "No language data")

    # A common square-root scale keeps smaller languages visible.
    def vertex(i, radius):
        angle = math.tau * i / 5
        return round(244 + radius * math.sin(angle)), round(212 - radius * math.cos(angle))

    def polygon(points, stroke, fill="none", width=1.4):
        coords = " ".join(f"{x},{y}" for x, y in points)
        return (f'<polygon points="{coords}" stroke="{stroke}" stroke-width="{width}" '
                f'fill="{fill}" fill-opacity=".24"/>\n')

    for angle in range(0, 360, 4):
        theta = math.radians(angle)
        x = round(244 + 111 * math.sin(theta))
        y = round(212 - 111 * math.cos(theta))
        svg.append(dot(x, y, 1.5 if angle % 20 else 2.5, EDGE))
    for r in range(22, 111, 22):
        svg.append(polygon([vertex(i, r) for i in range(5)], DIVIDER))
    vertices = []
    for i in range(5):
        x, y = vertex(i, 110)
        svg.append(line(f"M244 212L{x} {y}"))
        value = top[i][1] if i < len(top) else 0
        vertices.append(vertex(i, 110 * math.sqrt(value / top[0][1])))
    svg.append(polygon(vertices, MINT, MINT, 3))
    positions = [(244, 93, "middle"), (361, 184, "start"), (323, 325, "middle"),
                 (165, 325, "middle"), (127, 184, "end")]
    short = {"Jupyter Notebook": "Jupyter", "JavaScript": "JS", "TypeScript": "TS"}
    for i, (name, n) in enumerate(top):
        x, y, anchor = positions[i]
        svg.append(label(x, y, short.get(name, name[:9]), 19, INK, anchor))
        svg.append(dot(*vertices[i], 4.5))
        y = 98 + 53 * i
        svg.append(dot(543, y-7, 6, colors[i]))
        svg.append(label(561, y, name[:23], 21))
        svg.append(label(970, y, f"{n / total:.1%}", 21, MINT, "end"))
        for width, color in ((433, DIVIDER), (433 * n / total, colors[i])):
            svg.append(f'<path d="M538 {y+15}h{width:.2f}" stroke="{color}" '
                       'stroke-width="10" stroke-dasharray="7 2"/>')
    svg.append(label(244, 359, "Relative size · square root", 17, MUTED, "middle"))
    svg.append(label(537, 359, "Share of public code by bytes", 17, MUTED))
    return "".join(svg)


def render(counts, days, today, languages=None):
    run = streak(days, today)
    months, values = zip(*monthly_counts(days, today))
    title = (f"{counts[0]} commits, {counts[1]} pull requests, {counts[2]} issues, "
             f"{run}-day streak. {sum(values)} contributions in the last 12 months.")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" '
           'viewBox="0 0 1000 700" role="img" '
           'font-family="ui-monospace,Consolas,DejaVu Sans Mono,monospace">\n'
           f'<title>{title}</title>\n', language_chart(languages or {}), box(1, 396, 998, 303)]
    columns = ("Commits", "Pull requests", "Issues", "Day streak")
    for i, (name, number) in enumerate(zip(columns, (*counts, run))):
        x = 28 + 248 * i
        if i:
            svg.append(line(f"M{x-26} 415v74"))
        svg.append(label(x, 438, name.upper(), 21, MUTED))
        svg.append(label(x, 485, number, 41, MINT, weight=700))

    svg += [line("M2 510H998"), label(27, 548, f"{sum(values)} contributions", 23, INK),
            label(970, 548, f"Last 12 months  /  {today:%d %b %Y} UTC", 19, MUTED, "end")]
    for y in (587, 618, 649):
        svg.append(line(f"M47 {y}H949", DIVIDER, 1))
    points = [(47 + i * 82, 649 - round(60 * count / max(1, max(values))))
              for i, count in enumerate(values)]
    curve = " ".join(f"{x},{y}" for x, y in points)
    svg.append(f'<path d="M47 649L{curve}V649Z" fill="{MINT}" fill-opacity=".10"/>\n')
    svg.append(line(f"M{curve}", MINT, 2.5))
    for x, y in points:
        svg.append(line(f"M{x} {y+5}V649", EDGE, 1.2))
    for i, (x, y) in enumerate(points):
        svg.append(dot(x, y, 4.5))
        svg.append(label(x, y-12, values[i], 17, INK, "middle"))
        svg.append(label(x, 681, months[i].strftime("%b"), 18, MUTED, "middle"))
    svg.append('<defs><pattern id="crt" width="4" height="4" patternUnits="userSpaceOnUse">'
               '<path d="M0 3.5H4" stroke="#000" opacity=".2"/></pattern></defs>'
               '<rect width="1000" height="700" fill="url(#crt)"/>')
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
    files = {ASSETS / "stats.svg": render(counts, days, today, language_totals())}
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
