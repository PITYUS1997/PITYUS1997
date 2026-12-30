"""Draws the charts and writes the contribution list on the profile from public GitHub data."""

import json
import os
import re
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape

USER = "PITYUS1997"
LISTED = 40  # contributions shown in the README
LANES = 12  # projects shown in one activity chart
KINDS = {
    "issue": ("issue", "issues"),
    "pull": ("pull request", "pull requests"),
    "commit": ("commit", "commits"),
    "comment": ("comment", "comments"),
}
# name: (number of columns, length of one column, label every n columns)
VIEWS = {
    "day": (24, timedelta(hours=1), 3),
    "week": (7, timedelta(days=1), 1),
    "month": (30, timedelta(days=1), 5),
    "year": (52, timedelta(days=7), 7),
}
INK, SOFT, LINE, BACK, EMPTY = "#f0f3f6", "#8d96a0", "#171b21", "#020304", "#0c0f14"
STEPS = (("#15233f", INK), ("#254277", INK), ("#3f6cc4", "#ffffff"), ("#8fb4ff", BACK))
FONT = "Bahnschrift,'DIN Alternate','Segoe UI','Helvetica Neue',Arial,sans-serif"


def get(path):
    request = urllib.request.Request("https://api.github.com/" + path)
    request.add_header("Accept", "application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def pages(path, limit=10):
    """Yield the items of up to `limit` pages of a list."""
    for page in range(1, limit + 1):
        answer = get(f"{path}&per_page=100&page={page}")
        items = answer["items"] if isinstance(answer, dict) else answer
        yield from items
        if len(items) < 100:
            return


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def collect():
    """Return the public actions {(project, kind, time): (title, link)}, the contributions and the own repositories."""
    found, sent, own = {}, [], []
    for kind, name in (("issue", "issue"), ("pull", "pr")):
        for item in pages(f"search/issues?q=author:{USER}+is:public+type:{name}&sort=created"):
            project = item["repository_url"].rsplit("/", 1)[1]
            found[project, kind, when(item["created_at"])] = item["title"], item["html_url"]
            if item["repository_url"].split("/")[-2] != USER:
                sent.append((kind, item))
    for repo in pages(f"users/{USER}/repos?type=owner"):
        if repo["fork"]:
            continue
        profile = repo["name"] == USER
        name = "this profile" if profile else repo["name"]
        path = f"repos/{repo['full_name']}/commits?author={USER}"
        for item in pages(path):
            title = item["commit"]["message"].split("\n")[0]
            found[name, "commit", when(item["commit"]["author"]["date"])] = title, item["html_url"]
        if not profile:
            repo["bytes"] = get(f"repos/{repo['full_name']}/languages")
            repo["release"] = next(iter(get(f"repos/{repo['full_name']}/releases?per_page=1")), None)
            own.append(repo)
    # GitHub lists comments only for the last 90 days.
    for event in pages(f"users/{USER}/events/public?", limit=3):
        if event["type"] == "IssueCommentEvent":
            project = event["repo"]["name"].rsplit("/", 1)[1]
            note = event["payload"]
            found[project, "comment", when(event["created_at"])] = note["issue"]["title"], note["comment"]["html_url"]
    sent.sort(key=lambda entry: entry[1]["created_at"], reverse=True)
    return found, sent, own


def state(kind, item):
    """Say in a few words where an issue or pull request stands."""
    path = item["repository_url"].split("api.github.com/")[1]
    if kind == "pull":
        if item["pull_request"].get("merged_at"):
            return "Merged"
        if item["state"] == "closed":
            return "Closed"
        if item.get("draft"):
            return "Draft"
        verdicts = {}
        for review in pages(f"{path}/pulls/{item['number']}/reviews?"):
            if review["user"] and review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                verdicts[review["user"]["login"]] = review["state"]
        if "CHANGES_REQUESTED" in verdicts.values():
            return "Changes requested"
        return "Approved" if "APPROVED" in verdicts.values() else "Waiting for review"
    if item["state"] == "closed":
        return "Closed" if item.get("state_reason") in ("not_planned", "duplicate") else "Solved"
    if item["comments"]:
        for comment in pages(f"{path}/issues/{item['number']}/comments?"):
            if comment["author_association"] in ("OWNER", "MEMBER", "COLLABORATOR"):
                return "Answered by a maintainer"
    return "Reported"


def table(sent, states):
    """Return the contributions as a Markdown table."""
    lines = ["| Project | Contribution | Date | State |", "|---|---|---|---|"]
    for (kind, item), stands in zip(sent[:LISTED], states):
        project = item["repository_url"].rsplit("/", 1)[1]
        # Code spans are kept; everything else that Markdown or HTML would read is escaped.
        parts = re.split(r"(`[^`]+`)", item["title"].replace("|", "\\|"))
        title = "".join(p if p.startswith("`") else re.sub(r"([\\`*_\[\]<>@#])(?!\|)", r"\\\1", p) for p in parts)
        date = when(item["created_at"])
        hint = f"{'Issue' if kind == 'issue' else 'Pull request'} {item['number']}, {item['comments']} comments"
        lines.append(f"| {project} | [{title}]({item['html_url']} \"{hint}\") | {date.day} {date:%b %Y} | {stands} |")
    if len(sent) > LISTED:
        lines.append(f"\nThe latest {LISTED} of {len(sent)}.")
    return "\n".join(lines)


def period(view, now):
    """Return the start of the first column."""
    count, step, _ = VIEWS[view]
    last = now.replace(minute=0, second=0, microsecond=0)
    if view != "day":
        last = last.replace(hour=0)
    if view == "year":
        last -= timedelta(days=last.weekday())
    return last - step * (count - 1)


def sentence(entries):
    kinds = Counter(kind for _, kind, _ in entries)
    parts = [f"{kinds[k]} {names[kinds[k] != 1]}" for k, names in KINDS.items() if kinds[k]]
    return ", ".join(parts) or "No public activity in this period"


def shade(count):
    return 0 if count == 1 else 1 if count <= 3 else 2 if count <= 7 else 3


def draw(entries, view, now):
    columns, step, every = VIEWS[view]
    start = period(view, now)
    entries = [entry for entry in entries if entry[2] >= start]
    busiest = [name for name, _ in Counter(project for project, _, _ in entries).most_common()]
    if len(busiest) > LANES:
        rest = set(busiest[LANES - 1:])
        entries = [("other projects" if project in rest else project, *others) for project, *others in entries]
    cells = Counter((project, (time - start) // step) for project, _, time in entries)
    lanes = [name for name, _ in Counter(project for project, _, _ in entries).most_common()]
    left, right, top, row = 250, 1130, 66, 46
    width = (right - left) / columns
    gap = 4 if width > 20 else 3
    height = top + row * max(len(lanes), 1) + 48
    label = f"{sentence(entries)}. {start:%d %b %Y} to {now:%d %b %Y}, UTC."
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-40 -40 1280 {height + 66}" role="img" font-family="{FONT}">'
        f"<title>{label}</title>"
        "<style>.c{animation:c .6s ease-out both}@keyframes c{from{opacity:0}to{opacity:1}}"
        "@media(prefers-reduced-motion:reduce){.c{animation:none}}</style>"
        f'<rect x="-39" y="-39" width="1278" height="{height + 64}" rx="17" fill="{BACK}" stroke="{LINE}" '
        'stroke-width="2"/>'
        f'<text y="26" font-size="26" font-weight="600" fill="{INK}">{sentence(entries)}</text>'
        f'<text x="1200" y="26" font-size="22" text-anchor="end" fill="{SOFT}">Times in UTC</text>'
    ]
    for number, project in enumerate(lanes):
        y = top + row * number
        out.append(f'<text y="{y + 27}" font-size="24" fill="{INK}">{escape(project)}</text>')
        for column in range(columns):
            count = cells[project, column]
            x = left + column * width
            fill, on = STEPS[shade(count)] if count else (EMPTY, SOFT)
            show = f' class="c" style="animation-delay:{0.2 + column / columns:.2f}s"' if count else ""
            out.append(f'<rect{show} x="{x:.1f}" y="{y}" width="{width - gap:.1f}" height="38" rx="5" fill="{fill}"/>')
            if count and width > 20:
                out.append(f'<text{show} x="{x + (width - gap) / 2:.1f}" y="{y + 27}" font-size="21" text-anchor="middle" '
                           f'fill="{on}">{count}</text>')
        total = sum(cells[project, column] for column in range(columns))
        out.append(f'<text x="1200" y="{y + 27}" font-size="24" font-weight="600" text-anchor="end" '
                   f'fill="{INK}">{total}</text>')
    for column in range(columns - 1, -1, -every):
        at = start + step * column
        text = f"{at:%H:%M}" if view == "day" else f"{at.day} {at:%b}"
        x = left + column * width + (width - gap) / 2
        out.append(f'<text x="{x:.1f}" y="{height - 14}" font-size="22" text-anchor="middle" '
                   f'fill="{SOFT}">{text}</text>')
    return "".join(out) + "</svg>"


def overview(found, sent, own):
    """Draw the card with totals, working hours, languages and repositories."""
    kinds = Counter(kind for _, kind, _ in found)
    pulls = [item for kind, item in sent if kind == "pull"]
    merged = sum(bool(item["pull_request"].get("merged_at")) for item in pulls)
    totals = [
        (sum(kind == "issue" for kind, _ in sent), "errors reported"),
        (len(pulls), "fixes sent"),
        (merged, "fixes merged"),
        (len({item["repository_url"] for _, item in sent}), "projects"),
        (kinds["commit"], "commits"),
        (sum(repo["stargazers_count"] for repo in own), "stars"),
    ]
    height = 470 + 46 * max(len(own), 1)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-40 -40 1280 {height + 66}" role="img" font-family="{FONT}">'
        f"<title>{', '.join(f'{count} {name}' for count, name in totals)}</title>"
        "<style>.b{animation:b .9s cubic-bezier(.45,0,.2,1) both;transform-box:fill-box}"
        ".y{transform-origin:bottom;--f:scaleY(0)}.x{transform-origin:left;--f:scaleX(0)}"
        "@keyframes b{from{transform:var(--f)}}@media(prefers-reduced-motion:reduce){.b{animation:none}}</style>"
        f'<rect x="-39" y="-39" width="1278" height="{height + 64}" rx="17" fill="{BACK}" stroke="{LINE}" '
        'stroke-width="2"/>'
    ]

    def text(x, y, size, value, color=INK, anchor="start", weight=400):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}" fill="{color}">{escape(str(value))}</text>')

    for number, (count, name) in enumerate(totals):
        text(number * 206, 44, 60, f"{count:,}", weight=600)
        text(number * 206 + 2, 80, 23, name, SOFT)
    out.append(f'<path d="M0 118H1200M600 146V354M0 382H1200" stroke="{LINE}" stroke-width="2"/>')

    text(0, 170, 26, "When I work", weight=600)
    text(560, 170, 22, "hour, UTC", SOFT, "end")
    hours = Counter(time.hour for _, _, time in found)
    most = max(hours.values(), default=1)
    for hour in range(24):
        size = 118 * hours[hour] / most
        x = hour * 23.4
        out.append(f'<rect x="{x:.1f}" y="319" width="18" height="3" rx="1.5" fill="{LINE}"/>')
        if size:
            out.append(f'<rect class="b y" style="animation-delay:{hour * 0.03:.2f}s" x="{x:.1f}" y="{322 - size:.1f}" '
                       f'width="18" height="{size:.1f}" rx="4" fill="{STEPS[2][0]}"/>')
        if hour % 6 == 0:
            text(x + 9, 350, 21, f"{hour:02}", SOFT, "middle")

    text(640, 170, 26, "Languages in my repositories", weight=600)
    sizes = Counter()
    for repo in own:
        sizes.update(repo["bytes"])
    everything = sum(sizes.values()) or 1
    for number, (name, size) in enumerate(sizes.most_common(4)):
        y = 214 + number * 38
        part = size / everything
        text(640, y, 23, name)
        text(1200, y, 23, f"{part:.0%}" if part >= 0.01 else "<1%", SOFT, "end")
        out.append(f'<rect x="800" y="{y - 13}" width="320" height="10" rx="5" fill="{LINE}"/>'
                   f'<rect class="b x" x="800" y="{y - 13}" width="{max(320 * part, 10):.1f}" height="10" rx="5" '
                   f'fill="{STEPS[2][0]}"/>')

    text(0, 432, 26, "My repositories", weight=600)
    for x, name in ((480, "language"), (650, "version"), (860, "stars"), (960, "forks"), (1200, "last change")):
        text(x, 432, 22, name, SOFT, "start" if x < 800 else "end")
    for number, repo in enumerate(sorted(own, key=lambda repo: repo["pushed_at"], reverse=True)):
        y = 478 + 46 * number
        pushed = when(repo["pushed_at"])
        text(0, y, 24, repo["name"])
        text(480, y, 23, repo["language"] or "", SOFT)
        text(650, y, 23, repo["release"]["tag_name"] if repo["release"] else "none", SOFT)
        text(860, y, 23, f"{repo['stargazers_count']:,}", anchor="end")
        text(960, y, 23, f"{repo['forks_count']:,}", anchor="end")
        text(1200, y, 23, f"{pushed.day} {pushed:%b %Y}", anchor="end")
    return "".join(out) + "</svg>"


