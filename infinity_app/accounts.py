"""Infi's use of the owner's own Vercel and GitHub accounts.

The keys come from the settings VERCEL_TOKEN, VERCEL_TEAM and GITHUB_TOKEN. They are never sent to the browser or written down.
Infi only touches Vercel projects it made itself (their names start with PREFIX), and only adds new branches on GitHub.
"""
import base64
import os
import re
import secrets
import time

import requests

from infinity_bot.config import ROOT

from .problem import Problem

VERCEL, GITHUB = "https://api.vercel.com", "https://api.github.com"
PREFIX = "infi-site-"
FILE = re.compile(r"^(?:[a-z0-9-]{1,60}\.(?:html|css|js)|fonts/[a-z]{1,30}\.woff2)$")


def ready():
    return {"publish": bool(os.environ.get("VERCEL_TOKEN")), "github": bool(os.environ.get("GITHUB_TOKEN"))}


def _ask(service, method, url, key, **options):
    if not key:
        raise Problem(f"{service} isn't connected yet. Add its key in the settings of the online app.", 501)
    try:
        answer = requests.request(method, url, timeout=30, headers={"Authorization": f"Bearer {key}"}, **options)
    except requests.RequestException:
        raise Problem(f"I couldn't reach {service}. Please try again.", 502) from None
    if answer.status_code == 401:
        raise Problem(f"{service} says the key is no longer valid. Make a new one and put it in the settings.", 502)
    return answer


def vercel(method, path, **options):
    team = os.environ.get("VERCEL_TEAM")
    return _ask("Vercel", method, VERCEL + path, os.environ.get("VERCEL_TOKEN"), params={"teamId": team} if team else {}, **options)


def github(method, path, **options):
    return _ask("GitHub", method, GITHUB + path, os.environ.get("GITHUB_TOKEN"), **options)


def _checked(answer, service, doing):
    if answer.ok:
        return answer.json()
    if answer.status_code == 403:
        raise Problem(f"{service} doesn't allow the key to {doing}. Give it that permission and try again.", 502)
    print(service, answer.status_code, answer.text[:300], flush=True)
    raise Problem(f"{service} couldn't {doing}. Please try again.", 502)


def publish(name, files, project=""):
    """Puts a finished website on Vercel, in a project of its own. Returns its name and address."""
    if not isinstance(files, dict) or "index.html" not in files or len(files) > 30:
        raise Problem("There is no finished website to publish.")
    parts = []
    for path, text in files.items():
        if not FILE.match(path):
            raise Problem("That website has a file I can't publish.")
        if path.startswith("fonts/"):
            source = ROOT / "web" / path
            if not source.is_file():
                raise Problem("That website has a file I can't publish.")
            parts.append({"file": path, "data": base64.b64encode(source.read_bytes()).decode(), "encoding": "base64"})
        else:
            parts.append({"file": path, "data": str(text)[:600_000], "encoding": "utf-8"})
    if not re.fullmatch(PREFIX + r"[a-z0-9-]{1,60}", project or ""):  # a new site, or a name that isn't one of Infi's own
        short = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")[:32].strip("-") or "website"
        project = f"{PREFIX}{short}-{secrets.token_hex(3)}"
    if vercel("GET", f"/v9/projects/{project}").status_code == 404:
        _checked(vercel("POST", "/v11/projects", json={"name": project, "framework": None, "ssoProtection": None}), "Vercel", "make a project")
    made = _checked(vercel("POST", "/v13/deployments", json={"name": project, "project": project, "target": "production", "files": parts,
                    "projectSettings": {"framework": None, "buildCommand": None, "installCommand": None, "outputDirectory": None}}), "Vercel", "publish the website")
    for _ in range(40):
        state = made.get("readyState") or made.get("status")
        if state == "READY":
            names = [a for a in made.get("alias") or [] if a.endswith(".vercel.app")]
            return {"project": project, "address": "https://" + (min(names, key=len) if names else made["url"])}
        if state in ("ERROR", "CANCELED"):
            raise Problem("Vercel couldn't publish the website. Please try again.", 502)
        time.sleep(1.5)
        made = _checked(vercel("GET", f"/v13/deployments/{made['id']}"), "Vercel", "publish the website")
    raise Problem("Vercel is taking longer than usual. Try again in a minute.", 504)


def repositories():
    """The repositories the key can open, latest first."""
    rows = _checked(github("GET", "/user/repos?sort=pushed&per_page=60"), "GitHub", "list your repositories")
    return {"repos": [{"name": r["full_name"], "private": r["private"]} for r in rows]}


def send_fix(owner, repo, changed, count):
    """Puts the fixed files on a new branch and opens a pull request. Nothing changes on the site until the owner merges it."""
    home = f"/repos/{owner}/{repo}"
    main = _checked(github("GET", home), "GitHub", "open that repository")["default_branch"]
    top = _checked(github("GET", f"{home}/git/ref/heads/{main}"), "GitHub", "read that repository")["object"]["sha"]
    base = _checked(github("GET", f"{home}/git/commits/{top}"), "GitHub", "read that repository")["tree"]["sha"]
    tree = _checked(github("POST", f"{home}/git/trees", json={"base_tree": base, "tree": [
        {"path": c["file"], "mode": "100644", "type": "blob", "content": c["text"]} for c in changed]}), "GitHub", "save changes there")
    title = f"Fix {count} website {'fault' if count == 1 else 'faults'}"
    commit = _checked(github("POST", f"{home}/git/commits", json={"message": title, "tree": tree["sha"], "parents": [top]}), "GitHub", "save changes there")
    branch = f"infi/fix-{time.strftime('%Y%m%d')}-{secrets.token_hex(3)}"
    _checked(github("POST", f"{home}/git/refs", json={"ref": f"refs/heads/{branch}", "sha": commit["sha"]}), "GitHub", "make a branch there")
    text = "Found and fixed by Infi's website check. Please look it over before merging.\n\n" + "\n".join(f"- `{c['file']}`" for c in changed)
    pull = _checked(github("POST", f"{home}/pulls", json={"title": title, "head": branch, "base": main, "body": text}), "GitHub", "open a pull request")
    return {"address": pull["html_url"], "branch": branch}
