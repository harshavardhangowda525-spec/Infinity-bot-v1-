"""Website code as Infi writes it: changed lines, and tidying what was cut short."""
import difflib
import re


def changed_lines(old, new):
    """The lines that go (-) and the lines that come instead (+)."""
    out = []
    a, b = old.split("\n"), new.split("\n")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            if i1 == i2:  # something new: say which line it follows
                i1, j1 = i1 - 1, j1 - 1
            out += ["- " + x for x in a[i1:i2]] + ["+ " + x for x in b[j1:j2]]
    return "\n".join(out)


def apply(old, change):
    """Puts changed lines into the code. Returns None if a line to change isn't there."""
    rows, groups, last = old.split("\n"), [], ""
    for row in change.split("\n"):
        if row[:2] == "- ":
            if last != "-":
                groups.append(([], []))
            groups[-1][0].append(row[2:])
            last = "-"
        elif row[:2] == "+ " and groups:
            groups[-1][1].append(row[2:])
            last = "+"
    for gone, come in groups:
        bare = [row.strip() for row in gone]
        at = next((i for i in range(len(rows)) if [row.strip() for row in rows[i:i + len(gone)]] == bare), None)
        if at is None:
            return None
        rows[at:at + len(gone)] = come
    return "\n".join(rows) if groups else None


def finish(code):
    """Closes a page whose end is missing, and drops anything before or after it."""
    start = code.find("<!DOCTYPE html>")
    code = code[max(start, 0):].strip()
    if "</html>" in code:
        return code[:code.index("</html>") + 7]
    if "</style>" not in code:
        return ""  # stopped before there was anything to show
    if code.count("<script>") > code.count("</script>"):
        code = code[:code.rindex("<script>")].rstrip()
    end = code.rfind(">")
    code = code[:end + 1]
    for tag in ("main", "body", "html"):
        if f"</{tag}>" not in code:
            code += f"\n</{tag}>"
    return code


def finish_main(code):
    """The same for another page, of which only <main> is written."""
    start = code.find("<main>")
    if start < 0 or "</style>" not in code:
        return ""
    code = code[start:]
    return code[:code.index("</main>") + 7] if "</main>" in code else code[:code.rfind(">") + 1] + "\n</main>"


def titles(code):
    """The other pages a homepage links to, as {file: title}."""
    top = re.search(r"<nav>.*?</nav>", code, re.S)
    return {f: t for f, t in re.findall(r'<a href="([a-z0-9-]+\.html)">([^<]+)</a>', top[0] if top else "") if f != "index.html"}
