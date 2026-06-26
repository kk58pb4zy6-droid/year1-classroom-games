import json
import os
import subprocess
import urllib.request
import urllib.error
from pathlib import Path

TOKEN = os.environ["GITHUB_TOKEN"]
WORKDIR = Path("/Users/ethanliew/github-pages-year1-games")
REPO = "year1-classroom-games"


def api(method, url, data=None):
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", f"token {TOKEN}")
    req.add_header("Accept", "application/vnd.github+json")
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data=body, timeout=60) as resp:
            text = resp.read().decode("utf-8")
            return resp.status, (json.loads(text) if text else None)
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", errors="ignore")
        return e.code, (json.loads(text) if text else None)


status, user = api("GET", "https://api.github.com/user")
assert status == 200, (status, user)
owner = user["login"]

status, repo_info = api("GET", f"https://api.github.com/repos/{owner}/{REPO}")
if status == 404:
    status, repo_info = api(
        "POST",
        "https://api.github.com/user/repos",
        {
            "name": REPO,
            "private": False,
            "description": "Year 1 classroom word games",
            "homepage": f"https://{owner}.github.io/{REPO}/",
        },
    )
    assert status == 201, (status, repo_info)
else:
    assert status == 200, (status, repo_info)

subprocess.run(["git", "init", "-b", "main"], cwd=WORKDIR, check=False)
subprocess.run(["git", "config", "user.name", owner], cwd=WORKDIR, check=True)
subprocess.run(["git", "config", "user.email", f"{owner}@users.noreply.github.com"], cwd=WORKDIR, check=True)
subprocess.run(["git", "add", "."], cwd=WORKDIR, check=True)
commit = subprocess.run(["git", "commit", "-m", "Deploy Year 1 classroom games"], cwd=WORKDIR, capture_output=True, text=True)
if commit.returncode not in (0, 1):
    raise RuntimeError(commit.stderr or commit.stdout)

remote = f"https://github.com/{owner}/{REPO}.git"
auth_remote = f"https://{owner}:{TOKEN}@github.com/{owner}/{REPO}.git"
subprocess.run(["git", "remote", "remove", "origin"], cwd=WORKDIR, check=False)
subprocess.run(["git", "remote", "add", "origin", remote], cwd=WORKDIR, check=True)

push = subprocess.run(["git", "push", auth_remote, "main:main", "--force"], cwd=WORKDIR, capture_output=True, text=True)
if push.returncode != 0:
    raise RuntimeError(push.stderr or push.stdout)

status, pages = api("GET", f"https://api.github.com/repos/{owner}/{REPO}/pages")
if status == 404:
    status, pages = api(
        "POST",
        f"https://api.github.com/repos/{owner}/{REPO}/pages",
        {"source": {"branch": "main", "path": "/"}},
    )
    assert status in (201, 202), (status, pages)
else:
    assert status == 200, (status, pages)

print(json.dumps({
    "owner": owner,
    "repo": REPO,
    "site": f"https://{owner}.github.io/{REPO}/",
    "repo_url": f"https://github.com/{owner}/{REPO}",
}, ensure_ascii=False))
