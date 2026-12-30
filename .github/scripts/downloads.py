"""Count how often RamanSuite's releases were downloaded and write downloads.json.

The count is the sum of GitHub's download counts over every file of every published release,
for each program. The website (site.js) and the organization's README badges read the file.

    GH_TOKEN=<token> python .github/scripts/downloads.py      (from the website folder)

Run every six hours by .github/workflows/downloads.yml. While a program's repository is private,
GH_TOKEN must be a token that can read it. The file is rewritten only when a count changes, so
the workflow commits nothing when nobody downloaded anything. If a repository cannot be read,
nothing is written and the script fails, so the problem shows as a failed run.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPOS = {"python": "RamanSuite/RamanSuite-Python", "matlab": "RamanSuite/RamanSuite-Matlab"}
OUT = Path(__file__).resolve().parents[2] / "downloads.json"


def releases(repo: str, token: str) -> list[dict]:
    found, page = [], 1
    while True:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                     "User-Agent": "ramansuite-download-count"})
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.load(r)
        found += batch
        if len(batch) < 100:
            return found
        page += 1


def count(repo: str, token: str) -> dict:
    rels = [r for r in releases(repo, token) if not r.get("draft")]
    rows = [{"tag": r["tag_name"], "published": (r.get("published_at") or "")[:10],
             "downloads": sum(a.get("download_count", 0) for a in r.get("assets", []))} for r in rels]
    return {"repo": repo, "total": sum(x["downloads"] for x in rows), "releases": rows}


def main() -> int:
    token = os.environ.get("GH_TOKEN", "")
    repos, failed = {}, []
    for key, repo in REPOS.items():
        try:
            repos[key] = count(repo, token)
            print(f"{repo}: {repos[key]['total']} downloads over {len(repos[key]['releases'])} releases")
        except urllib.error.HTTPError as e:
            hint = " (private repository: GH_TOKEN must be able to read it)" if e.code == 404 else ""
            failed.append(f"{repo}: HTTP {e.code}{hint}")
        except (urllib.error.URLError, TimeoutError) as e:
            failed.append(f"{repo}: {e}")
    if failed:
        print("Not updated:\n  " + "\n  ".join(failed), file=sys.stderr)
        return 1

    new = {"total": sum(r["total"] for r in repos.values()), "repos": repos}
    if OUT.is_file():
        old = json.loads(OUT.read_text(encoding="utf-8"))
        old.pop("updated", None)
        if old == new:
            print("No change.")
            return 0
    new = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), **new}
    OUT.write_text(json.dumps(new, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.name}: {new['total']} downloads in all.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
