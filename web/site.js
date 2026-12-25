"use strict";
/* Turns a website plan (the lines Infi writes) into real pages. Used by the Code page and by shared links.
   Every word from the plan goes through esc(), so a plan can never add code to a page. */
const Site = (() => {
  const HUES = { orange: "#ff5a2b", red: "#e5322d", pink: "#ff5fa2", purple: "#8b5cf6", blue: "#3b74ff", sky: "#4cb8f5", teal: "#14a89d", green: "#2f9e5b",
    lime: "#c2f03c", yellow: "#ffc928", gold: "#d9a441", cream: "#efdcb8", brown: "#a4673a", white: "#f4f4f1" };
  const FONTS = { shoulders: ["Big Shoulders Display", 900], archivo: ["Archivo", 800], gloock: ["Gloock", 400], bricolage: ["Bricolage Grotesque", 800], young: ["Young Serif", 400], figtree: ["Figtree", "400 600"] };
  const PEOPLE = /team|dentist|doctor|teacher|coach|trainer|lawyer|agent|stylist|therapist|vet|carer|who we|people|staff|crew/i;
  const STORY = /about|story|studio|the place|the space|craft|kitchen|workshop|farm|shop|how we|company|history/i;
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
  const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "page";

  // ---- colour
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const hex = (c) => "#" + c.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
  const mix = (a, b, t) => hex(rgb(a).map((v, i) => v + (rgb(b)[i] - v) * t));
  const light = (h) => { const [r, g, b] = rgb(h).map((v) => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const contrast = (a, b) => { const [x, y] = [light(a), light(b)].sort((m, n) => n - m); return (x + .05) / (y + .05); };
  const toward = (c, bg, need) => { let out = c; const end = light(bg) > .3 ? "#000000" : "#ffffff"; for (let t = 0; t <= 1 && contrast(out, bg) < need; t += .06) out = mix(c, end, t); return out; };
  function colours(plan) {
    const [mode, feeling, name] = plan.look.split(" ");
    const hot = HUES[name] || HUES.orange, dark = mode !== "light";
    const bg = dark ? mix("#0b0b0c", hot, .035) : name === "white" ? "#ffffff" : mix("#ffffff", hot, feeling === "playful" ? .16 : .07);
    const ink = dark ? mix("#f5f3ef", hot, .04) : mix("#121214", hot, .1);
    const on = contrast("#111113", hot) >= 4.5 ? mix("#0c0c0d", hot, .06) : "#ffffff";
    const fill = contrast(on, hot) >= 4.5 ? hot : toward(hot, on, 4.5);
    return { dark, bg, ink, hot: fill, on, word: toward(hot, bg, 3.2), soft: mix(bg, ink, .68), line: mix(bg, ink, .2), panel: mix(bg, ink, dark ? .075 : .055), deep: mix(bg, hot, dark ? .3 : .28) };
  }

  // ---- reading the plan
  const GROUP = { offer: "offers", step: "steps" };
  function parse(text) {
    const plan = { name: "none", kind: "business", place: "none", scene: "type", look: "dark cinematic orange", headline: "Good to see you", line: "", close: "Come and say hello", button: "Get in touch", pages: "Home", offers: [], steps: [] };
    for (const row of String(text).split("\n")) {
      const at = row.indexOf(":"), key = row.slice(0, at).trim(), value = row.slice(at + 1).trim();
      if (at < 1 || !value) continue;
      if (GROUP[key]) { const cut = value.indexOf(":"); plan[GROUP[key]].push(cut < 0 ? [value, ""] : [value.slice(0, cut).trim(), value.slice(cut + 1).trim()]); }
      else if (key in plan && typeof plan[key] === "string") plan[key] = value;
    }
    plan.pages = plan.pages.split(",").map((p) => p.trim()).filter(Boolean);
    return plan;
  }
  const kindOf = (page, i) => i === 0 ? "home" : /contact|visit us|find us|book/i.test(page) ? "contact" : /price/i.test(page) ? "prices" : /gallery|photos/i.test(page) ? "gallery" : /question|faq/i.test(page) ? "questions" : /review/i.test(page) ? "reviews" : PEOPLE.test(page) ? "people" : STORY.test(page) ? "story" : "offers";

  // ---- pieces
  const words = (text) => text.split(/\s+/).map((w, i) => `<span class="w"><span style="--i:${i}">${esc(w)}</span></span>`).join(" ");
  const fit = (text) => { const n = text.length, longest = Math.max(...text.split(/\s+/).map((w) => w.length)); return Math.min(1, 15 / n + .2, 10.5 / longest); };
  const big = (tag, text, cls = "") => `<${tag} class="big ${cls}" style="--fit:${fit(text).toFixed(2)}">${words(text)}</${tag}>`;
  const empty = (label) => `<span class="todo">${esc(label)}</span>`;

  function build(text, { motion, details = {}, only } = {}) {
    const plan = parse(text), c = colours(plan), feeling = plan.look.split(" ")[1];
    const pace = (motion || (feeling === "calm" ? "Calm" : feeling === "cinematic" ? "Cinematic" : "Lively")).toLowerCase();
    const named = plan.name !== "none", name = named ? plan.name : "Your name", placed = plan.place !== "none";
    const pages = (only ? plan.pages.slice(0, 1) : plan.pages).map((title, i) => ({ title, kind: kindOf(title, i), file: i ? slug(title) + ".html" : "index.html" }));
    const contact = pages.find((p) => p.kind === "contact"), first = pages.find((p) => p.kind === "offers");
    const goal = contact ? contact.file : "#close";
    const scene = (extra = "", which = plan.scene, seed = 1) => `<canvas class="scene ${extra}" data-scene="${esc(which)}" data-seed="${seed}" data-word="${esc(name)}" data-words="${esc(plan.offers.map((o) => o[0]).join("|"))}" aria-hidden="true"></canvas>`;
    const button = (label = plan.button, to = goal) => `<a class="btn" href="${to}">${esc(label)}</a>`;
    const nav = (at) => `<header class="top"><a class="brand" href="index.html">${esc(name)}</a>${pages.length > 1 ? `<button class="menu" aria-expanded="false" aria-controls="nav">Menu</button><nav id="nav">${pages.slice(1).map((p) => `<a href="${p.file}"${p === at ? ' aria-current="page"' : ""}>${esc(p.title)}</a>`).join("")}</nav>` : `<nav class="stay">${button()}</nav>`}</header>`;
    const line = plan.line || `${plan.kind}${placed ? " in " + plan.place : ""}`;

    const offersFor = { cinematic: () => `<section class="slide" data-part="What we do" style="--n:${plan.offers.length}"><div class="stick"><div class="row" data-slide>${plan.offers.map(([t, s], i) => `<article class="card c${i % 3}">${scene("in", plan.scene, i + 2)}<div>${big("h2", t)}<p>${esc(s)}</p></div></article>`).join("")}</div></div></section>`,
      editorial: () => `<section class="table" data-part="What we do">${plan.offers.map(([t, s]) => `<article data-rise><h2 class="mid">${esc(t)}</h2><p>${esc(s)}</p></article>`).join("")}</section>`,
      playful: () => `<section class="stack" data-part="What we do">${plan.offers.map(([t, s], i) => `<article class="c${i % 3}" style="--i:${i}"><div>${big("h2", t)}<p>${esc(s)}</p></div>${scene("in", plan.scene, i + 2)}</article>`).join("")}</section>`,
      calm: () => `<section class="drift" data-part="What we do">${plan.offers.map(([t, s], i) => `<article class="${i % 2 ? "flip" : ""}">${scene("in", plan.scene, i + 2)}<div data-rise><h2 class="mid">${esc(t)}</h2><p>${esc(s)}</p></div></article>`).join("")}</section>` };
    const steps = () => plan.steps.length ? `<section class="steps" data-part="How it goes"><div class="track" aria-hidden="true"><i data-fill></i></div><ol>${plan.steps.map(([t, s]) => `<li data-rise><h3>${esc(t)}</h3><p>${esc(s)}</p></li>`).join("")}</ol></section>` : "";
    const close = (at) => `<section class="close" id="close" data-part="Last word">${big("h2", plan.close)}<div class="ways">${contact && at !== contact ? button() : ways()}</div></section>`;
    const ways = () => [details.phone && `<a class="btn" href="tel:${esc(details.phone.replace(/[^+\d]/g, ""))}">${esc(details.phone)}</a>`, details.email && `<a class="btn" href="mailto:${esc(details.email)}">${esc(details.email)}</a>`].filter(Boolean).join("") || empty("Add your phone or email");
    const facts = () => `<dl>${[["Address", details.address], ["Phone", details.phone], ["Email", details.email], ["Open", details.hours]].map(([k, v]) => `<div><dt>${k}</dt><dd>${v ? k === "Phone" ? `<a href="tel:${esc(v.replace(/[^+\d]/g, ""))}">${esc(v)}</a>` : k === "Email" ? `<a href="mailto:${esc(v)}">${esc(v)}</a>` : esc(v) : empty("Add your " + (k === "Open" ? "opening hours" : k.toLowerCase()))}</dd></div>`).join("")}</dl>`;
    const foot = () => `<footer><span>${esc(name)}${placed ? ", " + esc(plan.place) : ""}</span>${pages.length > 1 ? `<nav aria-label="Footer">${pages.map((p) => `<a href="${p.file}">${esc(p.title)}</a>`).join("")}</nav>` : ""}</footer>`;
    const head = (p, title, sub) => `<section class="head ${p.kind === "offers" ? "" : "plain"}" data-part="Opening">${p.kind === "offers" ? scene("", plan.scene, 9) : ""}<div>${big("h1", title)}${sub ? `<p class="lead">${esc(sub)}</p>` : ""}</div></section>`;

    const body = { home: () => `<section class="hero" data-part="Opening">${scene()}<div class="say">${big("h1", plan.headline)}<p class="lead">${esc(line)}</p><div class="ways">${button()}${first ? `<a class="more" href="${first.file}">${esc(first.title)}</a>` : ""}</div></div></section>${offersFor[feeling] ? offersFor[feeling]() : offersFor.editorial()}${steps()}${close()}`,
      offers: (p) => head(p, p.title, line) + `<section class="long" data-part="${esc(p.title)}">${plan.offers.map(([t, s], i) => `<article class="${i % 2 ? "alt" : ""}"><div data-rise>${big("h2", t)}<p>${esc(s)}</p></div>${scene("in", plan.scene, i + 5)}</article>`).join("")}</section>` + steps() + close(p),
      people: (p) => head(p, p.title) + `<section class="folk" data-part="${esc(p.title)}">${[1, 2, 3].map((i) => `<article data-rise style="--i:${i}"><div class="photo c${i % 3}">${empty("Photo")}</div><h2 class="mid">${empty("Name")}</h2><p>${empty("What they do")}</p></article>`).join("")}</section>` + close(p),
      story: (p) => head(p, p.title, line) + `<section class="tale" data-part="${esc(p.title)}">${scene("in", plan.scene, 7)}<div data-rise><p class="lead">${empty("Write two or three sentences about how it started")}</p></div></section>` + steps() + close(p),
      prices: (p) => head(p, p.title) + `<section class="table" data-part="Prices">${plan.offers.map(([t, s]) => `<article data-rise><h2 class="mid">${esc(t)}</h2><p>${esc(s)}<br>${empty("Add the price")}</p></article>`).join("")}</section>` + close(p),
      gallery: (p) => head(p, p.title) + `<section class="wall" data-part="Gallery">${[0, 1, 2, 3, 4].map((i) => `<div class="photo c${i % 3}" data-rise>${empty("Your photo")}</div>`).join("")}</section>` + close(p),
      questions: (p) => head(p, p.title) + `<section class="table" data-part="Questions">${[1, 2, 3].map(() => `<article data-rise><h2 class="mid">${empty("A question people ask")}</h2><p>${empty("Your answer")}</p></article>`).join("")}</section>` + close(p),
      reviews: (p) => head(p, p.title) + `<section class="table" data-part="Reviews">${[1, 2, 3].map(() => `<article data-rise><h2 class="mid">${empty("Name of the customer")}</h2><p>${empty("Something a real customer said")}</p></article>`).join("")}</section>` + close(p),
      contact: (p) => `<section class="reach" data-part="${esc(p.title)}"><div>${big("h1", plan.close)}${facts()}</div><form data-mail="${esc(details.email || "")}"><label>Your name<input name="name" autocomplete="name" required></label><label>Phone or email<input name="reach" required></label><label>What do you need?<textarea name="text" rows="3"></textarea></label><button class="btn">${esc(plan.button)}</button><p role="status">${details.email ? "" : empty("Add your email so this form can reach you")}</p></form></section>` };

    return { plan, name, pace, theme: { bg: c.bg, ink: c.ink, hot: c.hot, deep: c.deep, panel: c.panel, dark: c.dark }, css: style(c, feeling, plan.scene),
      pages: pages.map((p) => ({ title: p.title, file: p.file, body: nav(p) + `<main class="${feeling} ${p.kind}">` + body[p.kind](p) + "</main>" + foot(),
        head: p.kind === "home" ? `${name}${placed ? ", " + plan.place : ""}` : `${p.title} | ${name}`, about: line })) };
  }

  // ---- one style sheet, four feelings
  function style(c, feeling, scene) {
    const face = feeling === "cinematic" ? "shoulders" : feeling === "playful" ? "bricolage" : feeling === "calm" ? "young" : ["orbit", "blocks", "type"].includes(scene) ? "archivo" : "gloock";
    const caps = face === "shoulders", tight = { shoulders: "-.012em", archivo: "-.035em", gloock: "-.02em", bricolage: "-.04em", young: "-.025em" }[face];
    const size = { shoulders: "clamp(64px,17.5vw,31vh)", archivo: "clamp(44px,9.6vw,20vh)", gloock: "clamp(52px,11vw,24vh)", bricolage: "clamp(54px,12vw,25vh)", young: "clamp(46px,9vw,20vh)" }[face];
    const font = (key) => `@font-face{font-family:"${FONTS[key][0]}";src:url(fonts/${key}.woff2) format("woff2");font-weight:${FONTS[key][1]};font-display:swap${key === "archivo" ? ";font-stretch:125%" : ""}}`;
    return `${font(face)}\n${font("figtree")}
:root{--bg:${c.bg};--ink:${c.ink};--hot:${c.hot};--on:${c.on};--word:${c.word};--soft:${c.soft};--line:${c.line};--panel:${c.panel};--deep:${c.deep};--pad:clamp(20px,5vw,84px);--size:${size};--round:${feeling === "playful" ? "28px" : feeling === "calm" ? "20px" : "2px"}}
*{box-sizing:border-box}html{background:var(--bg);-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 18px/1.55 Figtree,system-ui,sans-serif;overflow-x:clip}
h1,h2,h3,p,ol,dl,dd{margin:0;padding:0}ol{list-style:none}a{color:inherit}canvas{display:block}
::selection{background:var(--hot);color:var(--on)}
a:focus-visible,button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid currentColor;outline-offset:4px}
.big{font-family:"${FONTS[face][0]}",serif;font-weight:${FONTS[face][1]};font-size:calc(var(--size)*var(--fit,1));line-height:${caps ? ".86" : ".98"};letter-spacing:${tight};text-wrap:balance;overflow-wrap:break-word${caps ? ";text-transform:uppercase" : ""}${face === "archivo" ? ";font-stretch:125%" : ""}}
.mid{font-family:"${FONTS[face][0]}",serif;font-weight:${FONTS[face][1]};font-size:clamp(30px,4.6vw,64px);line-height:1.04;letter-spacing:${tight};text-wrap:balance${caps ? ";text-transform:uppercase" : ""}}
.w{display:inline-block;overflow:clip;overflow-clip-margin:.02em;padding:.08em .04em .16em 0;margin:-.08em 0 -.16em}.w>span{display:inline-block}
.go .w>span{animation:up 1s cubic-bezier(.16,1,.3,1) both;animation-delay:calc(var(--i)*70ms + 80ms)}@keyframes up{from{transform:translateY(112%)}}
.lead{font-size:clamp(18px,1.55vw,23px);max-width:34em;text-wrap:pretty}
.btn{display:inline-flex;align-items:center;min-height:54px;padding:0 28px;border:0;border-radius:${feeling === "playful" || feeling === "calm" ? "99px" : "2px"};background:var(--hot);color:var(--on);font:600 17px/1.2 Figtree,sans-serif;text-decoration:none;cursor:pointer;transition:transform .25s cubic-bezier(.16,1,.3,1)}.btn:hover{transform:translateY(-3px)}.btn:active{transform:none}
.more{display:inline-flex;align-items:center;min-height:54px;text-underline-offset:6px;text-decoration-thickness:2px}
.ways{display:flex;flex-wrap:wrap;gap:14px 26px;align-items:center}
.todo{display:inline-block;padding:2px 10px;border:1.5px dashed currentColor;border-radius:6px;font:500 15px/1.5 Figtree,sans-serif;letter-spacing:0;text-transform:none;opacity:.86}
.top{position:absolute;z-index:5;inset:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:24px;min-height:84px;padding:0 var(--pad)}
.brand{font-family:"${FONTS[face][0]}",serif;font-weight:${FONTS[face][1]};font-size:${caps ? 30 : 24}px;letter-spacing:${tight};text-decoration:none${caps ? ";text-transform:uppercase" : ""}}
.top nav{display:flex;gap:30px}.top nav a:not(.btn){display:flex;align-items:center;min-height:44px;font-weight:500;text-decoration:none}.top nav a:not(.btn):hover,.top nav [aria-current]{text-decoration:underline!important;text-underline-offset:7px;text-decoration-thickness:2px}
.menu{display:none;min-height:44px;padding:0 4px;border:0;background:none;color:inherit;font:600 17px Figtree,sans-serif}
.scene{position:absolute;inset:0;width:100%;height:100%}
.hero{position:relative;min-height:100vh;min-height:100svh;display:flex;overflow:clip}.hero .say{position:relative;z-index:1;display:grid;gap:26px;width:100%;padding:110px var(--pad) 6vh}
.cinematic .hero .say{align-content:end}.cinematic .hero h1 .w:last-child{color:var(--word)}
.cinematic .hero::after{content:"";position:absolute;inset:35% 0 0;background:linear-gradient(transparent,color-mix(in srgb,var(--bg) 78%,transparent));pointer-events:none}
.editorial .hero .say{align-content:center;width:62%;padding-right:0}.editorial .hero{background:linear-gradient(90deg,transparent 56%,var(--deep) 56%)}.editorial .hero .scene{inset:84px 0 0 auto;width:44%;height:calc(100% - 84px)}
.playful .hero .say{align-content:start;padding-top:max(110px,17vh);justify-items:center;text-align:center}.playful .hero .ways{justify-content:center}
.calm .hero .say{align-content:start;padding-top:22vh;max-width:920px}
section{position:relative}
.slide{height:calc(100vh*var(--n))}.slide .stick{position:sticky;top:0;height:100vh;overflow:clip}.slide .row{display:flex;height:100%;width:calc(100%*var(--n));will-change:transform}
.card{position:relative;flex:1;display:flex;align-items:flex-end;padding:0 var(--pad) 9vh;overflow:clip}.card>div,.stack article>div,.long article>div{position:relative;z-index:1}.card .scene{left:34%;width:66%;opacity:.9}.card p,.stack p,.long p{margin-top:18px;font-size:clamp(18px,1.7vw,25px);max-width:26em}
.card .big{--size:clamp(54px,13vw,24vh)}
.c0{background:var(--panel)}.c1{background:var(--hot);color:var(--on)}.c2{background:var(--deep)}
.table{padding:14vh var(--pad)}.table article{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:24px 6vw;align-items:baseline;padding:34px 0;border-top:1px solid var(--line)}.table article:last-child{border-bottom:1px solid var(--line)}.table p{font-size:20px;color:var(--soft)}.table h2{transition:transform .5s cubic-bezier(.16,1,.3,1)}.table article:hover h2{transform:translateX(18px);color:var(--word)}
.stack{padding:8vh var(--pad) 16vh;display:grid;gap:8vh}.stack article{position:sticky;top:calc(6vh + var(--i)*18px);min-height:72vh;display:flex;align-items:flex-end;padding:clamp(24px,4vw,60px);border-radius:var(--round);overflow:clip}.stack article{align-items:flex-start!important}.stack .big{--size:clamp(46px,9vw,18vh)}
.drift{display:grid;gap:18vh;padding:16vh var(--pad)}.drift article{display:grid;grid-template-columns:1.2fr 1fr;gap:7vw;align-items:center}.drift .scene{position:relative;inset:auto;height:min(64vh,540px);border-radius:var(--round);background:var(--panel)}.drift .flip>div{order:-1}.drift p{margin-top:16px;font-size:21px;color:var(--soft)}
.steps{padding:16vh var(--pad)}.track{height:4px;background:var(--line);margin-bottom:44px}.track i{display:block;height:100%;background:var(--word);transform-origin:left;transform:scaleX(var(--done,1))}.steps ol{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:40px 6vw}.steps h3{font-size:26px;font-weight:600;line-height:1.2;letter-spacing:-.01em}.steps p{margin-top:8px;color:var(--soft);font-size:19px;max-width:24em}
.close{min-height:86vh;display:flex;flex-direction:column;justify-content:center;gap:44px;padding:12vh var(--pad);background:var(--hot);color:var(--on)}.close .btn{background:var(--on);color:var(--hot)}.close .btn:nth-child(n){${contrast(c.on, c.hot) < 4.5 ? "color:var(--ink)" : ""}}
.head{min-height:74vh;display:flex;align-items:flex-end;padding:130px var(--pad) 8vh;overflow:clip}.head>div{position:relative;z-index:1;display:grid;gap:22px}.head.plain{min-height:0;padding-top:170px}.playful .head{align-items:flex-start}
.long article{position:relative;min-height:84vh;display:flex;align-items:center;padding:10vh var(--pad);overflow:clip}.long .alt{background:var(--panel)}.long .big{--size:clamp(48px,10vw,20vh)}.long .scene{left:46%;width:54%}.long article>div{max-width:58%}
.folk{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:3vw;padding:4vh var(--pad) 18vh}.folk article{margin-top:calc((var(--i) - 1)*6vw)}.photo{aspect-ratio:3/4;display:grid;place-items:center;border-radius:var(--round)}.folk .mid{margin-top:20px;font-size:28px}.folk p{margin-top:8px}
.wall{columns:3;column-gap:2vw;padding:4vh var(--pad) 16vh}.wall .photo{break-inside:avoid;margin-bottom:2vw}.wall .photo:nth-child(even){aspect-ratio:1}
.tale{min-height:80vh;display:grid;align-items:center;padding:12vh var(--pad);overflow:clip}.tale .scene{left:50%;width:50%}.tale>div{position:relative;max-width:44%}
.reach{min-height:100vh;display:grid;grid-template-columns:1.25fr 1fr;gap:8vw;padding:150px var(--pad) 90px;background:var(--hot);color:var(--on)}.reach .big{--size:clamp(50px,8.6vw,19vh)}.reach dl{display:grid;gap:14px;margin-top:44px}.reach dl div{display:grid;grid-template-columns:96px 1fr;gap:12px}.reach dt{font-weight:600}.reach form{display:grid;gap:26px;align-content:start}.reach label{display:grid;gap:4px;font-weight:600}.reach input,.reach textarea{width:100%;min-height:52px;padding:8px 0;border:0;border-bottom:3px solid;border-radius:0;background:none;color:inherit;font:400 20px/1.5 Figtree,sans-serif;resize:vertical}.reach .btn{justify-content:center;background:var(--on);color:var(--hot)}
.contact~footer,.reach+footer{border:0}footer{display:flex;flex-wrap:wrap;justify-content:space-between;gap:14px 40px;padding:34px var(--pad);font-size:16px}footer nav{display:flex;flex-wrap:wrap;gap:6px 26px}footer a{min-height:44px;display:inline-flex;align-items:center;text-underline-offset:5px}
.js [data-rise]{opacity:0;transform:translateY(46px);transition:opacity .8s,transform 1s cubic-bezier(.16,1,.3,1)}.js [data-rise].in{opacity:1;transform:none}
@media (max-width:760px){body{font-size:17px}.top{min-height:70px}.menu{display:block}.top nav:not(.stay){position:absolute;inset:0 0 auto;z-index:-1;display:none;flex-direction:column;gap:4px;padding:76px var(--pad) 26px;background:var(--bg);color:var(--ink);font-size:24px}.open nav{display:flex!important}.open .brand,.open .menu{color:var(--ink)}
 .editorial .hero{flex-direction:column;background:linear-gradient(transparent 60%,var(--deep) 60%)}.editorial .hero .say{width:100%;padding:100px var(--pad) 34px;flex:none}.editorial .hero .scene{position:relative;inset:auto;height:auto;background:var(--deep);width:100%;flex:1;min-height:38vh;order:2}.cinematic .hero .say{padding-bottom:11vh}.calm .hero .say,.playful .hero .say{padding-top:14vh}.hero .say{gap:20px}
 .big{--size:${{ shoulders: "min(27vw,17vh)", archivo: "14.5vw", gloock: "17.5vw", bricolage: "17vw", young: "15vw" }[face]}!important}
 .card .scene,.long .scene{left:0;width:100%;opacity:.45}.long article>div,.tale>div{max-width:none}.tale .scene{left:0;width:100%;opacity:.35}.table article,.drift article,.reach{grid-template-columns:minmax(0,1fr)}.drift .flip>div{order:0}.drift .scene{height:46vh}.drift article{gap:28px}.folk{grid-template-columns:1fr 1fr;gap:20px}.folk article{margin-top:0}.wall{columns:2}.stack article{min-height:60vh}.close{min-height:70vh}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.js [data-rise]{opacity:1;transform:none}.slide{height:auto}.slide .stick{position:static;height:auto}.slide .row{flex-direction:column;width:100%;transform:none!important}.card{min-height:80vh}}
`;
  }

  /** The finished website as ordinary files that work anywhere. */
  function files(text, options, motionCode) {
    const site = build(text, options), out = {};
    for (const p of site.pages) {
      out[p.file] = `<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>${esc(p.head)}</title>\n<meta name="description" content="${esc(p.about)}">\n<meta name="theme-color" content="${site.theme.bg}">\n<link rel="stylesheet" href="style.css">\n</head>\n<body data-pace="${site.pace}">\n${p.body.replace(/(<\/?(?:section|main|header|footer|article|form|ol)\b[^>]*>)/g, "\n$1\n").replace(/\n{2,}/g, "\n").trim()}\n<script src="motion.js"></script>\n</body>\n</html>\n`;
    }
    out["style.css"] = site.css;
    out["motion.js"] = motionCode;
    return out;
  }
  const fontsUsed = (css) => [...css.matchAll(/fonts\/(\w+)\.woff2/g)].map((m) => m[1]);
  return { parse, build, files, fontsUsed, HUES, colours };
})();
if (typeof module !== "undefined") module.exports = Site;
