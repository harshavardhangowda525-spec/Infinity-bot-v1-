"""Lessons for writing websites in code: a brief becomes a homepage, then its other pages, and requests become changed lines."""
import colorsys
import difflib
import random
import re

from data.drawings import ART, MOVES
from data.trades import COLOURS, HELD_OUT, KINDS
from data.websites import a_brief, a_name

HUES = {"orange": (16, .95, .58), "red": (4, .8, .54), "pink": (336, .95, .68), "purple": (258, .85, .66), "blue": (221, .95, .61), "sky": (202, .88, .62), "teal": (173, .75, .38),
        "green": (146, .52, .4), "lime": (76, .88, .55), "yellow": (45, .98, .56), "gold": (40, .62, .54), "cream": (38, .6, .8), "brown": (25, .48, .42), "white": (40, .15, .92)}
FACES = {"cinematic": [("Shoulders", 900, .86, "-.01em", True), ("Archivo", 800, .92, "-.03em", False)], "editorial": [("Gloock", 400, 1, "-.02em", False), ("Archivo", 700, .98, "-.03em", False)],
         "playful": [("Bricolage", 800, .95, "-.04em", False), ("Shoulders", 900, .9, "0", False)], "calm": [("Young", 400, 1.05, "-.02em", False), ("Gloock", 400, 1.05, "-.01em", False)]}


def hexed(h, s, l):
    return "#" + "".join(f"{round(max(0, min(1, v)) * 255):02x}" for v in colorsys.hls_to_rgb(h % 360 / 360, l, s))


def light_of(colour):
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = ((v / 12.92 if v <= .04 else ((v + .055) / 1.055) ** 2.4) for v in (r, g, b))
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    x, y = sorted((light_of(a), light_of(b)))
    return (y + .05) / (x + .05)


def colours(colour, dark, tone):
    h, s, l = HUES[colour]
    if not dark and colour in ("white", "cream"):
        s, l = (.1, .16) if colour == "white" else (.42, .62)
    hot = hexed(h, s, l)
    tint = min(s, .5)
    bg, ink = (hexed(h, tint * .4, .05 + .03 * tone), hexed(h, .3, .95)) if dark else (hexed(h, .75 * min(1, s + .2), .95 + .02 * tone), hexed(h, .35, .1))
    card = hexed(h, tint * .5, .15 + .03 * tone) if dark else hexed(h, .7 * min(1, s + .1), .86 + .03 * tone)
    on = "#111111" if contrast(hot, "#111111") > contrast(hot, "#ffffff") + 1.5 else "#ffffff"
    if on == "#ffffff" and contrast(hot, on) < 3.4:
        on = "#111111"
    return {"bg": bg, "ink": ink, "hot": hot, "on": on, "card": card}


class Page:
    """Collects the style, the parts and the script of one page."""

    def __init__(self, plan, seed):
        self.rng, self.plan, self.css, self.body, self.js, self.frames = random.Random(seed), plan, [], [], [], []
        get = dict(plan)
        self.name, self.kind, self.place = get["name"], get["kind"], get["place"]
        self.mode, self.feeling, self.colour = get["look"].split()
        self.offers = [v.rstrip(".").split(": ", 1) for k, v in plan if k == "offer"]
        self.steps = [v.rstrip(".").split(": ", 1) for k, v in plan if k == "step"]
        self.head, self.line, self.close, self.button = get["headline"], get["line"], get["close"], get["button"]
        self.pages = get["pages"].split(", ")
        self.brand = self.name if self.name != "none" else f"Your {self.kind}"
        self.move = {"cinematic": 1.4, "playful": .8, "editorial": 1.2, "calm": 1.8}[self.feeling]
        self.round = {"cinematic": 0, "editorial": self.rng.choice([0, 4]), "playful": self.rng.choice([24, 32, 40]), "calm": self.rng.choice([20, 28])}[self.feeling]

    def pick(self, *options):
        return self.rng.choice(options)

    def art(self, more=""):
        lines = ART.get(self.kind) or self.rng.choice(list(ART.values()))
        text = "\n".join(lines)
        for move, (rule, frames) in MOVES.items():
            if f'class="{move}"' in text and rule not in self.css:
                self.css.append(rule)
                self.frames.append(frames)
        return f'<svg{more} viewBox="0 0 200 200" stroke-linecap="round">\n{text}\n</svg>'

    def link(self, title):
        return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") + ".html"

    def button_to(self, text="", css="btn"):
        return f'<a class="{css}" href="contact.html">{text or self.button}</a>' if "Contact" in self.pages else f'<a class="{css}" href="#contact">{text or self.button}</a>'


