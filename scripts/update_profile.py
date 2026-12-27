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


# Three radar revolutions per loading cycle. Leave the final values on screen
# for most of the cycle, including when the browser cannot run SMIL.
SWEEP = 4
CYCLE = 3 * SWEEP


def animate(attribute, frames, *, discrete=False):
    """Interpolate (seconds, value) pairs on the shared display clock."""
    times = ";".join(f"{second / CYCLE:.6f}" for second, _ in frames)
    values = ";".join(str(value) for _, value in frames)
    mode = "discrete" if discrete else "linear"
    return (f'<animate attributeName="{attribute}" dur="{CYCLE}s" repeatCount="indefinite" '
            f'calcMode="{mode}" keyTimes="{times}" values="{values}"/>')


def radar_sweep():
    # Overlapping slices approximate a phosphor trail with a sharp leading edge.
    parts = ['<g id="sweep" transform="translate(244 212)"><g>',
             f'<animateTransform attributeName="transform" type="rotate" '
             f'from="0" to="360" dur="{SWEEP}s" repeatCount="indefinite"/>']
    for step in range(32):
        fade = 0.52 * (1 - step / 32) ** 2
        parts.append(f'<path d="M0 0V-109L-4.9 -108.9Z" transform="rotate({-2.4*step:.1f})" '
                     f'fill="#57FF76" opacity="{fade:.3f}"/>')
    parts += ['<path d="M0 0V-110" stroke="#AAFFAB" stroke-width="6" opacity=".20"/>',
              line("M0 0V-110", "#D4FFB5", 2.3), dot(0, -110, 3, "#EAFFCD"),
              '</g>', dot(0, 0, 3.5, INK), '</g>']
    return "".join(parts)


def radar_echo(x, y, index):
    # Each of the five vertices lights up as the beam crosses its bearing.
    begin = index * SWEEP / 5
    clock = f'begin="{begin:.2f}s" dur="{SWEEP}s" repeatCount="indefinite"'
    return (f'<circle cx="{x}" cy="{y}" r="5" fill="none" stroke="{MINT}" '
            f'stroke-width="2" opacity="0">'
            f'<animate attributeName="r" {clock} values="5;16;16" keyTimes="0;.18;1"/>'
            f'<animate attributeName="opacity" {clock} values="1;0;0" keyTimes="0;.18;1"/>'
            '</circle>')


def language_bar(index, y, width, color, animated):
    def blocks(length, stroke):
        return (f'<path d="M538 {y}h{length:.2f}" stroke="{stroke}" '
                'stroke-width="10" stroke-dasharray="7 2"/>')

    track = blocks(433, DIVIDER)
    bar = blocks(width, color)
    if not animated or not width:
        return track + bar

    # Reveal nine-pixel cells in order. A partial final cell preserves the
    # actual percentage even when a language represents less than one block.
    start = .18 + index * .49
    steps = math.ceil(width / 9)
    duration = .48 + steps * .055
    frames = [(0, 0), (start, 0)]
    for i in range(1, steps + 1):
        frames.append((start + duration * i / steps, round(min(width, i * 9), 2)))
    frames.append((CYCLE, round(width, 2)))
    end = start + duration
    clip_id = f"bar-{index}"
    cursor = animate("x", [(t, 538 + v) for t, v in frames], discrete=True)
    opacity = animate("opacity", [(0, 0), (start, 1), (end+.12, 0), (CYCLE, 0)], discrete=True)
    return (track + f'<defs><clipPath id="{clip_id}">'
            f'<rect x="538" y="{y-6}" width="433" height="12">'
            + animate("width", frames, discrete=True)
            + f'</rect></clipPath></defs><g clip-path="url(#{clip_id})">{bar}</g>'
            f'<rect x="538" y="{y-7}" width="4" height="14" fill="#E8FFDE" opacity="0">'
            f'{cursor}{opacity}</rect>')


