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
            if err.code not in (403, 404):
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
        parts.extend([f'<rect x="{x}" y="145" width="252" height="94" rx="16" fill="#111C31" stroke="#273A59"/>', f'<text x="{x+18}" y="172" fill="#91A4C2" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.4">{escape(label)}</text>', f'<text x="{x+18}" y="212" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="29" font-weight="700">{escape(value)}</text>', f'<text x="{x+92}" y="210" fill="#7185A5" font-family="Inter,Arial,sans-serif" font-size="12">{escape(note)}</text>'])
    parts.extend(['<text x="44" y="282" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="16" font-weight="700">LANGUAGE DISTRIBUTION</text>', '<text x="645" y="282" fill="#F2F6FF" font-family="Inter,Arial,sans-serif" font-size="16" font-weight="700">RECENTLY UPDATED</text>'])
    y = 316
    if top_langs:
        for i, (name, size) in enumerate(top_langs):
            pct, color = size / total_bytes, palette[i % len(palette)]
            parts.extend([f'<text x="44" y="{y+5}" fill="#C8D4E8" font-family="Inter,Arial,sans-serif" font-size="13">{escape(name)}</text>', f'<rect x="170" y="{y-9}" width="360" height="10" rx="5" fill="#1D2A42"/><rect x="170" y="{y-9}" width="{max(4,360*pct):.1f}" height="10" rx="5" fill="{color}"/>', f'<text x="550" y="{y+5}" fill="#8194B2" font-family="Inter,Arial,sans-serif" font-size="12">{pct:.0%}</text>'])
            y += 33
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


def render_section(repos, languages, stars, forks):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    top = sorted(repos, key=lambda r: (r["stargazers_count"], r["pushed_at"] or ""), reverse=True)
    rows = ["| Project | Focus | Language | Stars |", "| --- | --- | --- | ---: |"]
    for repo in top:
        name = repo["name"].replace("|", "\\|")
        description = (repo.get("description") or "Project details in repository").replace("|", "\\|")
        rows.append(f"| [{name}](https://github.com/{repo['full_name']}) | {description} | {repo.get('language') or '—'} | {repo['stargazers_count']} |")
    if not top:
        rows.append("| No public projects yet | | | 0 |")
    total = sum(languages.values()) or 1
    langs = " · ".join(f"**{escape(name)}** {size/total:.0%}" for name, size in languages.most_common(6)) or "No language data yet"
    return f'''![Fatikho's live GitHub dashboard](assets/dashboard.svg)

**{len(repos)}** public repositories&nbsp; · &nbsp;**{stars}** stars&nbsp; · &nbsp;**{forks}** forks&nbsp; · &nbsp;**{len(languages)}** languages

### Project portfolio

{chr(10).join(rows)}

**Languages by code volume:** {langs}  
*Dashboard data refreshed {stamp}.*'''


def main():
    repos = get_repositories()
    languages = get_languages(repos)
    stars, forks = sum(r["stargazers_count"] for r in repos), sum(r["forks_count"] for r in repos)
    render_svg(repos, languages, stars, forks)
    readme, section = README.read_text(encoding="utf-8"), render_section(repos, languages, stars, forks)
    start, end = readme.find(START), readme.find(END)
    if start < 0 or end < 0 or end < start:
        raise SystemExit("Dashboard markers not found in README.md")
    readme = readme[:start + len(START)] + "\n" + section + "\n" + readme[end:]
    README.write_text(readme, encoding="utf-8")
    print(f"Updated dashboard with {len(repos)} public repositories.")


if __name__ == "__main__":
    main()