# ---- the opening
def big_words(p):
    """The headline, sometimes with one word in colour or words that arrive one by one."""
    words = p.head.split()
    if p.pick(1, 2, 3) == 1 and len(words) > 1:
        return " ".join(words[:-1]) + f" <em>{words[-1]}</em>", ["h1 em{font-style:normal;color:var(--hot)}"]
    if p.pick(1, 2) == 1:
        return " ".join(f'<span style="--i:{i}">{w}</span>' for i, w in enumerate(words)), [
            f"h1 span{{display:inline-block;animation:up {p.move * .6:.1f}s calc(var(--i)*.12s) cubic-bezier(.2,.8,.2,1) both}}", "@keyframes up{from{opacity:0;transform:translateY(60%) rotate(6deg)}}"]
    return p.head, [f"h1{{animation:open {p.move:.1f}s cubic-bezier(.2,.8,.2,1) both}}", "@keyframes open{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(-20% -5% -20% -5%)}}"]


def hero_split(p, h1):
    p.css += [f".hero{{min-height:86vh;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:5vw;align-items:center;padding:4vh 5vw 10vh}}",
              f".hero svg{{width:100%;max-width:{p.pick(480, 540, 600)}px;margin:auto}}", ".hero p{max-width:26em;margin:28px 0 36px;font-size:21px}"]
    text, art = f"<div>\n<h1>{h1}</h1>\n<p>{p.line}</p>\n{p.button_to()}\n</div>", p.art()
    p.body.append(f'<section class="hero">\n{text}\n{art}\n</section>' if p.pick(1, 2, 3) > 1 else f'<section class="hero">\n{art}\n{text}\n</section>')


def hero_low(p, h1):
    p.css += [".hero{position:relative;min-height:92vh;display:flex;flex-direction:column;justify-content:flex-end;padding:20vh 5vw 8vh;overflow:hidden}",
              f".hero svg{{position:absolute;right:-6vw;top:{p.pick(-4, 0, 4)}vh;width:min(78vw,{p.pick(80, 90)}vh);z-index:-1}}", ".hero p{max-width:28em;margin:24px 0 32px;font-size:20px}"]
    p.body.append(f'<section class="hero">\n{p.art()}\n<h1>{h1}</h1>\n<p>{p.line}</p>\n<div>{p.button_to()}</div>\n</section>')


def hero_middle(p, h1):
    p.css += [".hero{min-height:90vh;display:grid;place-content:center;justify-items:center;text-align:center;padding:4vh 5vw 10vh}",
              f".hero svg{{width:min(60vw,{p.pick(260, 320, 360)}px)}}", ".hero p{max-width:30em;margin:22px 0 32px;font-size:20px}"]
    p.body.append(f'<section class="hero">\n{p.art()}\n<h1>{h1}</h1>\n<p>{p.line}</p>\n{p.button_to()}\n</section>')


def hero_card(p, h1):
    p.css += [f".hero{{margin:0 2vw;min-height:84vh;padding:7vh 5vw;border-radius:{max(p.round, 8)}px;background:var(--hot);color:var(--on);display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:4vw;align-items:end}}",
              ".hero svg{width:100%;max-width:520px;align-self:center}", ".hero p{max-width:26em;margin:24px 0 32px;font-size:20px}"]
    p.css = [r.replace("h1 em{font-style:normal;color:var(--hot)}", "h1 em{font-style:normal;opacity:.55}") for r in p.css]
    p.css.append(".hero svg{--hot:var(--bg)}")
    p.css.append(".hero .btn{background:var(--on);color:var(--hot)}")
    p.body.append(f'<section class="hero">\n<div>\n<h1>{h1}</h1>\n<p>{p.line}</p>\n{p.button_to()}\n</div>\n{p.art()}\n</section>')


def hero_wide(p, h1):
    p.css += [".hero{padding:7vh 5vw 0}", f".hero .row{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:28px;margin:5vh 0}}", ".hero p{max-width:30em;font-size:20px}",
              f".band{{display:flex;justify-content:space-around;height:{p.pick(38, 44, 50)}vh;background:var(--card);border-radius:{p.round}px;overflow:hidden}}", f".band svg{{height:100%;flex:none;animation:drop {p.move:.1f}s cubic-bezier(.2,.8,.2,1) both}}",
              ".band svg:nth-child(2){animation-delay:.15s;rotate:8deg}", ".band svg:nth-child(3){animation-delay:.3s;rotate:-8deg}"]
    p.frames.append("@keyframes drop{from{transform:translateY(-110%)}}")
    p.js.append("const band=document.querySelector('.band');\nband.append(band.firstElementChild.cloneNode(true),band.firstElementChild.cloneNode(true));")
    p.body.append(f'<section class="hero">\n<h1>{h1}</h1>\n<div class="row">\n<p>{p.line}</p>\n{p.button_to()}\n</div>\n<div class="band">\n{p.art()}\n</div>\n</section>')


def hero_name(p, h1):
    p.css += [".hero{min-height:88vh;display:grid;grid-template-columns:100%;align-content:space-between;gap:4vh;overflow:hidden;padding:4vh 0 6vh}", f".run{{display:flex;white-space:nowrap;width:max-content;font:{FACE_WEIGHT(p)} {p.pick(20, 24, 26)}vw/.9 {p.face[0]};color:var(--hot);animation:run {p.pick(18, 24, 30)}s linear infinite}}",
              ".run span{padding-right:.3em}", ".hero .row{display:flex;flex-wrap:wrap;align-items:end;justify-content:space-between;gap:4vw;padding:0 5vw}", ".hero .row div{flex:1 1 340px}", ".hero p{max-width:26em;margin:22px 0 30px}", ".hero svg{width:min(80vw,380px)}"]
    p.frames.append("@keyframes run{to{transform:translateX(-50%)}}")
    word = f"<span>{p.brand}</span>"
    p.body.append(f'<section class="hero">\n<div class="run" aria-hidden="true">{word * 2}</div>\n<div class="row">\n<div>\n<h1>{h1}</h1>\n<p>{p.line}</p>\n{p.button_to()}\n</div>\n{p.art()}\n</div>\n</section>')


