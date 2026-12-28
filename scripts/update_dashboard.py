#!/usr/bin/env python3
"""Refresh the profile dashboard from the public GitHub repository inventory."""
from collections import Counter
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
SVG = ROOT / "assets" / "dashboard.svg"
TERMINAL_SVG = ROOT / "assets" / "terminal.svg"
RADAR_SVG = ROOT / "assets" / "radar.svg"
USERNAME = "fatikho"
START = "<!-- PROFILE-DASHBOARD:START -->"
END = "<!-- PROFILE-DASHBOARD:END -->"


def api(path):
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(f"https://api.github.com{path}", headers=headers)
    with urlopen(req, timeout=30) as response:
        return json.load(response)


def get_repositories():
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USERNAME}/repos?type=owner&sort=updated&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["fork"] and r["name"].lower() != USERNAME.lower())
        if len(batch) < 100:
            return repos
        page += 1


def get_languages(repos):
    totals = Counter()
    for repo in repos:
        try:
            totals.update(api(f"/repos/{repo['full_name']}/languages"))
        except HTTPError as err:
            if err.code != 404:
                raise
    return totals


def render_svg(repos, languages, stars, forks):
    top_langs = languages.most_common(5)
    total_bytes = sum(languages.values()) or 1
    palette = ["#66E3FF", "#9A8CFF", "#49D6A4", "#FFB86B", "#FF6F91"]
    cards = [("PUBLIC REPOSITORIES", str(len(repos)), "Open-source work"), ("STARS", str(stars), "Community signal"), ("FORKS", str(forks), "Shared & extended"), ("LANGUAGES", str(len(languages)), "Across public code")]
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="490" viewBox="0 0 1200 490" role="img" aria-labelledby="title desc">
<title id="title">Fatikho's cybersecurity and engineering dashboard</title><desc id="desc">Live summary of public repositories, stars, forks, languages, and recently updated projects.</desc>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#101A32"/><stop offset="1" stop-color="#080D19"/></linearGradient></defs>
<rect width="1200" height="490" rx="28" fill="url(#bg)"/><rect x="1" y="1" width="1198" height="488" rx="27" fill="none" stroke="#243451"/>
<circle cx="1112" cy="34" r="5" fill="#49D6A4"/><text x="1128" y="39" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="12" letter-spacing="1">LIVE PROFILE DATA</text>
<text x="44" y="54" fill="#66E3FF" font-family="Inter,Arial,sans-serif" font-size="12" font-weight="700" letter-spacing="3">FATIKHO K.  /  SECURITY &amp; ENGINEERING</text>
<text x="44" y="91" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="26" font-weight="700">Open-source activity dashboard</text>
<text x="44" y="117" fill="#8FA1BD" font-family="Inter,Arial,sans-serif" font-size="13">Automatically generated from public GitHub repositories</text>''']
    for i, (label, value, note) in enumerate(cards):
        x = 44 + i * 280
        parts.extend([f'<rect x="{x}" y="145" width="252" height="94" rx="16" fill="#111C31" stroke="#273A59"/>', f'<text x="{x+18}" y="172" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.4">{escape(label)}</text>', f'<text x="{x+18}" y="212" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="29" font-weight="700">{escape(value)}</text>', f'<text x="{x+128}" y="210" fill="#7185A5" font-family="Inter,Arial,sans-serif" font-size="12">{escape(note)}</text>'])
    parts.extend(['<text x="44" y="282" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="16" font-weight="700">LANGUAGE DISTRIBUTION</text>', '<text x="645" y="282" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="16" font-weight="700">RECENTLY UPDATED</text>'])
    y = 310
    if top_langs:
        for i, (name, size) in enumerate(top_langs):
            pct, color = size / total_bytes, palette[i % len(palette)]
            parts.extend([f'<text x="44" y="{y+5}" fill="#C8D4E8" font-family="Inter,Arial,sans-serif" font-size="13">{escape(name)}</text>', f'<rect x="170" y="{y-9}" width="360" height="10" rx="5" fill="#1D2A42"/><rect x="170" y="{y-9}" width="{max(4,360*pct):.1f}" height="10" rx="5" fill="{color}"/>', f'<text x="550" y="{y+5}" fill="#8194B2" font-family="Inter,Arial,sans-serif" font-size="12">{pct:.0%}</text>'])
            y += 30
    else:
        parts.append('<text x="44" y="320" fill="#8194B2" font-family="Inter,Arial,sans-serif" font-size="13">Language data will appear when repositories contain code.</text>')
    y = 316
    for repo in sorted(repos, key=lambda r: r["pushed_at"] or "", reverse=True)[:4]:
        name, desc, language = escape(repo["name"][:31]), escape((repo.get("description") or "Public project")[:58]), escape(repo.get("language") or "Project")
        parts.extend([f'<text x="645" y="{y}" fill="#DDE8F8" font-family="Inter,Arial,sans-serif" font-size="13" font-weight="600">{name}</text>', f'<text x="645" y="{y+17}" fill="#8194B2" font-family="Inter,Arial,sans-serif" font-size="11">{desc}  ·  {language}</text>'])
        y += 38
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts.append(f'<text x="44" y="461" fill="#7185A5" font-family="Inter,Arial,sans-serif" font-size="11">LAST GENERATED  /  {stamp}</text>')
    parts.append('<text x="1156" y="461" text-anchor="end" fill="#66E3FF" font-family="Inter,Arial,sans-serif" font-size="11">AUTOMATED PROFILE SYSTEM  ·  GITHUB ACTIONS</text></svg>')
    SVG.parent.mkdir(parents=True, exist_ok=True)
    SVG.write_text("\n".join(parts) + "\n", encoding="utf-8")


def render_terminal(repos, languages, stars, forks):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    recent = sorted(repos, key=lambda r: r["pushed_at"] or "", reverse=True)[:3]
    latest = recent[0]["name"] if recent else "No public repositories found"
    top_language = languages.most_common(1)[0][0] if languages else "No language data"
    lines = [
        ("$ profile-dashboard --status", "#66E3FF"),
        (f"[ OK ] GitHub API connected   /   refreshed {stamp}", "#49D6A4"),
        (f"[DATA] {len(repos)} public repos   ·   {stars} stars   ·   {forks} forks", "#D9E5F7"),
        (f"[CODE] {len(languages)} languages detected   ·   leading: {top_language}", "#D9E5F7"),
        (f"[SYNC] Most recent project: {latest}", "#D9E5F7"),
    ]
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="340" viewBox="0 0 1200 340" role="img" aria-labelledby="title desc">
<title id="title">Automated profile terminal</title><desc id="desc">A terminal-style snapshot of live public GitHub repository statistics.</desc>
<defs><linearGradient id="term" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#101827"/><stop offset="1" stop-color="#090E17"/></linearGradient></defs>
<rect x="1" y="1" width="1198" height="338" rx="22" fill="url(#term)" stroke="#29394D"/><path d="M1 55h1198" stroke="#29394D"/>
<circle cx="28" cy="28" r="6" fill="#FF6F78"/><circle cx="50" cy="28" r="6" fill="#FFC66D"/><circle cx="72" cy="28" r="6" fill="#49D6A4"/>
<text x="600" y="33" text-anchor="middle" fill="#8FA1BD" font-family="Inter,Arial,sans-serif" font-size="13">~/fatikho/profile  —  AUTOMATED TERMINAL</text>
<text x="38" y="91" fill="#8194B2" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="14">fatikho@github ~ %</text>''']
    for i, (line, color) in enumerate(lines):
        parts.append(f'<text x="238" y="{91 + i * 42}" fill="{color}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="14">{escape(line)}</text>')
    parts.extend(['<rect x="38" y="294" width="1124" height="1" fill="#26364A"/>', '<text x="38" y="320" fill="#7185A5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11">AUTO-SYNC ENABLED  /  SOURCE: GITHUB PUBLIC API</text>', '<text x="1162" y="320" text-anchor="end" fill="#49D6A4" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11">● ONLINE</text></svg>'])
    TERMINAL_SVG.write_text("\n".join(parts) + "\n", encoding="utf-8")


