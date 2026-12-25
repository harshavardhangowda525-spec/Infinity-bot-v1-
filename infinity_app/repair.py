"""Looks through a website's files on GitHub for common faults and writes the fix. These are plain rules, not the model."""
import difflib
import io
import os
import posixpath
import re
import zipfile
from html.parser import HTMLParser

import requests

from . import accounts
from .problem import Problem

REPO = re.compile(r"^(?:https?://)?(?:www\.)?(?:github\.com/)?([\w.-]{1,60})/([\w.-]{1,100}?)(?:\.git)?(?:/.*)?$")
READ = (".html", ".htm", ".css", ".jsx", ".tsx", ".vue", ".svelte")
SKIP = re.compile(r"(^|/)(node_modules|dist|build|\.next|\.git|vendor|coverage)/|\.min\.")
BIGGEST_ZIP, BIGGEST_FILE, MOST_FILES = 40_000_000, 400_000, 400
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
LOOSE = {"p", "li", "dt", "dd", "tr", "td", "th", "thead", "tbody", "tfoot", "option", "optgroup", "colgroup", "html", "head", "body", "rt", "rp"}
WORDS = {"phone": "phone mobile wide side overflow scroll cut screen small responsive menu off", "links": "link broken 404 click page",
         "pictures": "image picture photo logo missing icon", "code": "layout wrong style broken messed css blank"}


def fetch(owner, repo):
    """All files of the main branch: {path: bytes or None}. None means the file is there but wasn't read."""
    try:
        key = os.environ.get("GITHUB_TOKEN")
        address = f"{accounts.GITHUB}/repos/{owner}/{repo}/zipball" if key else f"https://codeload.github.com/{owner}/{repo}/zip/HEAD"
        with requests.get(address, timeout=25, stream=True, headers={"Authorization": f"Bearer {key}"} if key else {}) as answer:
            if answer.status_code in (401, 403) and key:
                raise Problem("GitHub didn't accept the key. Check that it's still valid and may open this repository.", 502)
            if answer.status_code == 404:
                raise Problem("I can't find that repository. Check the name, and that it's public or that the GitHub key may open it.", 404)
            answer.raise_for_status()
            data = b""
            for part in answer.iter_content(1 << 16):
                data += part
                if len(data) > BIGGEST_ZIP:
                    raise Problem("That repository is too big for me to read.")
    except requests.RequestException:
        raise Problem("I couldn't reach GitHub. Please try again.", 502) from None
    files, read = {}, 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for item in archive.infolist():
            path = item.filename.partition("/")[2]
            if not path or item.is_dir():
                continue
            wanted = path.lower().endswith(READ) and not SKIP.search(path) and item.file_size <= BIGGEST_FILE and read < MOST_FILES
            read += wanted
            files[path] = archive.read(item) if wanted else None
    return files


class Page(HTMLParser):
    """Finds tags that are never closed, and names used twice."""

    def __init__(self):
        super().__init__()
        self.open, self.lost, self.ids, self.twice = [], [], set(), []

    def handle_starttag(self, tag, attrs):
        name = dict(attrs).get("id")
        if name:
            (self.twice.append((name, self.getpos()[0])) if name in self.ids else self.ids.add(name))
        if tag not in VOID:
            self.open.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        at = next((i for i in range(len(self.open) - 1, -1, -1) if self.open[i][0] == tag), None)
        if at is not None:
            self.lost += [x for x in self.open[at + 1:] if x[0] not in LOOSE]
            del self.open[at:]

    def finish(self):
        self.close()
        return self.lost + [x for x in self.open if x[0] not in LOOSE]


def alt_from(src):
    name = re.sub(r"[-_\d]+|\b(img|image|final|copy|x)\b", " ", posixpath.basename(src).rsplit(".", 1)[0], flags=re.I)
    return re.sub(r"\s+", " ", name).strip().capitalize()


def line_of(text, at):
    return text.count("\n", 0, at) + 1


