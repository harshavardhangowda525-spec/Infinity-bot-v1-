"""Website code as Infi writes it: changed lines, and tidying what was cut short."""
import colorsys
import difflib
import re


def changed_lines(old, new):
    """The lines that go (-) and the lines that come instead (+)."""
    out = []
    a, b = old.split("\n"), new.split("\n")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            if i1 == i2:  # something new: say which line it follows, or comes before if there are more lines like that
                if i1 and a.index(a[i1 - 1]) == i1 - 1 or i2 == len(a):
                    i1, j1 = i1 - 1, j1 - 1
                else:
                    i2, j2 = i2 + 1, j2 + 1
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


# hue, strength and lightness of each colour Infi knows by name
SHADES = {"orange": (16, .95, .58), "red": (4, .8, .54), "pink": (336, .95, .68), "purple": (258, .85, .66), "blue": (221, .95, .61), "sky": (202, .88, .62),
          "teal": (173, .75, .38), "green": (146, .52, .4), "lime": (76, .88, .55), "yellow": (45, .98, .56), "gold": (40, .62, .54), "brown": (25, .48, .42)}
SHADE = re.compile(r"\s*--(bg|ink|hot|card):#([0-9a-f]{6});\s*")


def true_colour(line, before):
    """One colour line of a homepage. Infi first writes the colour's name; if the number is another colour, this puts it right."""
    name, found = re.search(r"/\* (\w+), \w+, \w+ \*/", before), SHADE.fullmatch(line)
    if not name or name[1] not in SHADES or not found:
        return line
    hue, strength, light = SHADES[name[1]]
    h, l, s = colorsys.rgb_to_hls(*(int(found[2][i:i + 2], 16) / 255 for i in (0, 2, 4)))
    away = abs(h * 360 - hue) % 360
    if s < .05 or min(away, 360 - away) <= 25:
        return line
    if found[1] == "hot":
        l, s = light, strength
    number = "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb(hue / 360, l, s))
    return line.replace(found[2], number)


def readable(line, before):
    """The colour of words on a button: black or white, whichever can be read on it."""
    hot = re.search(r"--hot:#([0-9a-f]{6});", before)
    if not hot or not re.fullmatch(r"\s*--on:#[0-9a-f]{6};\s*", line):
        return line
    r, g, b = ((v / 12.92 if v <= .04 else ((v + .055) / 1.055) ** 2.4) for v in (int(hot[1][i:i + 2], 16) / 255 for i in (0, 2, 4)))
    light = .2126 * r + .7152 * g + .0722 * b
    dark_words, white_words = (light + .05) / .055, 1.05 / (light + .05)
    return re.sub("#[0-9a-f]{6}", "#111111" if dark_words > white_words + 1.5 or white_words < 3.4 else "#ffffff", line)


MOVING = re.compile(r"\.(spin|sway|float|puff|beat|draw)\{|@keyframes (spin|sway|float|puff|beat|draw)\{|</style>$")


def movement(line, before, moves):
    """A drawing moves in a way that suits the business. Infi writes that movement before it draws: this makes it the right one.
    `moves` holds the (name, rule, frames) for this business. Gives back the line, or "" for one to leave out, or None to keep it."""
    rule, frames = re.match(r"\.(spin|sway|float|puff|beat|draw)\{", line), re.match(r"@keyframes (spin|sway|float|puff|beat|draw)\{", line)
    if line == "</style>":
        late = [r for name, r, f in moves if r not in before] + [f for name, r, f in moves if f not in before]
        return "\n".join(late + [line]) if late else None
    if not rule and not frames:
        return None
    right = [(r if rule else f) for name, r, f in moves]
    if line in right:
        return None
    return "\n".join(r for r in right if r not in before)


STRAYS = re.compile(r"h1\{font-size|h2|section|footer|\.(?!h)[a-z]|</style")  # what may only come after the opening scene


def back_on_track(line, before):
    """A long message can make Infi skip the styles of the headline and the opening scene, which every homepage needs.
    Gives back the few letters that line starts with, for Infi to write the rest, or ""."""
    if "\nh1,h2,h3{" in before and "\nh1{font-size" not in before and "\nnav{" not in before and re.match("h2", line):
        return "h1{font-size:"
    if "\nnav b{" in before and ".hero" not in before and STRAYS.match(line):
        return ".hero{" if "\nh1" in before.split("\nnav b{")[1] else "h1 em{"
    return ""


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