def chart_scan(points, plot):
    """Sweep a vertical read head from left to right along the monthly trace."""
    start, finish = .65, 4.25
    left, right = points[0][0], points[-1][0]
    # Keep the center of the moving dot on the line, even at steep changes.
    frames = [(start + (finish-start) * (x-left)/(right-left), x, y) for x, y in points]
    xs = [(0, left)] + [(t, x) for t, x, _ in frames] + [(CYCLE, right)]
    ys = [(0, points[0][1])] + [(t, y) for t, _, y in frames] + [(CYCLE, points[-1][1])]
    reveal = animate("width", [(0, 0), (start-.1, 0), (start, left),
                               (finish, right), (finish+.1, 1000), (CYCLE, 1000)])
    fade = animate("opacity", [(0, 0), (start-.1, 0), (start, 1), (finish, 1),
                               (finish+.25, 0), (CYCLE, 0)])
    # A terminal-style progress meter counts off the twelve month samples.
    meter = [label(330, 547, "LOADING", 17, MINT),
             '<path d="M412 541h132" stroke="#315C40" stroke-width="10" stroke-dasharray="8 3"/>']
    for i, (time, _, _) in enumerate(frames):
        meter.append(f'<rect x="{412+i*11}" y="536" width="8" height="10" fill="{MINT}">'
                     + animate("opacity", [(0, 0), (time, 1), (CYCLE, 1)], discrete=True)
                     + '</rect>')
    return ('<defs><clipPath id="trace"><rect x="0" y="555" width="1000" height="106">'
            + reveal + '</rect></clipPath>'
            '<linearGradient id="tail"><stop stop-color="#76FF86" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#76FF86" stop-opacity=".24"/></linearGradient></defs>'
            f'<g clip-path="url(#trace)">{plot}</g>'
            f'<g opacity="0">{fade}{"".join(meter)}'
            '<rect y="562" height="93" width="42" fill="url(#tail)">'
            + animate("x", [(t, x-42) for t, x in xs]) + '</rect>'
            f'<rect y="562" height="93" width="2" fill="{MINT}">'
            + animate("x", xs) + '</rect>'
            f'<circle r="7" stroke="{MINT}" stroke-width="3" fill="#F5FFDE">'
            + animate("cx", xs) + animate("cy", ys) + '</circle></g>')


def language_chart(totals, animated=True):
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
    for radius in (37, 74, 110):
        svg.append(f'<circle cx="244" cy="212" r="{radius}" fill="none" '
                   f'stroke="{EDGE}" stroke-width="1" opacity=".65"/>')
    vertices = []
    for i in range(5):
        x, y = vertex(i, 110)
        svg.append(line(f"M244 212L{x} {y}"))
        value = top[i][1] if i < len(top) else 0
        vertices.append(vertex(i, 110 * math.sqrt(value / top[0][1])))
    svg.append(polygon(vertices, MINT, MINT, 3))
    if animated:
        svg.append(radar_sweep())
    positions = [(244, 93, "middle"), (361, 184, "start"), (323, 325, "middle"),
                 (165, 325, "middle"), (127, 184, "end")]
    short = {"Jupyter Notebook": "Jupyter", "JavaScript": "JS", "TypeScript": "TS"}
    for i, (name, n) in enumerate(top):
        x, y, anchor = positions[i]
        svg.append(label(x, y, short.get(name, name[:9]), 19, INK, anchor))
        svg.append(dot(*vertices[i], 4.5))
        if animated:
            svg.append(radar_echo(*vertices[i], i))
        y = 98 + 53 * i
        svg.append(dot(543, y-7, 6, colors[i]))
        svg.append(label(561, y, name[:23], 21))
        svg.append(label(970, y, f"{n / total:.1%}", 21, MINT, "end"))
        svg.append(language_bar(i, y+15, 433*n/total, colors[i], animated))
    svg.append(label(244, 359, "Relative size · square root", 17, MUTED, "middle"))
    svg.append(label(537, 359, "Share of public code by bytes", 17, MUTED))
    return "".join(svg)


def render(counts, days, today, languages=None, *, animated=True):
    run = streak(days, today)
    months, values = zip(*monthly_counts(days, today))
    title = (f"{counts[0]} commits, {counts[1]} pull requests, {counts[2]} issues, "
             f"{run}-day streak. {sum(values)} contributions in the last 12 months.")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" '
           'viewBox="0 0 1000 700" role="img" '
           'font-family="ui-monospace,Consolas,DejaVu Sans Mono,monospace">\n'
           f'<title>{title}</title>\n', language_chart(languages or {}, animated), box(1, 396, 998, 303)]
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
    plot = []
    plot.append(f'<path d="M47 649L{curve}V649Z" fill="{MINT}" fill-opacity=".10"/>\n')
    plot.append(line(f"M{curve}", MINT, 2.5))
    for x, y in points:
        plot.append(line(f"M{x} {y+5}V649", EDGE, 1.2))
    for i, (x, y) in enumerate(points):
        plot.append(dot(x, y, 4.5))
        plot.append(label(x, y-12, values[i], 17, INK, "middle"))
        svg.append(label(x, 681, months[i].strftime("%b"), 18, MUTED, "middle"))
    trace = "".join(plot)
    if animated:
        # A dim outline keeps the data readable while the terminal draws it.
        svg.append(line(f"M{curve}", DIVIDER, 2))
        svg.append(chart_scan(points, trace))
    else:
        svg.append(trace)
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
    languages = language_totals()
    files = {
        ASSETS / "stats.svg": render(counts, days, today, languages),
        ASSETS / "stats-still.svg": render(counts, days, today, languages, animated=False),
    }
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
