"""Refresh the public GitHub profile statistics SVG using GitHub's REST API."""

from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "generated" / "profile-stats.svg"
USERNAME = "urfavsidhu"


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


def render(profile: dict, repos: list[dict]) -> str:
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
        ("Stars across public repositories", str(stars)),
        ("Followers", str(profile.get("followers", "Unavailable"))),
    ]
    cards = []
    for index, (label, value) in enumerate(values):
        x = 24 + index * 318
        cards.append(
            f'<g transform="translate({x} 78)"><rect width="294" height="86" rx="14" fill="#f7f8fa" stroke="#dfe2e8"/>'
            f'<text x="18" y="32" fill="#666b78" font-family="Arial,sans-serif" font-size="13">{escape(label)}</text>'
            f'<text x="18" y="66" fill="#242630" font-family="Arial,sans-serif" font-size="25" font-weight="700">{escape(value)}</text></g>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="224" viewBox="0 0 1000 224" role="img" aria-labelledby="title desc">
  <title id="title">Public GitHub statistics for @{USERNAME}</title>
  <desc id="desc">Repository and follower statistics from the GitHub public REST API. Top languages by bytes in non-fork public repositories: {language_text}. Contribution totals are not included.</desc>
  <rect x="1" y="1" width="998" height="222" rx="20" fill="#ffffff" stroke="#dfe2e8"/>
  <text x="24" y="39" fill="#242630" font-family="Arial,sans-serif" font-size="18" font-weight="700">GitHub / public profile</text>
  {''.join(cards)}
  <text x="24" y="198" fill="#666b78" font-family="Arial,sans-serif" font-size="13">Top languages by repository bytes: {language_text}</text>
</svg>
'''


def unavailable() -> str:
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="140" viewBox="0 0 1000 140" role="img" aria-labelledby="t d">
  <title id="t">GitHub profile statistics unavailable</title><desc id="d">Statistics will appear after the GitHub Actions job can reach the public API.</desc>
  <rect x="1" y="1" width="998" height="138" rx="18" fill="#ffffff" stroke="#dfe2e8"/>
  <text x="28" y="58" fill="#242630" font-family="Arial,sans-serif" font-size="19" font-weight="700">GitHub / public profile</text>
  <text x="28" y="91" fill="#666b78" font-family="Arial,sans-serif" font-size="14">Statistics currently unavailable; the scheduled workflow will retry.</text>
</svg>
'''


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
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
        svg = render(profile, repos)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, KeyError, TypeError) as error:
        print(f"GitHub API refresh failed: {error}")
        if not OUTPUT.exists():
            OUTPUT.write_text(unavailable(), encoding="utf-8")
        return

    OUTPUT.write_text(svg, encoding="utf-8")
    print(f"Updated {OUTPUT.relative_to(ROOT)} from GitHub's public API.")


if __name__ == "__main__":
    main()