def data(found, sent, states, own, now):
    """Return everything the interactive page shows."""
    return {
        "updated": f"{now:%Y-%m-%dT%H:%M:%SZ}",
        "actions": [
            {"project": project, "kind": kind, "time": f"{time:%Y-%m-%dT%H:%M:%SZ}", "title": title, "url": url}
            for (project, kind, time), (title, url) in sorted(found.items(), key=lambda entry: entry[0][2])
        ],
        "contributions": [
            {"project": item["repository_url"].rsplit("/", 1)[1], "kind": kind, "title": item["title"],
             "url": item["html_url"], "time": item["created_at"], "state": stands, "comments": item["comments"]}
            for (kind, item), stands in zip(sent, states)
        ],
        "repositories": [
            {"name": repo["name"], "about": repo["description"] or "", "url": repo["html_url"],
             "languages": repo["bytes"], "stars": repo["stargazers_count"], "forks": repo["forks_count"],
             "changed": repo["pushed_at"], "version": repo["release"]["tag_name"] if repo["release"] else ""}
            for repo in own
        ],
    }


def main():
    now = datetime.now(timezone.utc)
    found, sent, own = collect()
    states = [state(kind, item) for kind, item in sent]
    files = {f"assets/{view}.svg": draw(found, view, now) for view in VIEWS}
    files["assets/overview.svg"] = overview(found, sent, own)
    files["data.json"] = json.dumps(data(found, sent, states, own, now), indent=1, ensure_ascii=False) + "\n"
    with open("README.md", encoding="utf-8") as file:
        before, rest = file.read().split("<!-- list starts -->")
    after = rest.split("<!-- list ends -->")[1]
    files["README.md"] = f"{before}<!-- list starts -->\n{table(sent, states)}\n<!-- list ends -->{after}"
    for name, content in files.items():
        with open(name, "w", encoding="utf-8", newline="\n") as file:
            file.write(content)
    print(len(found), "actions,", len(sent), "contributions,", len(own), "repositories")


if __name__ == "__main__":
    main()