def look(path, text, files):
    """Returns (faults, fixed text). A fault: {group, title, why, line, fixed}."""
    faults, edits, kind = [], [], path.lower().rsplit(".", 1)[-1]

    def fault(group, title, why, at, end=None, new=None):
        if new is not None:
            if any(a < end and at < b for a, b, _ in edits):
                return
            edits.append((at, end, new))
        faults.append({"group": group, "title": title, "why": why, "file": path, "line": line_of(text, at), "fixed": new is not None})

    html, css = kind in ("html", "htm"), kind == "css"
    if html:
        head = re.search(r"<head\b[^>]*>", text, re.I)
        if head and not re.search(r"<meta[^>]+name=[\"']?viewport", text, re.I):
            fault("phone", "Phones show the desktop page, zoomed out", "The line that tells phones to use their own width is missing.",
                  head.end(), head.end(), '\n  <meta name="viewport" content="width=device-width, initial-scale=1">')
        tag = re.search(r"<html(?![^>]*\blang=)([^>]*)>", text, re.I)
        if tag:
            fault("code", "The page doesn't say its language", "Screen readers and translators guess without it. I assumed English.", tag.start(), tag.end(), f'<html lang="en"{tag[1]}>')
        page = Page()
        page.feed(text)
        lost = page.finish()
        spots = [m.start() for m in re.finditer(r"^", text, re.M)]
        for name, row in lost[:8]:
            fault("code", f"<{name}> is never closed", "Everything after it can end up in the wrong place. Close it where that part ends.", spots[row - 1])
        for name, row in page.twice[:5]:
            fault("code", f'The name "{name}" is used twice', "Links and scripts only find the first one.", spots[row - 1])
    if html or kind in ("vue", "svelte"):
        for m in re.finditer(r"<img\b(?![^>]*\balt\s*=)[^>]*?\bsrc\s*=\s*[\"']([^\"']+)[\"'][^>]*>", text, re.I):
            fault("pictures", "A picture has no description", "People who can't see it, and Google, get nothing. I took the words from the file name.",
                  m.start(), m.start() + 4, f'<img alt="{alt_from(m[1])}"')
        for m in re.finditer(r"\b(?:src|href)\s*=\s*[\"'](http://)[^\"']+\.(?:js|css|png|jpe?g|webp|svg|gif|woff2?)", text, re.I):
            fault("pictures", "A file is loaded over an unsafe address", "Browsers block it on a secure site, so it may not show.", m.start(1), m.end(1), "https://")
    if html:
        lower = {}
        for name in files:
            lower.setdefault(name.lower(), []).append(name)
        for m in re.finditer(r"<(a|img|script|link|source)\b[^>]*?\b(?:src|href)\s*=\s*[\"']([^\"'#?]+)", text, re.I):
            tag, to = m[1].lower(), m[2].strip()
            if re.match(r"[a-z][a-z0-9+.-]*:|//|\{|\$|<", to, re.I) or not to or "{{" in to or "%20" in to:
                continue
            base = to.lstrip("/") if to.startswith("/") else posixpath.join(posixpath.dirname(path), to)
            real = posixpath.normpath(base)
            options = [real, real + ".html", posixpath.join(real, "index.html")] if tag == "a" else [real]
            if real in (".", "") or any(o in files for o in options) or any(f"public/{o}" in files for o in options) or to.startswith("/api"):
                continue
            if real.startswith("..") or tag == "a" and "." not in posixpath.basename(to):
                continue
            same = lower.get(real.lower(), [])
            if len(same) != 1:
                same = [f for f in files if posixpath.basename(f).lower() == posixpath.basename(real).lower() and not SKIP.search(f)]
            what = {"a": "A link", "img": "A picture", "source": "A picture"}.get(tag, "A file")
            group = "pictures" if tag in ("img", "source") else "links"
            if len(same) == 1:
                new = "/" + same[0] if to.startswith("/") else posixpath.relpath(same[0], posixpath.dirname(path) or ".")
                fault(group, f"{what} points to the wrong place", f"{to} doesn't exist, but {same[0]} does.", m.start(2), m.end(2), new)
            else:
                fault(group, f"{what} leads nowhere", f"{to} isn't in the repository.", m.start(2))
    if kind in ("jsx", "tsx"):
        for m in re.finditer(r"<[a-zA-Z][\w.]*(?:\s+[\w-]+(?:=(?:\"[^\"]*\"|\{[^{}]*\}))?)*\s+(class)=[\"{]", text):
            fault("code", "class should be className", "React ignores or warns about class.", m.start(1), m.end(1), "className")
    styles = [(0, len(text))] if css else [(m.start(1), m.end(1)) for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", text, re.I | re.S)]
    for a, b in styles:
        clear = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), text[a:b], flags=re.S)
        depth, wide = 0, []
        for m in re.finditer(r"@media[^{]*min-width[^{]*\{|[{}]", clear):  # rules meant for big screens only are left alone
            if m[0] == "}":
                depth -= 1
                if wide and depth < wide[-1][1]:
                    wide[-1][2] = m.start()
                    wide.append([len(clear), -9, len(clear)])
            else:
                depth += 1
                if m[0] != "{":
                    wide.append([m.start(), depth, len(clear)])
        big = [w for w in wide if w[1] > 0]
        if depth > 0:
            fault("code", "A { is never closed", "Browsers skip the styles after it.", b)
        for m in re.finditer(r"(?<![\w-])(width|min-width)\s*:\s*(\d+)px(?=\s*[;}!])", clear):
            size = int(m[2])
            rule = clear[clear.rfind("{", 0, m.start()) + 1:(clear + "}").find("}", m.start())]
            if size > 380 and not re.search(r"max-width\s*:\s*100%", rule) and not any(w[0] <= m.start() < w[2] for w in big):
                fault("phone", f"Something is always {size} pixels wide", "Phones are about 390 wide, so the page slides sideways or gets cut off.",
                      a + m.start(), a + m.end(), f"{m[1]}: min(100%, {size}px)")
        for m in re.finditer(r"(?<![\w-])((?:min-)?width)\s*:\s*100vw(?=\s*[;}])", clear):
            fault("phone", "A part is a little wider than the page", "100vw also counts the scrollbar, which makes the page slide sideways.", a + m.start(), a + m.end(), f"{m[1]}: 100%")
    for start, end, new in sorted(edits, reverse=True):
        text = text[:start] + new + text[end:]
    return faults, text