def hero_rain(p, h1):
    p.css += [".hero{position:relative;min-height:92vh;display:grid;place-content:center;text-align:center;justify-items:center;overflow:hidden;padding:8vh 5vw}", ".hero p{max-width:28em;margin:22px 0 32px;font-size:20px}",
              f".hero svg{{position:absolute;top:-30%;left:calc(var(--x)*1%);width:calc(var(--s)*1px);z-index:-1;opacity:.{p.pick(5, 6, 7)};animation:fall calc(var(--t)*1s) linear infinite}}"]
    p.frames.append("@keyframes fall{to{transform:translateY(170vh) rotate(var(--r))}}")
    n = p.pick(10, 12, 14)
    p.js.append(f"const hero=document.querySelector('.hero'),one=hero.querySelector('svg');\nfor(let i=0;i<{n};i++){{\nconst c=i?one.cloneNode(true):one;\nc.style=`--x:${{i*{100 // n}-4}};--s:${{70+Math.random()*110}};--t:${{8+Math.random()*9}};--r:${{Math.random()*300-150}}deg;animation-delay:-${{Math.random()*16}}s`;\nhero.append(c);\n}}")
    p.body.append(f'<section class="hero">\n<h1>{h1}</h1>\n<p>{p.line}</p>\n{p.button_to()}\n{p.art()}\n</section>')


def hero_follow(p, h1):
    p.css += [".hero{position:relative;min-height:90vh;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));align-items:center;gap:4vw;padding:6vh 5vw;overflow:hidden}",
              f".hero::before{{content:\"\";position:absolute;width:{p.pick(60, 70, 80)}vmin;height:{p.pick(60, 70, 80)}vmin;border-radius:50%;background:var(--card);left:calc(var(--mx,.7)*100%);top:calc(var(--my,.5)*100%);translate:-50% -50%;transition:left .8s ease-out,top .8s ease-out;z-index:-1}}",
              ".hero svg{width:100%;max-width:560px;transform:perspective(900px) rotateY(calc((var(--mx,.5) - .5)*30deg)) rotateX(calc((.5 - var(--my,.5))*30deg));transition:transform .3s}", ".hero p{max-width:26em;margin:26px 0 34px;font-size:20px}"]
    p.js.append("addEventListener('pointermove',e=>{\nconst s=document.querySelector('.hero').style;\ns.setProperty('--mx',e.clientX/innerWidth);\ns.setProperty('--my',e.clientY/innerHeight);\n});")
    p.body.append(f'<section class="hero">\n<div>\n<h1>{h1}</h1>\n<p>{p.line}</p>\n{p.button_to()}\n</div>\n{p.art()}\n</section>')


# ---- what they offer
def heading(p):
    return p.pick("What we do", "What you can get", "Come for this", "The good part", "Pick yours", f"Inside {p.brand}" if p.name != "none" else "What we do", "Made for you")


def offers_rows(p):
    p.css += [".rows a{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:12px 40px;padding:32px 0;border-top:1px solid var(--ink);text-decoration:none;transition:padding .4s,color .3s}", ".rows a:hover{padding-left:3vw;color:var(--hot)}", ".rows p{max-width:24em}"]
    p.body.append('<section class="rows">\n' + "\n".join(f"<a href=\"{p.link(p.pages[1]) if len(p.pages) > 2 else '#contact'}\"><h2>{t}</h2><p>{s}.</p></a>" for t, s in p.offers) + "\n</section>")


def offers_cards(p):
    p.css += [f".cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:{p.pick(12, 18, 24)}px}}", f".cards article{{display:flex;flex-direction:column;justify-content:space-between;gap:12vh;padding:30px;border-radius:{p.round}px;background:var(--card);transition:transform .4s}}",
              ".cards article:nth-child(2){background:var(--hot);color:var(--on)}", f".cards article:hover{{transform:{p.pick('translateY(-12px)', 'rotate(-2deg) scale(1.03)', 'translateY(-8px) rotate(1deg)')}}}", ".cards h2{font-size:36px}"]
    p.body.append('<section class="cards">\n' + "\n".join(f"<article><h2>{t}</h2><p>{s}.</p></article>" for t, s in p.offers) + "\n</section>")


