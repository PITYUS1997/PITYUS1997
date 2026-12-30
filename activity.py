"""Draws the activity chart on the profile from public GitHub data."""

import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape

USER = "PITYUS1997"
DAYS = 30
KINDS = {
    "issue": "Issue reported",
    "pull": "Pull request",
    "commit": "Commit",
    "comment": "Comment",
}
THEMES = {
    "light": {
        "ink": "#1f2328", "soft": "#59636e", "line": "#d1d9e0",
        "issue": "#b25e00", "pull": "#2f49d1", "commit": "#6f7fe8", "comment": "#7d8590",
    },
    "dark": {
        "ink": "#f0f6fc", "soft": "#9198a1", "line": "#30363d",
        "issue": "#ffc23d", "pull": "#b9c4ff", "commit": "#6f86ff", "comment": "#8b949e",
    },
}
FONT = "Bahnschrift,'DIN Alternate','Segoe UI','Helvetica Neue',Arial,sans-serif"


def get(path):
    request = urllib.request.Request("https://api.github.com/" + path)
    request.add_header("Accept", "application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def collect(since):
    """Return {(project, kind, time)} for everything public since `since`."""
    found = set()
    query = f"search/issues?per_page=100&q=author:{USER}+created:>={since:%Y-%m-%d}+type:"
    for kind, name in (("issue", "issue"), ("pull", "pr")):
        for item in get(query + name)["items"]:
            project = item["repository_url"].rsplit("/", 1)[1]
            found.add((project, kind, when(item["created_at"])))
    for repo in get(f"users/{USER}/repos?per_page=100"):
        if repo["fork"] or repo["name"] == USER:
            continue
        path = f"repos/{repo['full_name']}/commits?per_page=100&author={USER}"
        for item in get(f"{path}&since={since:%Y-%m-%dT%H:%M:%SZ}"):
            found.add((repo["name"], "commit", when(item["commit"]["author"]["date"])))
    for event in get(f"users/{USER}/events/public?per_page=100"):
        if event["type"] == "IssueCommentEvent":
            project = event["repo"]["name"].rsplit("/", 1)[1]
            found.add((project, "comment", when(event["created_at"])))
    return {entry for entry in found if entry[2] >= since}


def ticks(start, end):
    """Choose a step that gives at most nine labels."""
    hours = (end - start).total_seconds() / 3600
    step = next(s for s in (3, 6, 12, 24, 48, 96, 168) if hours / s <= 9)
    at = start.replace(hour=0, minute=0, second=0, microsecond=0)
    while at <= end:
        if at >= start:
            yield at, f"{at.day} {at:%b}" if at.hour == 0 else f"{at:%H:%M}"
        at += timedelta(hours=step)


def mark(kind, x, y, color):
    if kind == "issue":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{color}"/>'
    if kind == "pull":
        return f'<path d="M{x:.1f} {y - 11:.1f}l11 11-11 11-11-11z" fill="{color}"/>'
    if kind == "commit":
        return f'<rect x="{x - 3:.1f}" y="{y - 11:.1f}" width="6" height="22" rx="3" fill="{color}"/>'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="{color}" stroke-width="3"/>'


def draw(entries, now, theme):
    color = THEMES[theme]
    lanes = {}
    for project, kind, time in sorted(entries, key=lambda e: e[2]):
        lanes.setdefault(project, []).append((kind, time))
    first = min((e[2] for e in entries), default=now - timedelta(days=1))
    last = max((e[2] for e in entries), default=now)
    pad = max((last - first) * 0.03, timedelta(minutes=30))
    start, end = first - pad, last + pad
    left, right, top, row = 250, 1160, 34, 58
    bottom = top + row * max(len(lanes), 1)
    height = bottom + 100

    def place(time):
        return left + (time - start) / (end - start) * (right - left)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" '
        f'font-family="{FONT}" font-size="24"><title>{len(entries)} public actions of {USER} '
        f"in {len(lanes)} projects, {first:%d %b %Y} to {last:%d %b %Y}, UTC</title>",
        "<style>.g{animation:g .5s ease-out both}@keyframes g{from{opacity:0}to{opacity:1}}"
        "@media(prefers-reduced-motion:reduce){.g{animation:none}}</style>",
    ]
    for at, label in ticks(start, end):
        x = place(at)
        day = at.hour == 0
        out.append(
            f'<path d="M{x:.1f} {top - 16}V{bottom}" stroke="{color["line"]}" '
            f'stroke-width="{3 if day else 1.5}"/>'
            f'<text x="{x:.1f}" y="{bottom + 30}" text-anchor="middle" '
            f'fill="{color["ink" if day else "soft"]}">{label}</text>'
        )
    for number, (project, items) in enumerate(lanes.items()):
        y = top + row * number + row / 2 - 8
        out.append(f'<text x="0" y="{y + 9:.1f}" fill="{color["ink"]}">{escape(project)}</text>')
        out.append(f'<path d="M{left} {y:.1f}H{right}" stroke="{color["line"]}" stroke-width="1.5"/>')
        used = -100.0
        for kind, time in items:
            x = max(place(time), used + (12 if kind == "commit" else 22))
            used = x
            delay = (time - start) / (end - start) * 1.8
            out.append(f'<g class="g" style="animation-delay:{delay:.2f}s">{mark(kind, x, y, color[kind])}</g>')
    x = 12
    for kind, label in KINDS.items():
        out.append(mark(kind, x, bottom + 74, color[kind]))
        out.append(f'<text x="{x + 22}" y="{bottom + 82}" fill="{color["soft"]}">{label}</text>')
        x += 70 + 12.5 * len(label)
    out.append(f'<text x="{right}" y="{bottom + 82}" text-anchor="end" fill="{color["soft"]}">'
               "Times in UTC</text></svg>")
    return "".join(out)


def main():
    now = datetime.now(timezone.utc)
    entries = collect(now - timedelta(days=DAYS))
    for theme in THEMES:
        with open(f"assets/activity-{theme}.svg", "w", encoding="utf-8", newline="\n") as file:
            file.write(draw(entries, now, theme))
    print(len(entries), "actions")


if __name__ == "__main__":
    main()
