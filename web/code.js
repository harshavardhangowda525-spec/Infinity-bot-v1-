"use strict";
/* The Code page. Infi writes websites as code, line by line. Sites are kept in this browser.
   Sites made before that have a plan instead of code, and site.js draws those. */
const SHARE = "https://infinity-sites-infi.vercel.app/";  // shows a website whose plan is in the link
const $ = (id) => document.getElementById(id);
const small = matchMedia("(max-width: 860px)");
const ICONS = {
  add: "M9 3v12M3 9h12", fix: "M11.5 3a3.8 3.8 0 0 0-3.6 5L3 12.9 5.1 15 10 10.1a3.8 3.8 0 0 0 5-4.6L12.6 7.9 10.1 5.4 12.5 3Z", back: "M10.5 4L5.5 9l5 5", up: "M9 15V3M4 8l5-5 5 5",
  stop: "M5.5 5.5h7v7h-7z", close: "M4.5 4.5l9 9M13.5 4.5l-9 9", menu: "M2 5.5h14M2 12.5h9", wide: "M2 3.5h14v9H2zM6 15.5h6", phone: "M5.5 2h7v14h-7zM8.5 13.5h1", link: "M7.5 10.5l3-3M8 5l1.6-1.6a3.2 3.2 0 0 1 4.6 4.6L12.6 9.6M10 13l-1.6 1.6a3.2 3.2 0 0 1-4.6-4.6L5.4 8.4",
  save: "M9 3v8M5.5 8L9 11.5 12.5 8M3.5 14.5h11", undo: "M3.5 6.5h7a4 4 0 0 1 0 8H7M6.5 3.5l-3 3 3 3", check: "M3.5 9.5l3.5 3.5 7.5-8", retry: "M14.5 9a5.5 5.5 0 1 1-1.7-4M15 2.5v3h-3", copy: "M6.5 6.5h8v8h-8zM11.5 6.5v-3h-8v8h3",
};
const FEELINGS = [["cinematic", "Big, slow, dramatic"], ["editorial", "Like a good magazine"], ["playful", "Bright and bouncy"], ["calm", "Soft, with room to breathe"]];
const EXAMPLES = ["A website for my bakery Crumb Yard in Pune. We make sourdough, cookies and birthday cakes. Warm and fun, in yellow.",
  "Build a dark website for Ember, a night cafe in Kochi. Filter coffee, breakfast and cakes. Use orange.", "Website for a small travel company called Far North. Trekking and family trips, calm, in sky blue.",
  "I'm a photographer in Goa and need a website for weddings, portraits and events. Elegant, black with gold."];
const SCENE_NAMES = { tunnel: "Rushing discs", ribbon: "Flowing silk", steam: "A stirred cup", shapes: "Falling shapes", pearls: "Floating pearls", landscape: "Hills and sun", blocks: "Growing city", type: "Moving words", orbit: "Cloud of points", petals: "Opening flower" };

function load(key, other) { try { return JSON.parse(localStorage.getItem(key)) ?? other; } catch { return other; } }
let sites = load("infinity-sites", []);
let site = null, view = "new", busy = null, sideOpen = !small.matches, tab = "preview", file = "index.html", frame = null, ready = false, parts = { parts: [], part: 0 };
let live = null;  // the code being written right now: { site, file, text }
let lobby = [], waiting = null;  // talk before there is a website, and what Infi just asked about
let linked = { vercel: false, github: false }, repos = null;  // whether the owner's own accounts are connected
let draft = { text: "", feeling: "", size: "website", repo: "", problem: "" }, report = null, picked = "index.html", phoneSize = false, wantsChat = true;
document.documentElement.dataset.theme = (() => { try { return localStorage.getItem("theme") || ""; } catch { return ""; } })() || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
function keep() { try { localStorage.setItem("infinity-sites", JSON.stringify(sites.slice(0, 40))); } catch { say("This browser's storage is full, so new changes aren't saved."); } }

function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (v !== undefined && v !== null && v !== false) k.startsWith("on") ? el[k] = v : k in el && k !== "list" && typeof v !== "string" ? el[k] = v : el.setAttribute(k, v);
  el.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return el;
}
function icon(name, size = 18) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  for (const [k, v] of Object.entries({ width: size, height: size, viewBox: "0 0 18 18", fill: "none", stroke: "currentColor", "stroke-width": 1.5, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" })) svg.setAttribute(k, v);
  path.setAttribute("d", ICONS[name]); svg.append(path); return svg;
}
const put = (el, ...children) => el.replaceChildren(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
let fading; function say(text) { $("toast").textContent = text; clearTimeout(fading); fading = setTimeout(() => $("toast").textContent = "", 5000); }
async function post(path, body, signal) {
  let answer;
  try { answer = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal }); }
  catch (e) { if (e.name === "AbortError") throw e; throw Object.assign(new Error("Can't reach Infinity. Check your internet connection."), { passing: true }); }
  if (!answer.ok) {
    const { error } = await answer.json().catch(() => ({}));  // ours is a sentence; the web host in front of the app sends other things
    throw Object.assign(new Error(typeof error === "string" ? error : answer.status === 401 || answer.status === 403 ? "This link has expired, so Infi can't be reached. Open the newest link." : "Something went wrong. Please try again."), { passing: answer.status === 409 || answer.status === 429 || answer.status >= 500 });
  }
  return answer;
}

// ---- what the person said, read by plain rules
function detailsIn(text) {
  const out = {}, email = text.match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/), phone = text.replace(email?.[0] || "\0", "").match(/\+?\d[\d ()-]{7,}\d/);
  const hours = text.match(/\b(?:mon|tue|wed|thu|fri|sat|sun|daily|every ?day|weekdays|weekends)[a-z]*\b[^.\n]*?\d{1,2}(?:[:.]\d\d)? ?(?:am|pm)?[^.\n]*?\d{1,2}(?:[:.]\d\d)? ?(?:am|pm)/i);
  const address = text.match(/\baddress(?: is|:| to| -)? +([^\n]+?)(?=\.(?:\s|$)|\n|$|,? and (?:my|our|the) )/i);
  if (email) out.email = email[0]; if (phone) out.phone = phone[0].trim(); if (hours) out.hours = hours[0].trim(); if (address) out.address = address[1].trim();
  return out;
}
const onlyDetails = (text, found) => !Object.values(found).reduce((t, v) => t.replace(v, ""), text).toLowerCase()
  .replace(/[^a-z ]/g, " ").split(/\s+/).filter((w) => w && !/^(my|our|the|is|are|and|a|to|it|its|we|re|s|open|opening|hours?|phone|number|no|email|mail|id|address|contact|add|put|use|please|change|with|on|in|from|here|details?|call|us|at|set|mobile|update|timings?)$/.test(w)).length;