def offers_stack(p):
    p.css += [f".stack article{{position:sticky;top:{p.pick(8, 10, 12)}vh;min-height:62vh;margin-bottom:4vh;padding:5vw;border-radius:{max(p.round, 6)}px;background:var(--card);display:flex;flex-direction:column;justify-content:space-between}}", ".stack article:nth-child(even){background:var(--hot);color:var(--on)}", ".stack h2{font-size:clamp(44px,8vw,120px)}", ".stack p{font-size:22px;max-width:22em}"]
    p.body.append('<section class="stack">\n' + "\n".join(f"<article><h2>{t}</h2><p>{s}.</p></article>" for t, s in p.offers) + "\n</section>")


def offers_slide(p):
    p.css += [".slide{display:flex;gap:20px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}", f".slide article{{flex:0 0 min(80vw,{p.pick(460, 520, 600)}px);min-height:58vh;scroll-snap-align:center;padding:36px;border-radius:{p.round}px;background:var(--card);display:grid;align-content:space-between}}", ".slide article:nth-child(odd){background:var(--ink);color:var(--bg)}"]
    p.body.append('<section class="slide">\n' + "\n".join(f"<article><h2>{t}</h2><p>{s}.</p></article>" for t, s in p.offers) + "\n</section>")


def offers_open(p):
    p.css += [".list details{border-bottom:2px solid var(--ink)}", ".list summary{display:flex;justify-content:space-between;padding:28px 0;cursor:pointer;list-style:none;font-size:clamp(28px,4vw,54px)}", ".list summary::after{content:\"+\";color:var(--hot);transition:rotate .3s}", ".list [open] summary::after{rotate:45deg}", ".list p{padding:0 0 32px;max-width:32em;font-size:20px}"]
    p.body.append(f'<section class="list">\n<h2>{heading(p)}</h2>\n' + "\n".join(f"<details{' open' if i == 0 else ''}><summary>{t}</summary><p>{s}.</p></details>" for i, (t, s) in enumerate(p.offers)) + "\n</section>")


def offers_side(p):
    p.css += [".side{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:6vw}", f".side>h2{{position:sticky;top:{p.pick(12, 16, 20)}vh;align-self:start;font-size:clamp(44px,7vw,110px)}}", ".side li{list-style:none;padding:5vh 0;border-top:4px solid var(--hot)}", ".side h3{font-size:30px;margin-bottom:10px}"]
    p.body.append(f'<section class="side">\n<h2>{heading(p)}</h2>\n<ul>\n' + "\n".join(f"<li><h3>{t}</h3><p>{s}.</p></li>" for t, s in p.offers) + "\n</ul>\n</section>")


def offers_bento(p):
    p.css += [f".bento{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));grid-auto-rows:minmax(240px,auto);gap:14px}}", f".bento div{{padding:28px;border-radius:{max(p.round, 10)}px;background:var(--card);display:flex;flex-direction:column;justify-content:flex-end;gap:8px}}", ".bento div:first-child{grid-row:span 2;background:var(--hot);color:var(--on)}", ".bento div:last-child{background:var(--ink);color:var(--bg)}", ".bento h2{font-size:clamp(32px,4vw,56px)}"]
    p.body.append('<section class="bento">\n' + "\n".join(f"<div><h2>{t}</h2><p>{s}.</p></div>" for t, s in p.offers) + "\n</section>")


def offers_round(p):
    p.css += [".round{display:flex;flex-wrap:wrap;justify-content:center;gap:0}", f".round div{{width:min(86vw,{p.pick(380, 420, 460)}px);aspect-ratio:1;border-radius:50%;background:var(--card);display:grid;place-content:center;text-align:center;padding:50px;margin:-14px;transition:scale .5s,background .5s}}", ".round div:hover{scale:1.08;background:var(--hot);color:var(--on)}", ".round h2{font-size:38px;margin-bottom:10px}"]
    p.body.append('<section class="round">\n' + "\n".join(f"<div><h2>{t}</h2><p>{s}.</p></div>" for t, s in p.offers) + "\n</section>")


# ---- how it goes
def steps_line(p):
    p.css += [".steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:36px}", ".steps div{border-top:6px solid var(--hot);padding-top:20px}", ".steps h3{font-size:28px;margin-bottom:8px}"]
    p.body.append('<section class="steps">\n' + "\n".join(f"<div><h3>{t}</h3><p>{s}.</p></div>" for t, s in p.steps) + "\n</section>")


def steps_band(p):
    p.css += [".steps{background:var(--ink);color:var(--bg)}", ".steps p{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));padding:22px 0;border-bottom:1px solid;font-size:20px}", f".steps b{{font:{FACE_WEIGHT(p)} clamp(36px,6vw,84px)/1 {p.face[0]}}}"]
    p.body.append('<section class="steps">\n' + "\n".join(f"<p><b>{t}</b> {s}.</p>" for t, s in p.steps) + "\n</section>")


def steps_notes(p):
    a, b = p.pick(3, 4, 5), p.pick(2, 3, 4)
    p.css += [".steps{display:flex;flex-wrap:wrap;justify-content:center;gap:24px}", f".steps div{{flex:0 1 300px;padding:34px 28px 60px;background:var(--hot);color:var(--on);border-radius:{p.pick(4, 8, 24)}px;rotate:-{a}deg;transition:rotate .4s}}", f".steps div:nth-child(2){{background:var(--card);color:var(--ink);rotate:{b}deg;margin-top:40px}}", ".steps div:hover{rotate:0deg}", ".steps h3{font-size:30px;margin-bottom:10px}"]
    p.body.append('<section class="steps">\n' + "\n".join(f"<div><h3>{t}</h3><p>{s}.</p></div>" for t, s in p.steps) + "\n</section>")


