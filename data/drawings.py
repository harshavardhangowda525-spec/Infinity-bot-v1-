"""Small drawings in code (SVG, 200 by 200), one for each kind of business. Infi learns to draw from these."""
H, I, C, B = 'fill="var(--hot)"', 'fill="var(--ink)"', 'fill="var(--card)"', 'fill="var(--bg)"'
L = 'fill="none" stroke="var(--ink)" stroke-width="{w}" stroke-linecap="round"'


def line(d, w=6, colour="ink", more=""):
    return f'<path d="{d}" fill="none" stroke="var(--{colour})" stroke-width="{w}"{more}/>'


def dot(x, y, r, c=H, more=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" {c}{more}/>'


def box(x, y, w, h, c=H, r=0, more=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{f" rx={chr(34)}{r}{chr(34)}" if r else ""} {c}{more}/>'


def shape(d, c=H, more=""):
    return f'<path d="{d}" {c}{more}/>'


def group(move, *parts):
    return "\n".join([f'<g class="{move}">', *parts, "</g>"])


# move words: spin, sway, float, puff, beat, draw. Each drawing is a list of lines.
ART = {
    "bakery": [shape("M30 130c-14-60 40-84 70-84s84 24 70 84q-70 26-140 0z"), line("M72 66l-10 34M104 58l-6 40M136 66l-4 36", 8), group("puff", line("M70 34q-8-10 0-20M100 28q-8-10 0-20M130 34q-8-10 0-20", 5))],
    "cafe": [shape("M40 80h100v40a40 40 0 0 1-40 40h-20a40 40 0 0 1-40-40z"), line("M140 92h12a16 16 0 0 1 0 34h-14", 8, "hot"), line("M30 176h120"), group("puff", line("M70 62q-10-12 0-24t0-24M108 62q-10-12 0-24t0-24", 5))],
    "gym": [group("sway", box(20, 92, 160, 14, I, 7), box(34, 58, 22, 82, H, 8), box(144, 58, 22, 82, H, 8), box(16, 74, 14, 50, I, 6), box(170, 74, 14, 50, I, 6))],
    "yoga studio": [group("float", shape("M100 40q36 50 0 100q-36-50 0-100z"), shape("M100 140q-60 0-76-60q60 0 76 60z", H, ' opacity=".6"'), shape("M100 140q60 0 76-60q-60 0-76 60z", H, ' opacity=".6"')), line("M40 164h120", 5)],
    "restaurant": [shape("M24 96h152a76 66 0 0 1-152 0z"), line("M20 96h160", 8), box(76, 160, 48, 10, I, 5), group("puff", line("M80 76q-10-12 0-24t0-24M118 76q-10-12 0-24t0-24", 5))],
    "dental clinic": [group("float", shape("M54 40q24-14 46 0q22-14 46 0c30 26 6 60 2 92c-4 40-26 36-32 4c-4-22-28-22-32 0c-6 32-28 36-32-4c-4-32-28-66 2-92z"), line("M70 62q-6 14 0 30", 7, "bg")), line("M168 30v24M156 42h24", 5)],
    "medical clinic": [box(40, 40, 120, 120, H, 34), group("beat", box(90, 66, 20, 68, B, 6), box(66, 90, 68, 20, B, 6)), line("M10 178h50l12-20 16 30 12-10h90", 5)],
    "skin clinic": [group("float", shape("M100 24q54 66 54 102a54 54 0 0 1-108 0q0-36 54-102z"), line("M74 124a28 28 0 0 0 24 30", 7, "bg")), dot(160, 50, 9, I), dot(38, 66, 6, I)],
    "physiotherapy clinic": [dot(116, 42, 18, I), group("sway", line("M112 70q-34 30-20 62l44 34", 18, "hot"), line("M106 80l50-24M98 128l-46 34", 12)), line("M24 178h152", 5)],
    "salon": [group("sway", line("M66 150L132 40M134 150L68 40", 10), dot(56, 162, 18, 'fill="none" stroke="var(--hot)" stroke-width="10"'), dot(144, 162, 18, 'fill="none" stroke="var(--hot)" stroke-width="10"')), dot(100, 97, 6)],
    "hotel": [dot(150, 46, 24), dot(140, 40, 22, B), box(24, 110, 152, 36, H, 10), box(34, 90, 48, 28, C, 8), line("M24 80v88M176 120v48", 9), group("float", dot(60, 40, 4, I), dot(96, 26, 3, I))],
    "travel company": [group("float", dot(140, 56, 24)), shape("M10 160L74 60l64 100z", I), shape("M80 160l46-70 60 70z", H, ' opacity=".7"'), shape("M74 60l-18 28 18-6 16 8z", B)],
    "real estate agency": [shape("M100 30l80 66v74H20V96z"), box(84, 118, 32, 52, B, 4), box(42, 104, 26, 26, C, 3), box(132, 104, 26, 26, C, 3), group("puff", dot(150, 26, 8, C), dot(164, 14, 6, C))],
    "architecture studio": [line("M20 170V70l60-40v140M80 80h100v90H20", 5, "ink", ' class="draw"'), box(100, 100, 24, 24), box(140, 100, 24, 24, C), box(38, 88, 22, 40)],
    "construction company": [line("M60 176V30M30 176h60M60 40h120M60 40L30 60M60 20l100 20", 8), group("sway", line("M140 40v50", 4), box(118, 90, 44, 32))],
    "interior design studio": [group("sway", line("M100 10v40", 5), shape("M60 100a40 50 0 0 1 80 0z")), shape("M60 100h80l34 70H26z", H, ' opacity=".18"'), box(50, 156, 100, 20, I, 8)],
    "law firm": [line("M100 30v130M64 166h72", 9), group("sway", line("M36 56h128", 7), shape("M12 104a24 24 0 0 0 48 0z"), shape("M140 104a24 24 0 0 0 48 0z"), line("M36 56l-22 48M36 56l22 48M164 56l-22 48M164 56l22 48", 3))],
    "accounting firm": [box(30, 110, 28, 60, C, 5), box(70, 84, 28, 86, H, 5), box(110, 60, 28, 110, C, 5), box(150, 30, 28, 140, H, 5), line("M30 86L84 60l40-22 50-26", 5, "ink", ' class="draw"')],
    "marketing agency": [group("sway", shape("M40 80l90-44v116l-90-40z"), box(22, 78, 22, 36, I, 6), line("M62 122l10 44", 12)), group("beat", line("M150 70l24-14M154 94h28M150 118l24 14", 6))],
    "photography studio": [box(20, 56, 160, 108, I, 18), box(72, 38, 56, 24, I, 8), dot(100, 110, 42), group("spin", line("M100 72l22 28M136 104l-20 30M112 146l-34-8M66 128l8-34M76 80l34 4", 5, "bg")), dot(156, 76, 6, B)],
    "music school": [group("spin", dot(100, 100, 84, I), dot(100, 100, 62, 'fill="none" stroke="var(--bg)" stroke-width="2"'), dot(100, 100, 46, 'fill="none" stroke="var(--bg)" stroke-width="2"'), dot(100, 100, 30), dot(100, 86, 4, B)), dot(100, 100, 5, B)],
    "event company": [group("float", dot(70, 66, 34), line("M70 100q10 30-6 70", 3)), group("float", dot(126, 50, 30, C), line("M126 80q-10 40-40 90", 3)), box(160, 120, 10, 10, I), box(26, 140, 8, 8, H), box(150, 160, 8, 8, H)],
    "wedding planner": [group("sway", dot(78, 116, 44, 'fill="none" stroke="var(--hot)" stroke-width="12"'), dot(124, 116, 44, 'fill="none" stroke="var(--ink)" stroke-width="12"'), shape("M78 62l-16-18 8-10h16l8 10z", C))],
    "fashion label": [group("sway", line("M100 46v-8a12 12 0 1 1 12-12M100 46L40 86h120z", 6), shape("M56 86h88l-12 34 26 60H42l26-60z"))],
    "jewellery store": [group("float", shape("M54 54h92l34 40-80 86-80-86z"), shape("M54 54l46 126 46-126z", C, ' opacity=".5"'), line("M20 94h160", 4, "bg")), line("M100 16v18M40 24l10 16M160 24l-10 16", 5)],
    "school": [group("sway", shape("M60 40l24-10 60 110-24 10z"), shape("M144 140l-24 10 26 24z", I), shape("M60 40l24-10-8-14-24 10z", C)), line("M24 176q40-16 70 0t80-4", 6, "ink", ' class="draw"')],
    "daycare": [box(24, 104, 66, 66, H, 10), box(104, 104, 66, 66, C, 10), group("sway", box(66, 32, 64, 64, I, 10)), dot(57, 137, 16, B), shape("M137 118l18 34h-36z", H)],
    "software company": [box(16, 36, 168, 124, I, 14), dot(34, 52, 5), dot(50, 52, 5, C), line("M36 84h60M52 106h84M36 128h40", 7, "hot", ' class="draw"'), box(140, 78, 26, 14, C, 7)],
    "startup app": [group("float", box(58, 14, 84, 172, I, 18), box(66, 26, 68, 148, B, 10), box(74, 36, 52, 34, H, 8), box(74, 78, 52, 12, C, 6), box(74, 98, 34, 12, C, 6)), group("beat", dot(148, 40, 14))],
    "car workshop": [group("spin", dot(100, 100, 82, I), dot(100, 100, 52, C), line("M100 60v80M60 100h80M72 72l56 56M128 72l-56 56", 9), dot(100, 100, 14))],
    "farm": [group("float", dot(144, 52, 26)), shape("M0 110q60-34 110-8t90-6v104H0z", H, ' opacity=".5"'), shape("M0 140q50-20 100 0t100-6v66H0z"), line("M40 200q10-30 40-56M100 200v-58M160 200q-10-30-30-54", 4, "bg")],
    "pet clinic": [group("beat", shape("M100 92c30 0 52 28 48 52c-4 22-28 16-48 16s-44 6-48-16c-4-24 18-52 48-52z"), dot(48, 88, 17), dot(80, 54, 18), dot(120, 54, 18), dot(152, 88, 17))],
    "charity": [group("beat", shape("M100 160C20 110 30 50 68 50c18 0 28 12 32 22c4-10 14-22 32-22c38 0 48 60-32 110z")), line("M16 178q40-24 84-4 44-20 84 4", 7)],
    "personal portfolio": [line("M20 130q30-90 50-40t-14 60q40-10 56-60t-6 60q30 0 74-30", 8, "ink", ' class="draw"'), group("float", dot(160, 60, 22))],
    "ice cream shop": [shape("M62 96h76l-38 92z", C), group("sway", dot(74, 76, 32), dot(126, 76, 32, I), dot(100, 44, 32)), line("M78 116l34 40M122 116l-34 40", 3)],
    "bookshop": [shape("M100 52Q60 30 16 44v112q44-14 84 8z"), shape("M100 52q40-22 84-8v112q-44-14-84 8z", C), line("M34 70q28-6 50 6M34 94q28-6 50 6M116 76q24-12 50-6M116 100q24-12 50-6", 4), group("float", line("M100 34V14M82 38L72 20M118 38l10-18", 5, "hot"))],
}
MOVES = {
    "spin": (".spin{transform-origin:100px 100px;animation:spin 14s linear infinite}", "@keyframes spin{to{transform:rotate(360deg)}}"),
    "sway": (".sway{transform-origin:100px 20px;animation:sway 4s ease-in-out infinite alternate}", "@keyframes sway{from{transform:rotate(-5deg)}to{transform:rotate(5deg)}}"),
    "float": (".float{animation:float 5s ease-in-out infinite alternate}", "@keyframes float{from{transform:translateY(8px)}to{transform:translateY(-10px)}}"),
    "puff": (".puff{animation:puff 3s ease-in-out infinite}", "@keyframes puff{0%{opacity:0;transform:translateY(12px)}50%{opacity:1}100%{opacity:0;transform:translateY(-14px)}}"),
    "beat": (".beat{transform-origin:100px 100px;animation:beat 1.6s ease-in-out infinite}", "@keyframes beat{50%{transform:scale(1.08)}}"),
    "draw": (".draw{stroke-dasharray:600;animation:draw 5s ease-in-out infinite alternate}", "@keyframes draw{from{stroke-dashoffset:600}to{stroke-dashoffset:0}}"),
}