const agrees = (t) => t.length < 90 && !/\b(but|except|change|make|instead|not|don't|dont|no)\b/i.test(t) && /\b(go ahead|build it|build the|build all|build everything|looks? (good|great|nice|amazing|perfect)|love (it|this)|like (it|this)|perfect|approved?|yes|yeah|yep|do it|ship it)\b/i.test(t);
const skipsDesign = (t) => /\b(skip|without|no need (?:of|for))\b[^.]*\bdesign\b|\bstraight ?away\b|\bjust build (?:it|the)\b/i.test(t);

// ---- asking Infi
/** Ordinary talk: answers the last message in the list, without touching any website. */
async function answer(list, show, more = {}) {
  const mine = busy = new AbortController(); mine.talking = true;
  const said = list.filter((m) => m.talk && !m.failed).slice(-7).map((m) => ({ role: m.role === "me" ? "user" : "assistant", text: m.text }));
  const out = { role: "infi", text: "", talk: true, ...more }; let docs = [];
  try { docs = JSON.parse(localStorage.getItem("docs") || "[]").filter((d) => d.kind !== "chat"); } catch { /* nothing remembered */ }
  draw();
  try {
    const reader = (await post("/api/reply", { messages: said, zone: Intl.DateTimeFormat().resolvedOptions().timeZone, docs }, mine.signal)).body.pipeThrough(new TextDecoderStream()).getReader();
    for (let rest = ""; ;) {
      const { done, value } = await reader.read(); if (done) break;
      const rows = (rest + value).split("\n"); rest = rows.pop();
      for (const row of rows.filter(Boolean)) {
        const event = JSON.parse(row);
        if (event.type === "error") throw new Error(event.text);
        if (event.type === "text") { if (!out.text) list.push(out); out.text += event.text; show(); }
      }
    }
    out.text = out.text.trim(); if (!out.text) throw new Error("I lost my words there. Please try again.");
  } catch (e) {
    if (!out.text) list.push(Object.assign(out, { text: e.name === "AbortError" ? "Stopped." : e.message, failed: true }));
  } finally { if (busy === mine) busy = null; }
}
/** The first box: design only when a website is asked for. Otherwise talk. */
async function begin(text) {
  if (busy) return;
  draft.text = "";
  const me = { role: "me", text, talk: true }, reply = (words, more) => { lobby.push(me, { role: "infi", text: words, talk: true, ...more }); draw(); };
  if (waiting && agrees(text) && !waiting.open) return create(waiting.text);
  if (waiting?.open && Intent.first(text) !== "site" && Intent.answers(text)) return create(`${waiting.text}. ${text}`);
  const kind = draft.feeling && Intent.first(text) === "offer" ? "site" : Intent.first(text);
  if (kind === "site") return create(text);
  if (kind === "ask") { waiting = { text, open: true }; return reply("Sure. What is the website for? Tell me the name, what you do or sell, and how it should feel."); }
  if (kind === "offer") { waiting = { text }; return reply("Do you want me to design a website for this?", { offer: text }); }
  lobby.push(me); const here = lobby; await answer(here, drawLobby); if (view === "new" && lobby === here) draw();
}
async function plan(body, onLine) {
  busy = new AbortController(); draw();
  let result = null;
  try {
    const reader = (await post("/api/plan", body, busy.signal)).body.pipeThrough(new TextDecoderStream()).getReader();
    for (let rest = ""; ;) {
      const { done, value } = await reader.read(); if (done) break;
      const rows = (rest + value).split("\n"); rest = rows.pop();
      for (const row of rows.filter(Boolean)) {
        const event = JSON.parse(row);
        if (event.type === "line") onLine?.(event.part, event.text);
        else if (event.type === "error") throw new Error(event.text);
        else if (event.type === "plan" || event.type === "say") result = event;
      }
    }
    if (!result) throw new Error("The connection dropped before the plan was finished. Please try again.");
  } finally { busy = null; }
  return result;
}
const note = (text, more = {}) => site.chat.push({ role: "infi", text, ...more });
function remember() { if (site.plan) site.past = [...(site.past || []), { plan: site.plan, details: site.details, motion: site.motion }].slice(-20); if (site.code) site.past = [...(site.past || []), { code: site.code, mains: { ...site.mains }, details: site.details }].slice(-8); }
function changed() { site.name = site.code ? nameIn(site.code) : Site.parse(site.plan).name; site.when = Date.now(); keep(); }

async function create(text, again) {
  if (busy) return;
  if (again) { site.stage = "planning"; }
  else {
    const size = /\b(just|only) (a|the|my) home ?page\b/i.test(text) ? "homepage" : draft.size;
    const extra = draft.feeling && `\nFeeling: ${draft.feeling}. Size: ${size === "website" ? "whole website" : "homepage"}.`;
    site = { id: Date.now(), brief: text + extra, size, details: detailsIn(text), stage: "planning", chat: [{ role: "me", text }], past: [], straight: skipsDesign(text) };
    sites.unshift(site); draft.text = ""; lobby = []; waiting = null;
  }
  view = "site"; tab = "preview"; file = "index.html"; wantsChat = true;
  const mine = site; if (again && mine.code) remember();
  if (small.matches) wantsChat = false;  // watch the code appear
  try {
    const got = await write(mine, { brief: mine.brief, again: !!again }, "index.html");
    mine.code = got; mine.mains = {}; delete mine.plan; mine.stage = "design";
    const others = Object.keys(Written.titles(got)).length;
    mine.chat.push(others && !mine.straight ? { role: "infi", text: `Here's your homepage. I wrote every line of it. Do you like it? Then I'll write the other ${others === 1 ? "page" : others + " pages"}.`, ask: true } : { role: "infi", text: `Here's your homepage. I wrote every line of it. ${missing(mine)}`, built: true });
    if (!others) mine.stage = "built";
    settle(mine);
  } catch (e) {
    mine.stage = mine.code || mine.plan ? (mine.stage === "planning" ? "design" : mine.stage) : "failed";
    mine.chat.push({ role: "infi", text: e.name === "AbortError" ? "Stopped." : e.message, retry: !mine.code && !mine.plan }); keep();
  }
  draw(); if (site === mine) paint();
  if (mine.straight && mine.stage === "design") return approve(mine);
}
/** Infi writes code: `file` shows up line by line. Gives back the finished code. */
async function write(mine, body, name) {
  const work = busy = new AbortController(); live = { site: mine, file: name, text: "", change: !!body.change }; let result = null, shown = "";
  await Written.ready().catch(() => { /* the page still works in plain letters */ });
  draw();
  try {
    let spare = 6, afresh = !body.change, again = body.again;
    for (let go = 0; !result && go < 20; go++) {  // a long page takes a few goes: each one carries on where the last one stopped
    const before = live.text.length;
    try {
    const reader = (await post("/api/write", { ...body, again, begun: live.text }, work.signal)).body.pipeThrough(new TextDecoderStream()).getReader();
    for (let rest = ""; ;) {
      const { done, value } = await reader.read().catch((e) => { throw e.name === "AbortError" ? e : Object.assign(new Error("The connection dropped before the code was finished. Please try again."), { passing: true }); }); if (done) break;
      const rows = (rest + value).split("\n"); rest = rows.pop();
      for (const row of rows.filter(Boolean)) {
        const event = JSON.parse(row);
        if (event.type === "say" && afresh) { afresh = false; again = !again; live.text = shown = ""; break; }  // it got lost: once more from the start, the other way
        if (event.type === "error" || event.type === "say") throw new Error(event.text);
        if (event.type === "code") result = event.text;
        if (event.type === "missed") mine.missed = event.text.split("\n");
        if (event.type === "text") live.text += event.text;
      }
      if (site !== mine || view !== "site") continue;
      drawLive();
      const part = live.change ? "" : Written.soFar(live.text); if (part !== shown) { shown = part; paint(true); }
    }
    if (!result && live.text.length === before && --spare < 0) break;
    } catch (e) {  // a dropped connection, or Infi still busy with the answer that was dropped: wait, then carry on
      if (!e.passing || (live.text.length === before && --spare < 0)) throw e;
      await new Promise((r) => setTimeout(r, 4000));
      if (work.signal.aborted) throw new DOMException("Stopped", "AbortError");
    }
    }
    if (!result) throw new Error("The connection dropped before the code was finished. Please try again.");
  } finally { if (busy === work) busy = null; live = null; }
  return result;
}
const nameIn = (code) => (code.match(/<nav>[\s\S]*?<b>([^<]*)<\/b>/)?.[1] || "My website").replace(/&amp;/g, "&");
function settle(mine) { const was = site; site = mine; changed(); site = was; }
function missing(mine) {
  const words = { phone: "phone number", email: "email", address: "address", hours: "opening hours" }, all = [mine.code, ...Object.values(mine.mains || {})].join("");
  const list = Written.gaps(Written.fill(all, mine.details)).map((k) => words[k]);
  return list.length ? `The dashed boxes are things only you know. Tell me your ${list.join(", ").replace(/, ([^,]*)$/, " and $1")} and I'll put them in.` : "Your contact details are in place.";
}
/** Writes the pages the homepage links to, one after the other. */
async function writePages(mine) {
  for (const [name, called] of Object.entries(Written.titles(mine.code))) {
    if (mine.mains[name]) continue;
    if (site === mine) file = name;
    try { mine.mains[name] = await write(mine, { brief: mine.brief, code: mine.code, page: called }, name); settle(mine); }
    catch (e) { mine.chat.push({ role: "infi", text: `${e.name === "AbortError" ? "Stopped" : e.message.replace(/\.$/, "")}. The ${called} page isn't written yet.`, more: true }); keep(); draw(); return paint(); }
  }
  mine.stage = "built"; const n = Object.keys(mine.mains).length + 1;
  if (site === mine) file = "index.html";
  mine.chat.push({ role: "infi", text: `All ${n} pages are written: Home, ${Object.values(Written.titles(mine.code)).join(", ")}. ${missing(mine)}`, built: true }); settle(mine); draw(); if (site === mine) paint();
}
const look = (p) => { const [mode, feeling, colour] = p.look.split(" "); return `${mode} and ${feeling}, in ${colour}, opening with ${SCENE_NAMES[p.scene]?.toLowerCase() || "moving words"}`; };
function gaps(p) {
  const d = site.details, missing = [p.name === "none" && "name", !d.phone && !d.email && "phone or email", !d.address && "address", !d.hours && "opening hours"].filter(Boolean);
  return missing.length ? `The dashed boxes are things only you know. Tell me your ${missing.join(", ").replace(/, ([^,]*)$/, " and $1")} and I'll fill them in.` : "Your contact details are in place.";
}
function approve(mine = site) {
  if (mine.code) { if (!busy) writePages(mine); return; }
  site.stage = "built"; const p = Site.parse(site.plan);
  note(`${p.pages.length === 1 ? "Your homepage is finished." : `All ${p.pages.length} pages are built: ${p.pages.join(", ")}.`} ${gaps(p)}`, { built: true });
  changed(); draw(); paint();
}
async function tell(text) {
  if (busy || !site) return;
  if (/\b(new|another|different|second) (?:web ?)?site\b/i.test(text) && Intent.first(text) === "site") return create(text);
  if (!agrees(text) && !Object.keys(detailsIn(text)).length && !Intent.change(text)) {
    const mine = site; mine.chat.push({ role: "me", text, talk: true });
    await answer(mine.chat, () => { if (site === mine) drawChat(); }, { ask: mine.stage === "design" });
    keep(); return draw();
  }
  site.chat.push({ role: "me", text });
  if (site.stage === "design" && agrees(text)) return approve();
  const found = detailsIn(text);
  if (Object.keys(found).length) {
    remember(); site.details = { ...site.details, ...found };
    if (onlyDetails(text, found)) { note(`Added your ${Object.keys(found).join(" and ")}. ${site.code ? missing(site) : gaps(Site.parse(site.plan))}`, { ask: site.code && site.stage === "design" }); changed(); draw(); return paint(true); }
  }
  const mine = site;
  if (mine.code) {
    try {
      delete mine.missed;
      const got = await write(mine, { brief: mine.brief, code: mine.code, change: text }, "index.html"), n = got.split("\n").filter((l) => !mine.code.split("\n").includes(l)).length;
      const was = site; site = mine; remember(); mine.code = got; site = was;
      mine.chat.push({ role: "infi", text: `Changed. I rewrote ${n === 1 ? "one line" : n + " lines"} of the code.${mine.missed ? ` I couldn't do this part: ${mine.missed.map((m) => `“${m}”`).join(", ")}. Try saying it another way.` : ""}`, ask: mine.stage === "design" }); settle(mine);
    } catch (e) { mine.chat.push({ role: "infi", text: e.name === "AbortError" ? "Stopped. Nothing changed." : e.message, ask: mine.stage === "design" }); keep(); }
    draw(); if (site === mine) paint(true); return;
  }
  if (Intent.change(text)) { note("I made this one before I could write code. I can write it again from scratch, line by line.", { rewrite: true }); keep(); return draw(); }
  try {
    const got = await plan({ brief: mine.brief, plan: mine.plan, change: text });
    const was = site; site = mine;
    if (got.type === "say") note(got.text);
    else {
      const old = Site.parse(mine.plan), now = Site.parse(got.text); remember(); mine.plan = got.text;
      if (now.pages.length > old.pages.length) mine.size = "website";
      note(difference(old, now), { ask: mine.stage === "design" });
    }
    changed(); site = was;
  } catch (e) { mine.chat.push({ role: "infi", text: e.name === "AbortError" ? "Stopped. Nothing changed." : e.message }); keep(); }
  draw(); if (site === mine) paint(true);
}
function difference(a, b) {
  const NAMES = { name: "name", place: "place", headline: "headline", line: "opening line", close: "last line", button: "button", scene: "motion scene" }, out = [];
  for (const [k, v] of Object.entries(NAMES)) if (a[k] !== b[k]) out.push(k === "scene" ? `the opening is now ${SCENE_NAMES[b.scene].toLowerCase()}` : `the ${v} now says “${b[k]}”`);
  if (a.look !== b.look) { const x = a.look.split(" "), y = b.look.split(" "); if (x[2] !== y[2]) out.push(`the colour is ${y[2]}`); if (x[1] !== y[1]) out.push(`it feels ${y[1]}`); if (x[0] !== y[0]) out.push(`the background is ${y[0]}`); }
  if (a.offers.join() !== b.offers.join()) out.push(`what you offer: ${b.offers.map((o) => o[0]).join(", ")}`); if (a.steps.join() !== b.steps.join()) out.push("new steps");
  if (a.pages.join() !== b.pages.join()) out.push(`pages: ${b.pages.join(", ")}`);
  const text = out.join("; "); return text ? `Changed. ${text[0].toUpperCase() + text.slice(1)}.` : "Changed.";
}
/** A change made by hand in the card, without asking the model. */
function setLine(key, value) {
  remember(); site.plan = site.plan.split("\n").map((l) => l.startsWith(key + ":") ? `${key}: ${value}` : l).join("\n"); changed(); draw(); paint(true);
}
function undo() { const last = site.past.pop(); if (!last) return; Object.assign(site, last); note("Went back one step."); changed(); draw(); paint(true); }

// ---- the preview
const options = () => ({ motion: site.motion, details: site.details, only: site.stage !== "built" });
const isCode = () => !!site && (!!site.code || !site.plan);
function paint(keepPlace) {
  if (frame && ready && tab === "preview" && isCode()) {
    const now = live?.site === site && !live.change ? live : null, part = now && Written.soFar(now.text);
    if (now && now.file === "index.html") { if (part) frame.contentWindow.postMessage({ html: Written.preview({ code: part, details: site.details }, "index.html"), keep: true }, "*"); }
    else if (site.code) frame.contentWindow.postMessage({ html: Written.preview(now ? { ...site, mains: { ...site.mains, [file]: part || "<main></main>" } } : site, file), keep: !!keepPlace }, "*");
    return;
  }
  const text = site?.plan || site?.growing; if (!frame || !ready || !text || tab !== "preview") return;
  frame.contentWindow.postMessage({ plan: text, options: options(), file, keep: !!keepPlace }, location.origin);
}
addEventListener("message", (e) => {
  if (!frame || e.source !== frame.contentWindow) return;
  if (isCode()) {  // the sealed preview only says that it's ready, or which link was pressed
    if (e.data.draft === "ready") { ready = true; paint(); }
    if (typeof e.data.to === "string" && !busy) { if (e.data.to === "index.html" || site.mains?.[e.data.to]) { file = e.data.to; paint(); drawBar(); } else say(Written.titles(site.code)[e.data.to] ? "That page isn't written yet." : "That link opens once the website is online."); }
    return;
  }
  if (e.origin !== location.origin) return;
  if (e.data.stage === "ready") { ready = true; paint(); }
  if (e.data.stage === "at") { parts = e.data; if (file !== e.data.file) { file = e.data.file; drawBar(); } drawStrip(); }
});
async function code() { return (await fetch("/motion.js")).text(); }
async function allFiles() { if (site.code) return Written.files(site); return Site.files(site.plan, options(), await code()); }

// ---- one zip, made here
function zip(files) {
  const enc = new TextEncoder(), table = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
  const parts = [], list = []; let at = 0;
  for (const [name, body] of Object.entries(files)) {
    const n = enc.encode(name), d = typeof body === "string" ? enc.encode(body) : body; let c = ~0; for (const b of d) c = table[(c ^ b) & 255] ^ (c >>> 8); c = ~c >>> 0;
    const head = (sig, more) => { const v = new DataView(new ArrayBuffer(more ? 46 : 30)); v.setUint32(0, sig, true); let o = 4; if (more) { v.setUint16(o, 20, true); o += 2; } v.setUint16(o, 20, true); v.setUint16(o + 2, 0x800, true); v.setUint16(o + 8, 0x21, true); v.setUint32(o + 10, c, true); v.setUint32(o + 14, d.length, true); v.setUint32(o + 18, d.length, true); v.setUint16(o + 22, n.length, true); if (more) v.setUint32(42, at, true); return new Uint8Array(v.buffer); };
    list.push(head(0x02014b50, true), n); parts.push(head(0x04034b50), n, d); at += 30 + n.length + d.length;
  }
  const size = list.reduce((s, x) => s + x.length, 0), end = new DataView(new ArrayBuffer(22)), count = Object.keys(files).length;
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, count, true); end.setUint16(10, count, true); end.setUint32(12, size, true); end.setUint32(16, at, true);
  return new Blob([...parts, ...list, end.buffer], { type: "application/zip" });
}
function give(blob, name) { const a = h("a", { href: URL.createObjectURL(blob), download: name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 20000); }
async function download() {
  try {
    const files = await allFiles();
    for (const f of site.code ? Written.fonts(site) : Site.fontsUsed(files["style.css"])) files[`fonts/${f}.woff2`] = new Uint8Array(await (await fetch(`/fonts/${f}.woff2`)).arrayBuffer());
    give(zip(files), (site.name === "none" ? "website" : site.name).toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".zip"); say("Downloaded. Unzip it and open index.html.");
  } catch { say("The download didn't work. Please try again."); }
}
async function shareLink() {
  const body = JSON.stringify({ plan: site.plan, motion: site.motion, details: site.details });
  const bytes = new Uint8Array(await new Response(new Blob([body]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer());
  return SHARE + "#" + btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
async function copy(text) { try { await navigator.clipboard.writeText(text); say("Copied"); } catch { say("Your browser didn't allow copying."); } }

// ---- drawing the page
function go(where, which) { if (busy && where !== "site") busy.abort(); view = where; site = which || null; tab = "preview"; file = "index.html"; phoneSize = false; wantsChat = true; if (small.matches) sideOpen = false; draw(); paint(); }
function drawSide() {
  const item = (label, ic, on, now) => h("button", { class: "item", onclick: on, "aria-current": now ? "page" : null }, icon(ic), h("span", {}, label));
  $("side").hidden = !sideOpen;
  put($("side"), h("div", { class: "brand" }, h("span", {}, "Infinity Code"), small.matches && h("button", { class: "icon", "aria-label": "Close menu", onclick: () => { sideOpen = false; drawSide(); } }, icon("close"))),
    item("New website", "add", () => { if (view === "new" && busy) busy.abort(); lobby = []; waiting = null; go("new"); }, view === "new"), item("Fix a website", "fix", () => go("fix"), view === "fix"),
    h("div", { class: "label" }, "Your websites"),
    h("div", { id: "recent" }, sites.length ? sites.map((s) => h("div", { class: "recent" }, h("button", { onclick: () => go("site", s), "aria-current": s === site ? "page" : null }, title(s)),
      h("button", { class: "icon", "aria-label": `Delete ${title(s)}`, onclick: () => { if (!confirm(`Delete ${title(s)}? You can't get it back.`)) return; sites = sites.filter((x) => x !== s); keep(); s === site ? go("new") : draw(); } }, icon("close", 14)))) : h("p", { class: "soft small none" }, "The sites you make are kept in this browser.")),
    h("a", { class: "item", href: "/" }, icon("back"), h("span", {}, "Back to chat")));
}
const title = (s) => s.name && s.name !== "none" ? s.name : s.code ? "My website" : s.plan ? `My ${Site.parse(s.plan).kind}` : s.chat[0].text.slice(0, 40);
function micFor(box) { const b = h("button", { class: "icon mic" }); Mic.attach(b, box, say); return b; }
function grow(box) { box.style.height = "auto"; box.style.height = Math.min(box.scrollHeight, 220) + "px"; }
function field(props, value, onText, onSend) {
  const box = h("textarea", { ...props, oninput: () => { onText(box.value); grow(box); }, onkeydown: (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); onSend(); } } }); box.value = value; return box;
}
function drawNew() {
  const start = () => { const text = draft.text.trim(); text ? begin(text) : box.focus(); };
  const box = field({ rows: 3, maxlength: 8000, "aria-label": "Message Infi", placeholder: lobby.length ? "Reply to Infi" : "Ask for a website, or just talk" }, draft.text, (v) => draft.text = v, start);
  const pick = (key, value, label) => h("button", { class: "chip", "aria-pressed": String(draft[key] === value), onclick: () => { draft[key] = value; draw(); } }, label);
  $("page").className = "start";
  put($("page"), h("div", { class: "inner" + (lobby.length ? " talking" : "") }, lobby.length ? h("div", { id: "lobby", "aria-live": "polite" }) : h("h2", {}, "What should we build?"),
    h("div", { class: "box" }, box, h("div", { class: "tools" }, h("div", { class: "seg", role: "group", "aria-label": "Size" }, pick("size", "website", "Whole website"), pick("size", "homepage", "Just the homepage")), h("span", { class: "gap" }), micFor(box), h("button", { id: "send", "aria-label": busy ? "Stop" : "Send", onclick: () => busy ? busy.abort() : start() }, icon(busy ? "stop" : "up")))),
    h("p", { class: "soft hint" }, "When you ask for a website, I write the homepage's code in front of you. I write the other pages once you like it. ", h("button", { class: "text", onclick: () => { draft.text = EXAMPLES[(EXAMPLES.indexOf(draft.text) + 1) % EXAMPLES.length]; draw(); } }, "Use an example")),
    !lobby.length && h("div", { class: "feels", role: "group", "aria-label": "Feeling" }, FEELINGS.map(([f, about]) => h("button", { class: `feel ${f}`, "aria-pressed": String(draft.feeling === f), onclick: () => { draft.feeling = draft.feeling === f ? "" : f; draw(); } }, h("b", {}, f[0].toUpperCase() + f.slice(1)), h("span", {}, about)))),
    !lobby.length && h("p", { class: "soft hint" }, draft.feeling ? "Tap it again to let Infi choose." : "Pick a feeling, or let Infi choose from your words.")));
  if (lobby.length) drawLobby();
  if (draft.text) grow(box); if (!small.matches) box.focus();
}
function drawLobby() {
  const box = $("lobby"); if (!box || view !== "new") return;
  put(box, lobby.map((m, i) => m.role === "me" ? h("div", { class: "me" }, m.text) : h("div", { class: "said" }, m.text,
    m.offer && i === lobby.length - 1 && !busy && h("div", { class: "row" }, h("button", { class: "solid", onclick: () => create(m.offer) }, "Yes, design it")))),
    busy && lobby.at(-1).role === "me" && h("div", { class: "wait", role: "status" }, h("span", { class: "pulse" }), "Thinking…"));
  $("page").scrollTop = $("page").scrollHeight;
}
function understood() {
  const text = site.plan || site.growing; if (!text) return null;
  const p = Site.parse(text), has = (k) => new RegExp(`^${k}: `, "m").test(text), [mode, feeling, colour] = p.look.split(" "), set = site.plan && !busy;
  const pick = (label, now, list, on) => h("label", {}, label, h("select", { onchange: (e) => on(e.target.value), disabled: !set }, list.map(([v, t]) => { const o = h("option", { value: v }, t); o.selected = v === now; return o; })));
  const cap = (t) => t[0].toUpperCase() + t.slice(1);
  return h("details", { class: "card-in", open: site.openCard !== false, ontoggle: (e) => { site.openCard = e.target.open; } }, h("summary", {}, "What I understood"),
    h("dl", {}, [["Name", "name", p.name === "none" ? "Not given yet" : p.name], ["What", "kind", p.kind], ["Where", "place", p.place === "none" ? "Not given yet" : p.place], ["Offers", "offer", p.offers.map((o) => o[0]).join(", ")], ["Pages", "pages", p.pages.join(", ")]].map(([k, key, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, has(key) ? v : "…")))),
    has("look") && h("div", { class: "hues", role: "group", "aria-label": "Colour" }, Object.entries(Site.HUES).map(([n, c]) => h("button", { style: `--c:${c}`, title: cap(n), "aria-label": cap(n), "aria-pressed": String(n === colour), disabled: !set, onclick: () => setLine("look", `${mode} ${feeling} ${n}`) }))),
    has("look") && h("div", { class: "picks" }, pick("Feeling", feeling, FEELINGS.map(([f]) => [f, cap(f)]), (v) => setLine("look", `${mode} ${v} ${colour}`)), pick("Background", mode, [["dark", "Dark"], ["light", "Light"]], (v) => setLine("look", `${v} ${feeling} ${colour}`)),
      pick("Scene", p.scene, Object.entries(SCENE_NAMES), (v) => setLine("scene", v)), pick("Motion", site.motion || "", [["", "As the feeling"], ["Calm", "Calm"], ["Lively", "Lively"], ["Cinematic", "Fast"]], (v) => { remember(); site.motion = v || undefined; changed(); draw(); paint(true); })));
}
function drawChat() {
  const talk = $("talk"); if (!talk) return;
  const last = site.chat.length - 1, rows = [];
  site.chat.forEach((m, i) => {
    if (m.role === "me") rows.push(h("div", { class: "me" }, m.text));
    else rows.push(h("div", { class: "said" }, m.text, i === last && !busy && h("div", { class: "row" },
      (m.ask || m.more) && h("button", { class: "solid", onclick: () => approve() }, m.more ? "Carry on" : site.code ? "Yes, write the other pages" : "Yes, build all pages"), m.ask && h("button", { class: "line", onclick: () => create("", true) }, "Try another idea"),
      m.built && h("button", { class: "solid", onclick: openLink }, site.code ? "Put online" : "Get link"), m.built && h("button", { class: "line", onclick: download }, "Download"), m.rewrite && h("button", { class: "solid", onclick: () => create(site.brief) }, "Write it in code"), m.retry && h("button", { class: "solid", onclick: () => create("", true) }, "Try again"))));
    if (i === 0) { const card = understood(); if (card) rows.push(card); }
  });
  if (busy && !(busy.talking && site.chat.at(-1).role === "infi")) rows.push(h("div", { class: "wait", role: "status" }, h("span", { class: "pulse" }), busy.talking ? "Thinking…" : live ? h("span", { id: "doing" }, doing()) : site.plan ? "Changing it…" : site.growing ? "Designing the homepage…" : "Reading your brief…"));
  const atEnd = talk.scrollHeight - talk.scrollTop - talk.clientHeight < 120; put(talk, ...rows); if (atEnd || busy) talk.scrollTop = talk.scrollHeight;
}
function drawSite() {
  const page = $("page"); page.className = "make" + (wantsChat ? "" : " looking");
  if (!$("stage") || page.dataset.site !== String(site.id) || page.dataset.kind !== String(isCode())) {
    page.dataset.site = site.id; ready = false; parts = { parts: [], part: 0 };
    let words = ""; const sendIt = () => { if (busy) return; const t = words.trim(); if (!t || !site.plan && !site.code) return; words = box.value = ""; grow(box); tell(t); };
    const box = field({ rows: 1, maxlength: 500, id: "change", "aria-label": "Ask for a change, or a question", placeholder: "Ask for a change" }, "", (v) => words = v, sendIt);
    page.dataset.kind = String(isCode());
    frame = h("iframe", { src: isCode() ? "/draft.html" : "/stage.html", sandbox: isCode() ? "allow-scripts" : null, title: "Website preview", id: "frame" });
    put(page, h("section", { id: "left" }, h("div", { id: "talk" }), h("div", { class: "box" }, box, h("div", { class: "tools" }, h("button", { class: "icon", id: "undo", "aria-label": "Undo the last change", title: "Undo the last change", onclick: undo }, icon("undo")), h("span", { class: "gap" }), micFor(box), h("button", { id: "send", onclick: () => busy ? busy.abort() : sendIt() })))),
      h("section", { id: "stage" }, h("div", { id: "bar" }), h("div", { id: "both" }, h("div", { id: "pen", hidden: true }, h("div", { id: "livename" }), h("pre", { tabindex: 0, "aria-label": "The code Infi is writing" })), h("div", { id: "view" }, frame)), h("div", { id: "code", hidden: true }), h("div", { id: "strip" })));
  }
  $("send").replaceChildren(icon(busy ? "stop" : "up")); $("send").setAttribute("aria-label", busy ? "Stop" : "Send"); $("undo").disabled = !site.past?.length || !!busy;
  drawChat(); drawBar(); drawStrip(); drawLive();
}
/** What Infi is writing at this moment, in plain words. */
function doing() {
  const t = live.text, name = live.file === "index.html" ? "homepage" : `${Written.titles(site.code || "")[live.file] || "next"} page`;
  if (live.change) return t ? "Changing the code…" : "Reading the code…";
  if (!t) return live.file === "index.html" ? "Reading your brief…" : `Getting ready to write the ${name}…`;
  if (!t.includes("</style>")) return `Writing the ${name}: colours, letters and layout…`;
  if (t.includes("<footer>")) return `Finishing the ${name}…`;
  const n = t.split("<section").length - 1; return `Writing the ${name}: ${n > 1 ? `part ${n}` : "the opening"}…`;
}
/** The code beside the preview, a line at a time as it is written. */
function drawLive() {
  const box = $("pen"); if (!box) return;
  const on = !!live && live.site === site; box.hidden = !on; $("both").classList.toggle("writing", on); if (!on) return;
  $("both").classList.toggle("only", live.file === "index.html" && !live.change && !Written.soFar(live.text));  // nothing to look at yet
  const pre = box.lastChild, lines = live.text.split("\n"), half = pre.lastChild;
  if (pre.live !== live) { pre.live = live; pre.follow = true; pre.replaceChildren(); pre.onwheel = pre.ontouchmove = () => setTimeout(() => { pre.follow = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 60; }, 80); }
  else if (half) half.remove();
  for (let i = pre.children.length; i < lines.length; i++) pre.append(Written.line(lines[i]));
  pre.lastChild.classList.add("now"); pre.querySelectorAll(".now").forEach((x) => x !== pre.lastChild && x.classList.remove("now"));
  $("livename").textContent = live.change ? "Changes" : live.file; if (pre.follow) pre.scrollTop = pre.scrollHeight;
  const say = doing(); if ($("doing") && $("doing").textContent !== say) $("doing").textContent = say;
}
function drawBar() {
  const bar = $("bar"); if (!bar) return;
  const written = site.code && !live, names = site.code ? Written.titles(site.code) : {};
  const built = site.code ? written : site.stage === "built", pages = site.code ? [{ file: "index.html", title: "Home" }, ...Object.keys(names).filter((f) => site.mains?.[f]).map((f) => ({ file: f, title: names[f] }))] : site.plan ? Site.build(site.plan, options()).pages : [], tabs = [["preview", "Preview"], ["code", "Code"]];
  put(bar, built ? h("div", { class: "seg", role: "group", "aria-label": "Show" }, tabs.map(([t, l]) => h("button", { class: "chip", "aria-pressed": String(tab === t), onclick: () => { tab = t; drawSite(); paint(); } }, l))) : h("span", { class: "soft stagename" }, live ? "Infi is writing" : site.stage === "design" ? "Design, not built yet" : ""),
    tab === "preview" && built && pages.length > 1 ? h("div", { class: "pages", role: "group", "aria-label": "Page" }, pages.map((p) => h("button", { class: "chip", "aria-pressed": String(p.file === file), onclick: () => { file = p.file; paint(); drawBar(); } }, p.title))) : h("span", { class: "gap" }),
    tab === "preview" && h("div", { class: "seg sizes", role: "group", "aria-label": "Screen" }, [["wide", false, "Computer"], ["phone", true, "Phone"]].map(([ic, v, l]) => h("button", { class: "chip", "aria-label": l, title: l, "aria-pressed": String(phoneSize === v), onclick: () => { phoneSize = v; drawBar(); } }, icon(ic)))),
    built && h("button", { class: "solid", onclick: openLink }, site.code ? "Put online" : "Get link"));
  $("view").className = phoneSize ? "phone" : ""; $("both").hidden = tab !== "preview"; $("code").hidden = tab !== "code"; $("view").classList.toggle("blank", !site.plan && !site.growing && !site.code);
  if (tab === "code") drawCode();
}
function drawStrip() {
  const strip = $("strip"); if (!strip) return; strip.hidden = tab !== "preview" || !site.plan || parts.parts.length < 2;
  put(strip, ...parts.parts.map((p, i) => h("button", { "aria-current": i === parts.part ? "true" : null, onclick: () => frame.contentWindow.postMessage({ part: i }, location.origin) }, p)));
}
async function drawCode() {
  const files = await allFiles(), names = Object.keys(files), box = $("code"); if (!box) return; if (!files[picked]) picked = names[0];
  put(box, h("div", { class: "files" }, names.map((n) => h("button", { "aria-pressed": String(n === picked), onclick: () => { picked = n; drawCode(); } }, n)), h("span", { class: "gap" }), h("button", { onclick: () => copy(files[picked]) }, icon("copy", 15), "Copy"), h("button", { onclick: download }, icon("save", 15), "Download all")), h("pre", { tabindex: 0 }, site.code ? files[picked].split("\n").map(Written.line) : files[picked]));
}
async function openLink() {
  if (site.code) {  // its code can't be squeezed into a link, so it gets an address of its own
    const d = h("dialog", { onclose: () => d.remove() }, h("div", { class: "ask" }, h("h3", {}, "Put your website online"), linked.vercel ? publishBox() : h("p", {}, "Connect your Vercel account to give it an address, or download the files and put them on any web host."),
      h("div", { class: "row" }, h("button", { class: "line", onclick: () => { d.close(); download(); } }, "Download the files"), h("span", { class: "gap" }), h("button", { class: "line", onclick: () => d.close() }, "Close"))));
    document.body.append(d); return d.showModal();
  }
  const link = await shareLink(), box = h("input", { class: "field", value: link, readonly: true, "aria-label": "Link", onclick: (e) => e.target.select() });
  const d = h("dialog", { onclose: () => d.remove() }, h("div", { class: "ask" }, h("h3", {}, "Your website's link"), box, h("p", { class: "soft small" }, "Anyone with this link can see the site. It holds this exact version, so get a new link after you change something."),
    linked.vercel && publishBox(),
    h("div", { class: "row" }, h("button", { class: linked.vercel ? "line" : "solid", onclick: () => copy(link) }, "Copy link"), h("a", { class: "line", href: link, target: "_blank", rel: "noopener" }, "Open it"), h("button", { class: "line", onclick: () => { d.close(); download(); } }, "Download the files"), h("span", { class: "gap" }), h("button", { class: "line", onclick: () => d.close() }, "Close"))));
  document.body.append(d); d.showModal();
}
/** Puts the site in a Vercel project of its own, in the owner's account. */
function publishBox() {
  const box = h("div", { class: "own" }), mine = site;
  const show = (state) => put(box, h("b", {}, mine.address ? "On your Vercel" : "Give it its own address"),
    mine.address ? h("a", { href: mine.address, target: "_blank", rel: "noopener" }, mine.address.replace("https://", "")) : h("p", { class: "soft small" }, "Makes a new public project in your Vercel account, with a short address."),
    h("button", { class: "solid", disabled: state === "busy", onclick: async () => {
      show("busy");
      try {
        const files = mine.code ? Written.files(mine) : Site.files(mine.plan, { motion: mine.motion, details: mine.details }, await code());
        for (const f of mine.code ? Written.fonts(mine) : Site.fontsUsed(files["style.css"])) files[`fonts/${f}.woff2`] = "";
        const got = await (await post("/api/publish", { name: mine.name, files, project: mine.project })).json();
        Object.assign(mine, { project: (got.value || got).project, address: (got.value || got).address }); keep(); say("Your website is live.");
      } catch (e) { say(e.message); }
      show();
    } }, state === "busy" ? "Publishing…" : mine.address ? "Publish the latest version" : "Publish to my Vercel"));
  show(); return box;
}
async function sendFix(button) {
  if (!confirm(`Infi will add a new branch to ${report.repo} and open a pull request. Your site doesn't change until you merge it. Go ahead?`)) return;
  button.disabled = true; button.textContent = "Sending…"; const mine = report;
  try { const got = await (await post("/api/repair", { repo: mine.repo, send: true })).json(); mine.pull = (got.value || got).address; } catch (e) { say(e.message); }
  if (view === "fix" && report === mine) draw();
}
function drawFix() {
  const start = async () => {
    if (busy) return; if (!draft.repo.trim()) return repo.focus();
    busy = new AbortController(); report = null; draw();
    try { const got = await (await post("/api/repair", { repo: draft.repo, problem: draft.problem }, busy.signal)).json(); report = got.value || got; } catch (e) { if (e.name !== "AbortError") report = { error: e.message }; }
    busy = null; if (view === "fix") draw();
  };
  const repo = h("input", { class: "field", value: draft.repo, placeholder: "github.com/name/repository", "aria-label": "GitHub repository", maxlength: 200, list: "repos", autocapitalize: "off", spellcheck: "false", oninput: () => draft.repo = repo.value, onkeydown: (e) => e.key === "Enter" && start() });
  const box = field({ rows: 2, maxlength: 600, "aria-label": "What's wrong", placeholder: "What's wrong? For example: the menu goes off the screen on my phone" }, draft.problem, (v) => draft.problem = v, start);
  $("page").className = "start"; const r = report;
  put($("page"), h("div", { class: "inner fix" }, h("h2", {}, "What needs fixing?"), h("datalist", { id: "repos" }, (repos || []).map((r) => h("option", { value: r.name }, r.private ? "Private" : "Public"))), h("div", { class: "box" }, repo, box, h("div", { class: "tools" }, h("span", { class: "gap" }), micFor(box), h("button", { id: "send", "aria-label": busy ? "Stop" : "Look for faults", onclick: () => busy ? busy.abort() : start() }, icon(busy ? "stop" : "up")))),
    h("p", { class: "soft hint" }, `${linked.github ? "Works with your own repositories and any public one." : "Works with public GitHub repositories."} I look for common faults in the pages and styles: things too wide for phones, broken links and pictures, unclosed tags. Nothing changes in your repository unless you ask me to send the fix.`),
    busy && h("div", { class: "wait", role: "status" }, h("span", { class: "pulse" }), "Reading the files…"), r?.error && h("p", { class: "bad", role: "alert" }, r.error),
    r && !r.error && h("div", { class: "report" }, h("h3", {}, r.total ? `${r.total} ${r.total === 1 ? "thing" : "things"} to fix in ${r.repo}` : `No common faults found in ${r.repo}`),
      h("p", { class: "soft" }, `I read ${r.read} ${r.read === 1 ? "file" : "files"}. `, r.total ? (r.matched ? "The ones closest to what you described come first." : "") : "The problem may be in the scripts or on the server, which I can't check yet."),
      r.changed.length > 0 && h("div", { class: "row" }, linked.github && (r.pull ? h("a", { class: "line", href: r.pull, target: "_blank", rel: "noopener" }, "See the pull request") : h("button", { class: "solid", onclick: (e) => sendFix(e.currentTarget) }, "Send the fix to GitHub")), h("button", { class: linked.github ? "line" : "solid", onclick: () => give(zip(Object.fromEntries(r.changed.map((c) => [c.file, c.text]))), "fixed-files.zip") }, `Download ${r.changed.length} fixed ${r.changed.length === 1 ? "file" : "files"}`), h("span", { class: "soft small" }, "Put them in your repository in place of the old ones.")),
      r.faults.map((f) => h("div", { class: "fault" }, h("span", { class: f.fixed ? "tag" : "tag hand" }, f.fixed ? "Fixed" : "By hand"), h("div", {}, h("b", {}, f.title), h("p", {}, f.why), h("code", {}, `${f.file}, line ${f.line}`)))), r.total > r.faults.length && h("p", { class: "soft" }, `And ${r.total - r.faults.length} more like these.`),
      r.changed.map((c) => h("details", { class: "diff" }, h("summary", {}, `Changes in ${c.file}`), h("pre", {}, c.diff.map((l) => h("span", { class: l[0] === "+" ? "plus" : l[0] === "-" ? "minus" : "" }, l + "\n"))))))));
  if (!small.matches && !draft.repo) repo.focus();
}
function draw() {
  drawSide(); if (view !== "site") { frame = null; }
  const s = view === "site";
  put($("top"), h("button", { class: "icon", "aria-label": sideOpen ? "Hide menu" : "Show menu", onclick: () => { sideOpen = !sideOpen; drawSide(); } }, icon("menu")), h("h1", {}, s ? title(site) : view === "fix" ? "Fix a website" : "New website"),
    s && small.matches && h("div", { class: "seg", role: "group", "aria-label": "Show" }, [["Chat", true], ["Website", false]].map(([l, v]) => h("button", { class: "chip", "aria-pressed": String(wantsChat === v), onclick: () => { wantsChat = v; draw(); } }, l))));
  s ? drawSite() : view === "fix" ? drawFix() : drawNew();
}
small.addEventListener("change", () => { sideOpen = !small.matches; draw(); });
for (const s of sites) if (s.stage === "planning") { s.stage = s.plan || s.code ? "design" : "failed"; delete s.growing; if (!s.plan && !s.code) s.chat.push({ role: "infi", text: "This one was interrupted.", retry: true }); }
draw();
Written.ready().then(() => { if (site?.code) paint(true); }, () => { /* plain letters until then */ });
post("/api/accounts", {}).then((a) => a.json()).then(async (got) => {
  linked = got.value || got; if (view === "fix" && !busy) draw();
  if (linked.github) { const list = await (await post("/api/repositories", {})).json(); repos = (list.value || list).repos; if (view === "fix" && !busy) draw(); }
}).catch(() => { /* the page works without them */ });