def steps_path(p):
    p.css += [".steps{max-width:900px;margin:auto}", ".steps div{padding:0 0 9vh 44px;border-left:3px solid var(--hot);position:relative}", ".steps div::before{content:\"\";position:absolute;left:-13px;top:4px;width:23px;height:23px;border-radius:50%;background:var(--hot)}", ".steps h3{font-size:clamp(28px,4vw,48px);line-height:1;margin-bottom:12px}"]
    p.body.append('<section class="steps">\n' + "\n".join(f"<div><h3>{t}</h3><p>{s}.</p></div>" for t, s in p.steps) + "\n</section>")


def words_run(p):
    if ".run span{padding-right:.3em}" in p.css:
        return
    p.css += [f".words{{overflow:hidden;padding:{p.pick(16, 22, 28)}px 0;background:var(--hot);color:var(--on);rotate:{p.pick('0deg', '-2deg', '1.5deg')}}}", f".words p{{white-space:nowrap;width:max-content;font:{FACE_WEIGHT(p)} {p.pick(32, 44, 60)}px/1.1 {p.face[0]};animation:slide {p.pick(16, 20, 26)}s linear infinite}}"]
    p.frames.append("@keyframes slide{to{transform:translateX(-50%)}}")
    words = " / ".join(t for t, _ in p.offers) + " / "
    p.body.append(f'<div class="words" aria-hidden="true"><p>{words * 2}{words * 2}</p></div>')


def words_fill(p):
    text = p.pick(f"{p.offers[0][1]}. {p.offers[1][1]}.", f"{p.steps[0][1]}. {p.steps[1][1]}. {p.steps[-1][1]}.")
    p.css += [f".fill{{font:{FACE_WEIGHT(p)} clamp(34px,6vw,88px)/1.1 {p.face[0]};max-width:16em}}", ".fill span{opacity:.15;animation:fill linear both;animation-timeline:view();animation-range:cover 20% cover 45%}"]
    p.frames.append("@keyframes fill{to{opacity:1}}")
    p.js.append("const f=document.querySelector('.fill');\nf.innerHTML=f.textContent.split(' ').map(w=>`<span>${w}</span>`).join(' ');")
    p.body.append(f'<section class="fill">{text}</section>')


# ---- the last word
def end_panel(p):
    p.css += [".end{background:var(--hot);color:var(--on);text-align:center;padding:18vh 5vw}", ".end h2{font-size:clamp(48px,10vw,150px);margin-bottom:36px}", ".end .btn{background:var(--on);color:var(--hot)}"]
    p.body.append(f'<section class="end" id="contact">\n<h2>{p.close}</h2>\n{p.button_to()}\n</section>')


def end_link(p):
    p.css += [f".end a{{display:block;font:{FACE_WEIGHT(p)} clamp(52px,12vw,190px)/.95 {p.face[0]};text-decoration:none;transition:color .4s,letter-spacing .6s}}", ".end a:hover{color:var(--hot);letter-spacing:.01em}", ".end p{font-size:22px;margin-bottom:20px}"]
    p.body.append(f'<section class="end" id="contact">\n<p>{p.close}</p>\n{p.button_to(css="go")}\n</section>')


def end_card(p):
    p.css += [f".end{{margin:0 2vw 2vw;border-radius:{max(p.round, 12)}px;background:var(--card);display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:40px;padding:9vh 5vw}}", ".end h2{font-size:clamp(44px,8vw,120px);max-width:8em}"]
    p.body.append(f'<section class="end" id="contact">\n<h2>{p.close}</h2>\n{p.button_to()}\n</section>')


def FACE_WEIGHT(p):
    return p.face[1]


HEROES = {"cinematic": [hero_low, hero_name, hero_follow, hero_low, hero_split], "editorial": [hero_split, hero_wide, hero_name, hero_middle, hero_follow], "playful": [hero_rain, hero_card, hero_wide, hero_middle, hero_split], "calm": [hero_middle, hero_split, hero_card, hero_follow, hero_low]}
OFFERS = {"cinematic": [offers_rows, offers_stack, offers_slide, offers_side], "editorial": [offers_rows, offers_side, offers_open, offers_bento], "playful": [offers_cards, offers_bento, offers_round, offers_stack, offers_slide], "calm": [offers_round, offers_cards, offers_open, offers_side]}
STEPS = {"cinematic": [steps_band, steps_line, steps_path], "editorial": [steps_line, steps_band, steps_path], "playful": [steps_notes, steps_line, steps_path], "calm": [steps_path, steps_line, steps_notes]}
ENDS = [end_panel, end_link, end_card]