def render_radar(repos, languages, stars, forks):
    """Plot public portfolio telemetry against fixed, disclosed reference caps."""
    now = datetime.now(timezone.utc)
    active = sum(1 for r in repos if r["pushed_at"] and (now - datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00"))).days <= 90)
    metrics = [
        ("REPOSITORIES", len(repos), 10),
        ("LANGUAGES", len(languages), 5),
        ("STARS", stars, 50),
        ("FORKS", forks, 25),
        ("ACTIVE · 90D", active, 10),
    ]
    cx, cy, radius = 410, 355, 170
    angles = [-90 + i * 72 for i in range(len(metrics))]

    def point(angle, scale):
        import math
        rad = math.radians(angle)
        return cx + math.cos(rad) * radius * scale, cy + math.sin(rad) * radius * scale

    def polygon(scale):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in (point(a, scale) for a in angles))

    vertices = [point(a, min(value / cap, 1.0)) for a, (_, value, cap) in zip(angles, metrics)]
    data_points = " ".join(f"{x:.1f},{y:.1f}" for x, y in vertices)
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="640" viewBox="0 0 1200 640" role="img" aria-labelledby="title desc">
<title id="title">Automated public portfolio radar</title><desc id="desc">Radar chart of repository count, languages, stars, forks, and repositories active in the last 90 days. Axes are normalized to fixed reference caps.</desc>
<defs><linearGradient id="panel" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#101A32"/><stop offset="1" stop-color="#080D19"/></linearGradient><linearGradient id="area" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#66E3FF" stop-opacity=".38"/><stop offset="1" stop-color="#9A8CFF" stop-opacity=".16"/></linearGradient></defs>
<rect x="1" y="1" width="1198" height="638" rx="24" fill="url(#panel)" stroke="#243451"/>
<text x="42" y="52" fill="#66E3FF" font-family="Inter,Arial,sans-serif" font-size="12" font-weight="700" letter-spacing="2">PORTFOLIO RADAR  /  PUBLIC REPOSITORY SIGNALS</text>
<text x="42" y="82" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="21" font-weight="700">GitHub activity profile</text>''']
    for level in (0.25, 0.5, 0.75, 1.0):
        parts.append(f'<polygon points="{polygon(level)}" fill="none" stroke="#263854" stroke-width="1"/>')
    for angle, (label, value, cap) in zip(angles, metrics):
        x2, y2 = point(angle, 1)
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#263854"/>')
        lx, ly = point(angle, 1.24)
        anchor = "middle" if abs(lx-cx) < 30 else ("start" if lx > cx else "end")
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" fill="#C8D4E8" font-family="Inter,Arial,sans-serif" font-size="12" font-weight="700" letter-spacing=".7">{escape(label)}</text>')
        parts.append(f'<text x="{lx:.1f}" y="{ly+17:.1f}" text-anchor="{anchor}" fill="#66E3FF" font-family="Inter,Arial,sans-serif" font-size="12">{value} / {cap}</text>')
    parts.append(f'<polygon points="{data_points}" fill="url(#area)" stroke="#66E3FF" stroke-width="2.5"/>')
    for x, y in vertices:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#66E3FF" stroke="#0B1220" stroke-width="2"/>')
    parts.extend(['<text x="790" y="182" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="15" font-weight="700">Reading the chart</text>', '<text x="790" y="215" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="13">Each axis shows a live GitHub portfolio measure.</text>', '<text x="790" y="239" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="13">Values are scaled to fixed reference caps and</text>', '<text x="790" y="263" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="13">shown beside each axis. They describe account</text>', '<text x="790" y="287" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="13">activity, not an assessment of personal skill.</text>', '<rect x="790" y="326" width="350" height="1" fill="#263854"/>', '<text x="790" y="359" fill="#66E3FF" font-family="Inter,Arial,sans-serif" font-size="12" font-weight="700" letter-spacing="1">REFERENCE CAPS</text>', '<text x="790" y="389" fill="#C8D4E8" font-family="Inter,Arial,sans-serif" font-size="13">Repos 10  ·  Languages 5  ·  Stars 50</text>', '<text x="790" y="413" fill="#C8D4E8" font-family="Inter,Arial,sans-serif" font-size="13">Forks 25  ·  Active repositories (90d) 10</text>'])
    stamp = now.strftime("%Y-%m-%d %H:%M UTC")
    parts.append(f'<text x="42" y="605" fill="#7185A5" font-family="Inter,Arial,sans-serif" font-size="11">GENERATED AUTOMATICALLY  /  {stamp}</text></svg>')
    RADAR_SVG.write_text("\n".join(parts) + "\n", encoding="utf-8")


def render_section(repos, languages, stars, forks):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    top = sorted(repos, key=lambda r: (r["stargazers_count"], r["pushed_at"] or ""), reverse=True)
    rows = ["| Project | Focus | Language | Stars | Demo |", "| --- | --- | --- | ---: | --- |"]
    for repo in top:
        display_name = {"zkp-aml-demo": "Proofline"}.get(repo["name"], repo["name"])
        name = display_name.replace("|", "\\|")
        description = (repo.get("description") or "Project details in repository").replace("|", "\\|")
        demo = "[Open demo](https://fatikho.github.io/zkp-aml-demo/)" if repo["name"] == "zkp-aml-demo" else "—"
        rows.append(f"| [{name}](https://github.com/{repo['full_name']}) | {description} | {repo.get('language') or '—'} | {repo['stargazers_count']} | {demo} |")
    if not top:
        rows.append("| No public projects yet | | | 0 | — |")
    total = sum(languages.values()) or 1
    langs = " · ".join(f"**{escape(name)}** {size/total:.0%}" for name, size in languages.most_common(6)) or "No language data yet"
    return f'''![Fatikho's live GitHub dashboard](assets/dashboard.svg)

**{len(repos)}** public repositories&nbsp; · &nbsp;**{stars}** stars&nbsp; · &nbsp;**{forks}** forks&nbsp; · &nbsp;**{len(languages)}** languages

### Project portfolio

{chr(10).join(rows)}

**Languages by code volume:** {langs}  
*Dashboard data refreshed {stamp}.*

### Live terminal

![Automated GitHub profile terminal](assets/terminal.svg)

### Portfolio radar

![Automatically updated GitHub portfolio radar](assets/radar.svg)'''


def main():
    repos = get_repositories()
    languages = get_languages(repos)
    stars, forks = sum(r["stargazers_count"] for r in repos), sum(r["forks_count"] for r in repos)
    render_svg(repos, languages, stars, forks)
    render_terminal(repos, languages, stars, forks)
    render_radar(repos, languages, stars, forks)
    readme, section = README.read_text(encoding="utf-8"), render_section(repos, languages, stars, forks)
    start, end = readme.find(START), readme.find(END)
    if start < 0 or end < 0 or end < start:
        raise SystemExit("Dashboard markers not found in README.md")
    readme = readme[:start + len(START)] + "\n" + section + "\n" + readme[end:]
    README.write_text(readme, encoding="utf-8")
    print(f"Updated dashboard with {len(repos)} public repositories.")


if __name__ == "__main__":
    main()
