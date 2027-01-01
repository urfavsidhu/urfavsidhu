"""Refresh the public GitHub profile statistics SVG using GitHub's REST API."""

from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = {
    ("dark", False): ROOT / "assets" / "generated" / "profile-stats-dark.svg",
    ("light", False): ROOT / "assets" / "generated" / "profile-stats-light.svg",
    ("dark", True): ROOT / "assets" / "generated" / "profile-stats-dark-mobile.svg",
    ("light", True): ROOT / "assets" / "generated" / "profile-stats-light-mobile.svg",
}
USERNAME = "urfavsidhu"
THEMES = {
    "dark": {
        "background": "#0D1117",
        "card": "#161B22",
        "border": "#30363D",
        "primary": "#F0F6FC",
        "secondary": "#8B949E",
        "accent": "#A5B4FC",
    },
    "light": {
        "background": "#FFFFFF",
        "card": "#F6F8FA",
        "border": "#D0D7DE",
        "primary": "#1F2328",
        "secondary": "#59636E",
        "accent": "#5968D6",
    },
}


def get_json(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "urfavsidhu-profile-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    with urlopen(request, timeout=25) as response:
        return json.load(response)


def render(profile: dict, repos: list[dict], theme: str, mobile: bool = False) -> str:
    colors = THEMES[theme]
    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    language_bytes: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        try:
            languages = get_json(repo["languages_url"])
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
            continue
        for name, size in languages.items():
            language_bytes[name] = language_bytes.get(name, 0) + size

    top = sorted(language_bytes.items(), key=lambda item: item[1], reverse=True)[:4]
    language_text = " · ".join(escape(name) for name, _ in top) if top else "No language data available"
    values = [
        ("Public repositories", str(profile.get("public_repos", "Unavailable"))),
        ("Stars on public repositories", str(stars)),
        ("Followers", str(profile.get("followers", "Unavailable"))),
    ]
    cards = []
    for index, (label, value) in enumerate(values):
        if mobile:
            y = 54 + index * 84
            cards.append(
                f'<g transform="translate(18 {y})"><rect width="384" height="72" rx="13" fill="{colors["card"]}" stroke="{colors["border"]}"/>'
                f'<text x="16" y="44" fill="{colors["secondary"]}" font-family="Arial,sans-serif" font-size="13">{escape(label)}</text>'
                f'<text x="366" y="47" text-anchor="end" fill="{colors["primary"]}" font-family="Arial,sans-serif" font-size="24" font-weight="700">{escape(value)}</text></g>'
            )
        else:
            x = 24 + index * 318
            cards.append(
                f'<g transform="translate({x} 78)"><rect width="294" height="86" rx="14" fill="{colors["card"]}" stroke="{colors["border"]}"/>'
                f'<text x="18" y="32" fill="{colors["secondary"]}" font-family="Arial,sans-serif" font-size="13">{escape(label)}</text>'
                f'<text x="18" y="66" fill="{colors["primary"]}" font-family="Arial,sans-serif" font-size="25" font-weight="700">{escape(value)}</text></g>'
            )
    if mobile:
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="372" viewBox="0 0 420 372" role="img" aria-labelledby="title desc">
  <title id="title">Public GitHub statistics for @{USERNAME}</title>
  <desc id="desc">Public repository count, stars across public repositories, followers, and top languages: {language_text}.</desc>
  <rect x="1" y="1" width="418" height="370" rx="18" fill="{colors['background']}" stroke="{colors['border']}"/>
  <text x="18" y="37" fill="{colors['accent']}" font-family="Arial,sans-serif" font-size="16" font-weight="700">GitHub activity</text>
  {''.join(cards)}
  <text x="18" y="357" fill="{colors['secondary']}" font-family="Arial,sans-serif" font-size="12">Top languages: {language_text}</text>
</svg>
'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="224" viewBox="0 0 1000 224" role="img" aria-labelledby="title desc">
  <title id="title">Public GitHub statistics for @{USERNAME}</title>
  <desc id="desc">Public repository count, stars across public repositories, followers, and top languages by bytes in non-fork public repositories: {language_text}.</desc>
  <rect x="1" y="1" width="998" height="222" rx="20" fill="{colors['background']}" stroke="{colors['border']}"/>
  <text x="24" y="39" fill="{colors['accent']}" font-family="Arial,sans-serif" font-size="18" font-weight="700">GitHub activity</text>
  {''.join(cards)}
  <text x="24" y="198" fill="{colors['secondary']}" font-family="Arial,sans-serif" font-size="13">Top languages by repository bytes: {language_text}</text>
</svg>
'''


def unavailable(theme: str, mobile: bool = False) -> str:
    colors = THEMES[theme]
    if mobile:
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="140" viewBox="0 0 420 140" role="img" aria-labelledby="t d">
  <title id="t">GitHub profile statistics unavailable</title><desc id="d">Statistics will appear after the scheduled refresh succeeds.</desc>
  <rect x="1" y="1" width="418" height="138" rx="18" fill="{colors['background']}" stroke="{colors['border']}"/>
  <text x="20" y="56" fill="{colors['primary']}" font-family="Arial,sans-serif" font-size="18" font-weight="700">GitHub activity</text>
  <text x="20" y="88" fill="{colors['secondary']}" font-family="Arial,sans-serif" font-size="13">Statistics unavailable; refresh will retry.</text>
</svg>
'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="140" viewBox="0 0 1000 140" role="img" aria-labelledby="t d">
  <title id="t">GitHub profile statistics unavailable</title><desc id="d">Statistics will appear after the GitHub Actions job can reach the public API.</desc>
  <rect x="1" y="1" width="998" height="138" rx="18" fill="{colors['background']}" stroke="{colors['border']}"/>
  <text x="28" y="58" fill="{colors['primary']}" font-family="Arial,sans-serif" font-size="19" font-weight="700">GitHub activity</text>
  <text x="28" y="91" fill="{colors['secondary']}" font-family="Arial,sans-serif" font-size="14">Statistics unavailable; the scheduled workflow will retry.</text>
</svg>
'''


def main() -> None:
    next(iter(OUTPUTS.values())).parent.mkdir(parents=True, exist_ok=True)
    try:
        profile = get_json(f"https://api.github.com/users/{USERNAME}")
        repos = []
        page = 1
        while True:
            batch = get_json(
                f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&page={page}"
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        svgs = {key: render(profile, repos, key[0], key[1]) for key in OUTPUTS}
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, KeyError, TypeError) as error:
        print(f"GitHub API refresh failed: {error}")
        for (theme, mobile), output in OUTPUTS.items():
            if not output.exists():
                output.write_text(unavailable(theme, mobile), encoding="utf-8")
        return

    for key, output in OUTPUTS.items():
        output.write_text(svgs[key], encoding="utf-8")
        print(f"Updated {output.relative_to(ROOT)} from GitHub's public API.")


if __name__ == "__main__":
    main()