def nav(p):
    p.css += [f"nav{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px 32px;padding:{p.pick(20, 24, 28)}px 5vw}}", "nav div{display:flex;flex-wrap:wrap;gap:6px 26px}", "nav a{text-decoration:none}", "nav div a:hover{color:var(--hot)}", f"nav b{{font:{FACE_WEIGHT(p)} 28px/1 {p.face[0]}}}"]
    links = "".join(f'<a href="{p.link(t)}">{t}</a>' for t in p.pages[1:])
    return f'<nav>\n<a href="index.html"><b>{p.brand}</b></a>\n' + (f"<div>{links}</div>\n" if links else "") + "</nav>"


def homepage(plan, seed, colour=None):
    p = Page(plan, seed)
    p.face = p.rng.choice(FACES[p.feeling])
    family, weight, leading, tight, caps = p.face
    c = colours(p.colour, p.mode == "dark", p.rng.random())
    size = p.pick("52px,10vw,150px", "50px,9vw,132px", "56px,11vw,170px") if family == "Shoulders" else p.pick("44px,7vw,104px", "42px,6.4vw,96px", "46px,8vw,120px")
    p.css += ["*{margin:0;padding:0;box-sizing:border-box}", ":root{", *(f"--{k}:{v};" for k, v in c.items()), "}", "body{background:var(--bg);color:var(--ink);font:18px/1.6 Figtree,sans-serif;overflow-x:hidden}", "a{color:inherit}",
              f"h1,h2,h3{{font-family:{family};font-weight:{weight};line-height:{leading};letter-spacing:{tight}{';text-transform:uppercase' if caps else ''}}}", f"h1{{font-size:clamp({size})}}", "h2{font-size:clamp(34px,5vw,72px)}", f"section{{padding:{p.pick(12, 14, 16)}vh 5vw}}",
              f".btn{{display:inline-block;padding:{p.pick('16px 30px', '18px 34px', '20px 38px')};background:var(--hot);color:var(--on);border-radius:{99 if p.round > 8 else p.round}px;text-decoration:none;transition:transform .3s}}", f".btn:hover{{transform:{p.pick('translateY(-4px)', 'scale(1.06)', 'rotate(-2deg) scale(1.05)')}}}"]
    top = nav(p)
    h1, more = big_words(p)
    p.css += more
    p.rng.choice(HEROES[p.feeling])(p, h1)
    extra = p.pick(words_run, words_fill, None)
    if extra is words_run:
        extra(p)
    p.rng.choice(OFFERS[p.feeling])(p)
    if extra is words_fill:
        extra(p)
    p.rng.choice(STEPS[p.feeling])(p)
    p.rng.choice(ENDS)(p)
    if p.pick(1, 2, 3) > 1:
        p.css.append(".rise{animation:rise linear both;animation-timeline:view();animation-range:entry 0% entry 60%}")
        p.frames.append(f"@keyframes rise{{from{{opacity:0;transform:{p.pick('translateY(80px)', 'translateY(60px) scale(.94)', 'translateX(-60px)')}}}}}")
        p.body[1:] = [re.sub(r'<section class="(rows|cards|list|bento|round|steps)"', r'<section class="\1 rise"', b, count=1) for b in p.body[1:]]
    p.css.append("footer{display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px;padding:32px 5vw}")
    foot = f'<footer>\n<p>{p.brand}{", " + p.place if p.place != "none" else ""}</p>\n<p class="todo">Your phone number</p>\n<p class="todo">Your address</p>\n</footer>'
    p.css += dict.fromkeys(p.frames)
    title = p.brand + (f", {p.place}" if p.place != "none" else "")
    script = "<script>\n" + "\n".join(p.js) + "\n</script>\n" if p.js else ""
    return p, "\n".join(["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width">', f"<title>{title}</title>", "<style>", *p.css, "</style>", "</head>", "<body>", top, "<main>", *p.body, "</main>", foot, script + "</body>", "</html>"])


# ---- the other pages: only what goes inside <main>
def inner(p, title, seed):
    rng = random.Random(seed)
    low = title.lower()
    say = {"contact": p.close, "about": p.head, "prices": "Clear prices, no surprises", "questions": "Ask us anything", "gallery": "Have a look around", "reviews": "In their words"}.get(low, p.line)
    out = ["<main>", "<style>"]
    css, body = [], []
    css.append(rng.choice([f".top{{padding:14vh 5vw 8vh}}", ".top{padding:18vh 5vw;background:var(--hot);color:var(--on)}", ".top{min-height:56vh;display:grid;align-content:end;padding:8vh 5vw;background:var(--card)}", ".top{text-align:center;padding:16vh 5vw 8vh}.top p{margin:auto}"]))
    css += [".top p{max-width:28em;margin-top:20px;font-size:20px}"]
    body.append(f'<section class="top">\n<h1>{title}</h1>\n<p>{say if say.endswith(".") else say + "."}</p>\n</section>')
    r = p.round
    if low == "contact":
        css += [".ask{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:18px}", f".ask div{{padding:28px;background:var(--card);border-radius:{r}px}}", ".ask h3{margin-bottom:12px;font-size:26px}"]
        body.append('<section class="ask">\n' + "\n".join(f'<div><h3>{a}</h3><p class="todo">{b}</p></div>' for a, b in [("Call", "Your phone number"), ("Write", "Your email"), ("Visit", "Your address"), ("Open", "Your opening hours")]) + "\n</section>")
    elif low in ("about", "gallery", "reviews", "questions", "prices") or re.search(r"\b(team|story|coaches|people|doctors|trainers|us|studio|shop|work|farm|school)\b", low):
        if low == "prices":
            css += [".price p{display:flex;justify-content:space-between;gap:20px;padding:26px 0;border-bottom:1px solid var(--ink);font-size:clamp(22px,3vw,36px)}"]
            body.append('<section class="price">\n' + "\n".join(f'<p>{t} <span class="todo">Your price</span></p>' for t, _ in p.offers) + "\n</section>")
        elif low == "questions":
            css += [".qa details{padding:26px 0;border-bottom:2px solid var(--ink)}", ".qa summary{cursor:pointer;font-size:26px}", ".qa p{margin-top:14px;max-width:34em}"]
            body.append('<section class="qa">\n' + "\n".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in [(f"What do you offer?", p.line), ("How does it work?", " ".join(f"{s}." for _, s in p.steps[:2])), ("How do I start?", f"{p.close}. Send us a message from the contact page.")]) + "\n</section>")
        elif low == "gallery" or re.search(r"\bwork\b", low):
            css += [".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px}", f".grid p{{aspect-ratio:{rng.choice(['1', '4/5', '4/3'])};display:grid;place-content:center;background:var(--card);border-radius:{r}px;transition:scale .4s}}", ".grid p:nth-child(3n+1){background:var(--hot);color:var(--on)}", ".grid p:hover{scale:.96}"]
            body.append('<section class="grid">\n' + "\n".join(f'<p class="todo">Your photo: {t.lower()}</p>' for t, _ in p.offers) + "\n</section>")
        elif low == "reviews" or re.search(r"team|coaches|people|doctors|trainers", low):
            who = "What a customer said" if low == "reviews" else "Name and what they do"
            css += [".who{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:20px}", f".who div{{min-height:{rng.choice([300, 360, 420])}px;padding:26px;background:var(--card);border-radius:{r}px;display:flex;align-items:end}}", ".who div:nth-child(even){margin-top:60px;background:var(--hot);color:var(--on)}"]
            body.append('<section class="who">\n' + "\n".join([f'<div><p class="todo">{who}</p></div>'] * 3) + "\n</section>")
        else:
            css += [f".tell{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:5vw}}", ".tell h2{color:var(--hot)}", ".tell p{font-size:22px;margin-bottom:22px}"]
            body.append(f'<section class="tell">\n<h2>{p.head}</h2>\n<div>\n' + "\n".join(f"<p>{s}.</p>" for _, s in p.steps) + '\n<p class="todo">Two or three sentences about how it started</p>\n</div>\n</section>')
    else:
        roll = rng.randrange(3)
        if roll == 0:
            css += [".part{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:4vw;align-items:center;padding:9vh 5vw}", ".part:nth-child(even){background:var(--card)}", ".part p{font-size:22px}"]
            body += [f'<section class="part">\n<h2>{t}</h2>\n<p>{s}.</p>\n</section>' for t, s in p.offers]
        elif roll == 1:
            css += [f".all{{display:grid;gap:18px}}", f".all article{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:30px;min-height:40vh;padding:36px;background:var(--card);border-radius:{r}px;transition:background .4s}}", ".all article:hover{background:var(--hot);color:var(--on)}", ".all p{max-width:22em}"]
            body.append('<section class="all">\n' + "\n".join(f"<article><h2>{t}</h2><p>{s}.</p></article>" for t, s in p.offers) + "\n</section>")
        else:
            css += [".all{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:50px 30px}", ".all div{border-top:8px solid var(--hot);padding-top:22px}", ".all h2{font-size:38px;margin-bottom:14px}"]
            body.append('<section class="all">\n' + "\n".join(f"<div><h2>{t}</h2><p>{s}.</p></div>" for t, s in p.offers) + "\n</section>")
        css.append(".next{text-align:center}")
        body.append(f'<section class="next">\n<h2>{p.close}</h2>\n<br>\n{p.button_to()}\n</section>')
    return "\n".join([*out, *css, "</style>", *body, "</main>"])


# ---- changes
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
        at = next((i for i in range(len(rows)) if rows[i:i + len(gone)] == gone), None)
        if at is None:
            return None
        rows[at:at + len(gone)] = come
    return "\n".join(rows) if groups else None


def a_change(rng, p, code):
    """(request, new code) for a homepage."""
    c = dict(re.findall(r"^--(\w+):(#\w+);$", code, re.M))
    roll = rng.randrange(12)

    def paint(colour, mode):
        new = colours(colour, mode == "dark", rng.random())
        out = code
        for k, v in new.items():
            out = out.replace(f"--{k}:{c[k]};", f"--{k}:{v};", 1)
        return out
    if roll <= 2:
        new = rng.choice([x for x in COLOURS if x != p.colour])
        return rng.choice(["make it {}", "change the colour to {}", "use {} instead", "i want {}", "can it be {}?", "try {}", "{} would be better", "Make the colour {}"]).format(new), paint(new, p.mode)
    if roll == 3:
        new = "light" if p.mode == "dark" else "dark"
        return rng.choice(["make it {}", "use a {} background", "can we go {}?", "{} mode please", "Make the background {}"]).format(new), paint(p.colour, new)
    if roll in (4, 5):
        words = rng.choice(rng.choice(list(KINDS.values()))["heads"])
        old = re.search(r"<h1>(.*)</h1>", code)[0]
        plain = f"<h1>{words}</h1>"
        ask = rng.choice(["change the headline to {}", "headline should say {}", 'make the title "{}"', "the headline must be: {}", "Change the headline to “{}”"]).format(words) if roll == 4 else None
        if roll == 5:
            words = rng.choice([h for h in KINDS[p.kind]["heads"] if h != p.head])
            plain, ask = f"<h1>{words}</h1>", rng.choice(["another headline", "i don't like the headline", "try a different title", "give me a better headline", "change the headline"])
        return ask, code.replace(old, plain, 1)
    if roll == 6:
        new = a_name(rng)
        return rng.choice(["the name is {}", "we are called {}", "change the name to {}", "rename it to {}"]).format(new), code.replace(p.brand, new)
    if roll == 7:
        new = rng.choice(["Call us", "Book now", "Get started", "Say hello", "Order now", "Visit us", "Message us"])
        return rng.choice(["the button should say {}", "change the button to {}", "button text: {}"]).format(new), re.sub(rf'(<a class="(?:btn|go)"[^>]*>){re.escape(p.button)}</a>', rf"\g<1>{new}</a>", code)
    if roll == 8:
        phone = f"+{rng.choice([91, 91, 44, 1, 353, 61])} {rng.randint(70000, 99999)} {rng.randint(10000, 99999)}"
        return rng.choice(["my phone number is {}", "phone: {}", "add our number {}", "our number is {}"]).format(phone), code.replace('<p class="todo">Your phone number</p>', f"<p>{phone}</p>", 1)
    if roll == 9:
        size = re.search(r"^h1\{font-size:clamp\((\d+)px,([\d.]+)vw,(\d+)px\)\}$", code, re.M)
        up = rng.random() < .5
        k = 1.25 if up else .75
        new = f"h1{{font-size:clamp({round(int(size[1]) * k)}px,{round(float(size[2]) * k, 1):g}vw,{round(int(size[3]) * k)}px)}}"
        return rng.choice(["bigger headline", "make the headline bigger", "the title should be larger"] if up else ["smaller headline", "make the headline smaller", "the title is too big"]), code.replace(size[0], new, 1)
    if roll == 10:
        n = {"cinematic": 28, "editorial": 24, "playful": 0, "calm": 0}[p.feeling]
        old = re.search(r"border-radius:\d+px;text-decoration:none", code)[0]
        return rng.choice(["round buttons", "make the button round", "rounder button"] if n else ["square buttons", "make the button square", "sharp corners on the button"]), code.replace(old, f"border-radius:{99 if n else 0}px;text-decoration:none", 1)
    t, _ = rng.choice(p.offers)
    s = rng.choice([o for k in KINDS.values() for o in k["offers"]])[1]
    old = next(o[1] for o in p.offers if o[0] == t)
    return f"{t.lower()} should say: {s}", code.replace(old, s)


def lessons(count, seed=5):
    rng = random.Random(seed)
    kinds = [k for k in KINDS if k not in HELD_OUT]
    out = []
    while len(out) < count:
        text, plan = a_brief(rng, kinds)
        s = rng.randrange(10 ** 9)
        p, code = homepage(plan, s)
        talk = [{"role": "user", "content": text}, {"role": "assistant", "content": code}]
        if len(p.pages) > 1 and rng.random() < .6:
            title = rng.choice([*p.pages[1:], rng.choice(["About", "Prices", "Gallery", "Questions", "Reviews"])])
            talk += [{"role": "user", "content": f"Write the {title} page."}, {"role": "assistant", "content": inner(p, title, rng.random())}]
        else:
            ask, new = a_change(rng, p, code)
            lines = changed_lines(code, new)
            if not lines or apply(code, lines) != new or len(lines) > 900:
                if rng.random() < .9:
                    continue
            else:
                talk += [{"role": "user", "content": ask}, {"role": "assistant", "content": lines}]
        out.append({"messages": talk, "code": True})
    return out


def main():
    """Writes data/train_code.jsonl: the code lessons, and enough ordinary talk that Infi doesn't forget it."""
    import json
    from pathlib import Path
    here = Path(__file__).parent
    with open(here / "train.jsonl", encoding="utf-8") as f:
        talk = [row for row in map(json.loads, f) if not row.get("code")]
    rows = lessons(1120) + random.Random(1).sample(talk, 1000)
    with open(here / "train_code.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    print(len(rows), "lessons")


if __name__ == "__main__":
    main()