def check(repo, problem="", send=False):
    """Looks through the repository. send=True also opens a pull request with the fixes."""
    found = REPO.match(repo.strip())
    if not found or set(found[2]) <= {"."} or set(found[1]) <= {"."}:
        raise Problem("Write it like name/repository, or paste its GitHub address.")
    owner, name = found[1], found[2]
    files = fetch(owner, name)
    faults, changed, read = [], [], 0
    for path, raw in files.items():
        if raw is None:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        read += 1
        seen, new = look(path, text, files)
        faults += seen
        if new != text:
            diff = list(difflib.unified_diff(text.splitlines(), new.splitlines(), lineterm="", n=1))[2:]
            changed.append({"file": path, "text": new, "diff": [d[:240] for d in diff[:80]]})
    if not read:
        raise Problem("I found no web pages or styles in that repository.")
    if send:
        if not changed:
            raise Problem("There is nothing I can fix by myself there.")
        return accounts.send_fix(owner, name, changed, sum(f["fixed"] for f in faults))
    asked = set(re.findall(r"[a-z0-9]+", problem.lower()))
    rank = {group: -len(asked & set(words.split())) for group, words in WORDS.items()}
    order = sorted(range(len(faults)), key=lambda i: (rank[faults[i]["group"]], not faults[i]["fixed"], i))
    return {"repo": f"{owner}/{name}", "read": read, "total": len(faults), "faults": [faults[i] for i in order[:60]],
            "changed": changed, "matched": bool(asked) and min(rank.values()) < 0}
