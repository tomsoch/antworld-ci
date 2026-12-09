#!/usr/bin/env python3
"""note.py <title> <file> [marker]: post a file to the source PR (env PR) or commit (env SHA)."""
import html
import json
import os
import sys
import urllib.request

SRC, PAT, SHA, PR = os.environ["SRC"], os.environ["PAT"], os.environ["SHA"], os.environ.get("PR", "")
RUN = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"


def api(path, method="GET", body=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{SRC}{path}", method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {PAT}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


title, path = sys.argv[1], sys.argv[2]
marker = f"<!-- ci {sys.argv[3]} -->" if len(sys.argv) > 3 else ""
try:
    text = open(path, errors="replace").read()
except FileNotFoundError:
    text = "(no output)"
if not path.endswith(".md"):
    lines = text.splitlines()[-120:]
    text = "<pre>" + "\n".join(f"<b>{html.escape(l)}</b>" if l.lstrip().startswith("!") else html.escape(l)
                               for l in lines) + "</pre>"
body = f"{marker}\n**{title}** · `{SHA[:10]}` · [run]({RUN})\n\n{text}"[:65000]
try:
    if PR:
        old = [c for c in api(f"/issues/{PR}/comments?per_page=100") if marker and c["body"].startswith(marker)]
        if old:
            api(f"/issues/comments/{old[-1]['id']}", "PATCH", {"body": body})
        else:
            api(f"/issues/{PR}/comments", "POST", {"body": body})
    else:
        api(f"/commits/{SHA}/comments", "POST", {"body": body})
    print("noted")
except Exception as e:  # noqa: BLE001
    print("note failed:", getattr(e, "code", type(e).__name__))
