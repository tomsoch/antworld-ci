#!/usr/bin/env python3
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

PAT = os.environ.get("PAT", "")
HERE = os.environ["GITHUB_REPOSITORY"]
STALE = dt.timedelta(hours=3)


def get(url, method="GET", body=None):
    req = urllib.request.Request(url if url.startswith("https") else f"https://api.github.com{url}", method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {PAT}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def gh(*args):
    return subprocess.run(["gh", *args, "--repo", HERE], capture_output=True, text=True, check=True).stdout


if not PAT:
    sys.exit("::error::token missing")
SRC = next(r["full_name"] for r in get("/user/repos?per_page=100") if r["private"])
print(f"::add-mask::{SRC}")
print(f"::add-mask::{SRC.split('/')[1]}")


def api(path, method="GET", body=None):
    return get(f"/repos/{SRC}{path}", method, body)


def needs_run(sha, full_ci):
    st = [s for s in api(f"/commits/{sha}/statuses?per_page=100") if s["context"] == "public-ci"]
    if not st:
        return True
    last = st[0]
    if last["state"] == "pending":
        age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(last["updated_at"].replace("Z", "+00:00"))
        return age > STALE
    return full_ci and last["description"].startswith("tier 1")


n = 0


def queue(sha, mode, pr="", full_ci=False):
    global n
    if not needs_run(sha, full_ci):
        return
    api(f"/statuses/{sha}", "POST", {"state": "pending", "context": "public-ci", "description": "queued"})
    gh("workflow", "run", "ci.yml", "-f", f"sha={sha}", "-f", f"mode={mode}", "-f", f"pr={pr}",
       "-f", f"full_ci={str(full_ci).lower()}")
    n += 1


for p in api("/pulls?state=open&per_page=100"):
    if not p["draft"]:
        queue(p["head"]["sha"], "pr", p["number"], "full-ci" in {l["name"] for l in p["labels"]})
queue(api("/commits/main")["sha"], "main")
released = {r["tag_name"] for r in api("/releases?per_page=100")}
runs = gh("run", "list", "--workflow", "package.yml", "--limit", "100", "--json", "displayTitle", "-q",
          ".[].displayTitle").splitlines()
for t in api("/tags?per_page=100"):
    if t["name"].startswith("v") and t["name"] not in released and f"package {t['name']}" not in runs:
        gh("workflow", "run", "package.yml", "-f", f"tag={t['name']}")
        n += 1
print(f"dispatched {n}")
