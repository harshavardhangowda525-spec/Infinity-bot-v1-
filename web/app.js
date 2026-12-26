"use strict";
const $ = (id) => document.getElementById(id);
const ICONS = {
  add: "M9 3v12M3 9h12", find: "M8 3a5 5 0 1 0 0 10A5 5 0 0 0 8 3ZM12 12l3.5 3.5",
  folder: "M2 5a1.5 1.5 0 0 1 1.5-1.5H7l1.5 2h6A1.5 1.5 0 0 1 16 7v6a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 2 13Z",
  code: "M6 5L2 9l4 4M12 5l4 4-4 4",
  studio: "M3 5h6M13 5h2M3 13h2M9 13h6M11 3v4M7 11v4", copy: "M6.5 6.5h8v8h-8zM11.5 6.5v-3h-8v8h3",
  retry: "M14.5 9a5.5 5.5 0 1 1-1.7-4M15 2.5v3h-3", edit: "M3 15l.8-3.2L12 3.5l2.5 2.5-8.3 8.2Z",
  panel: "M2 3.5h14v11H2zM7 3.5v11", menu: "M2 5.5h14M2 12.5h9", close: "M4.5 4.5l9 9M13.5 4.5l-9 9", up: "M9 15V3M4 8l5-5 5 5",
  stop: "M5.5 5.5h7v7h-7z", check: "M3.5 9.5l3.5 3.5 7.5-8", down: "M5 7l4 4 4-4", more: "M4 9h.01M9 9h.01M14 9h.01",
  globe: "M9 2a7 7 0 1 0 0 14A7 7 0 0 0 9 2ZM2 9h14M9 2c5 4.5 5 9.5 0 14M9 2C4 6.5 4 11.5 9 16",
};
const PAGES = { projects: "Projects", studio: "Studio", settings: "Settings" };
const STARTERS = ["What's the weather?", "Who painted the Mona Lisa?", "What is 15% of 2400?", "Build a website"];
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const ONLINE = "online" in document.documentElement.dataset;
const UNREACHABLE = ONLINE ? "Can't reach Infinity. Check your internet connection." : "Can't reach Infinity. Is it still running in the terminal?";
const small = matchMedia("(max-width: 760px)");

let data = null;          // what the server knows
let view = "chat";        // chat, projects, studio or settings
let chat = null;          // the open chat, or null for a new one
let project = null;       // project for new chats
let busy = null;          // AbortController while an answer is being written
let teaching = null;      // index of the answer being corrected
let live = load("live") !== "off";
let sideOpen = !small.matches;

function load(key) { try { return localStorage.getItem(key); } catch { return null; } }
function save(key, value) { try { localStorage.setItem(key, value); } catch { /* private window */ } }

/** Build an element. Text is always added as text, never as HTML. */
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key in el && typeof value !== "string") el[key] = value;
    else if (value !== null && value !== undefined) el.setAttribute(key, value);
  }
  el.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return el;
}
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const path = document.createElementNS(svg.namespaceURI, "path");
  for (const [k, v] of Object.entries({ width: 18, height: 18, viewBox: "0 0 18 18", "aria-hidden": "true" })) svg.setAttribute(k, v);
  const bold = name === "up" || name === "more" ? 2.2 : 1.5;
  for (const [k, v] of Object.entries({ d: ICONS[name], fill: name === "stop" ? "currentColor" : "none", stroke: "currentColor", "stroke-width": bold, "stroke-linecap": "round", "stroke-linejoin": "round" })) path.setAttribute(k, v);
  svg.append(path);
  return svg;
}
function logo() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS(svg.namespaceURI, "use");
  svg.setAttribute("width", 32); svg.setAttribute("height", 20); svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "#mark");
  svg.append(use);
  return svg;
}
const iconButton = (name, label, onclick) => h("button", { type: "button", class: "icon", "aria-label": label, onclick }, icon(name));

let toastTimer;
function toast(text) {
  $("toast").textContent = text;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").textContent = ""; }, 5000);
}

// ---------------------------------------------------------------- server
async function api(path, body) {
  if (ONLINE) return (queue = queue.catch(() => {}).then(() => ask(path, { ...body, docs: readDocs() }).then(({ value, docs }) => { writeDocs(docs); return value; })));
  return ask(path, body);
}
async function ask(path, body) {
  let response;
  try { response = await send(path, body); } catch { throw new Error(UNREACHABLE); }
  return check(response).then((ok) => ok.json());
}
const send = (path, body, signal) => fetch(path, body === undefined ? {} : { method: "POST", signal, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
async function check(response) {
  const json = (response.headers.get("Content-Type") || "").includes("json");
  if (response.ok && json) return response;
  throw new Error(json ? (await response.json()).error : ONLINE ? "The server didn't answer. Reload the page and try again." : "Something went wrong. Please try again.");
}

// Online, the server keeps nothing. Everything is saved in this browser and sent along with each request.
let queue = Promise.resolve();
const readDocs = () => JSON.parse(load("docs") || "[]");
function writeDocs(docs) {
  try { localStorage.setItem("docs", JSON.stringify(docs)); } catch { toast("This browser is out of space. Delete some old chats to save new ones."); }
}
/** Save a chat that is being answered, unless it was deleted in the meantime. */
function keepChat([doc], isNew) {
  const docs = readDocs(), i = docs.findIndex((d) => d.id === doc.id);
  if (i >= 0) docs[i] = doc; else if (isNew) docs.push(doc); else return;
  writeDocs(docs);
}
/** Change something on the server, then redraw. Returns true if it worked. */
async function act(name, body = {}) {
  try { data = await api("/api/do/" + name, body); } catch (error) { toast(error.message); return false; }
  draw();
  return true;
}
async function refresh() { data = await api("/api/state"); }

// ---------------------------------------------------------------- moving around
function go(next) {
  view = next; teaching = null; closeMenu();
  if (small.matches) sideOpen = false;
  draw();
}
function newChat() {
  if (busy) busy.abort();
  chat = null; go("chat"); $("ask").focus();
}
async function openChat(id) {
  if (busy) busy.abort();
  try { chat = await api("/api/chat/" + id); } catch (error) { toast(error.message); return; }
  go("chat");
  $("page").scrollTop = $("page").scrollHeight;
}

// ---------------------------------------------------------------- talking
async function talk(text) {
  if (busy) return;
  if (!data) { await starting; if (!data || busy) return; }  // sent before the page had loaded
  const again = text === undefined;
  if (!again && !text.trim()) return;
  const mine = busy = new AbortController();
  view = "chat"; teaching = null; closeMenu();
  if (!chat) chat = { id: null, title: "New chat", messages: [] };
  const here = chat;
  const before = [...here.messages];
  if (again) { if (here.messages.at(-1)?.role === "assistant") here.messages.pop(); }
  else { here.messages.push({ role: "user", text: text.trim() }); $("ask").value = ""; grow(); }
  const answer = { role: "assistant", text: "", labels: [], writing: true };
  here.messages.push(answer);
  draw(); bottom();
  let failure = "", started = false, doc = null, saved = false;
  const steps = [];
  try {
    const docs = ONLINE ? readDocs().filter((d) => d.kind !== "chat" || d.id === here.id) : undefined;
    const response = await check(await send(again ? "/api/again" : "/api/talk", { chat: here.id, text, project, live, zone, docs }, mine.signal));
    started = true;
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let rest = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      const lines = (rest + value).split("\n");
      rest = lines.pop();
      for (const line of lines) {
        const event = JSON.parse(line);
        if (event.type === "memory") { if (event.docs) keepChat(event.docs, true); }
        else if (event.docs) { keepChat(event.docs, event.type === "chat" && !here.id); [doc] = event.docs; saved = event.type === "saved"; }
        if (event.type === "chat") here.id = event.id;
        else if (event.type === "step") { answer.labels.push(event.label); steps.push(event.step); answer.steps = steps; }
        else if (event.type === "text") answer.text += event.text;
        else if (event.type === "error") failure = event.text;
      }
      if (chat === here && view === "chat") drawAnswer(answer);
    }
  } catch (error) {
    if (error.name !== "AbortError") failure = error instanceof TypeError ? UNREACHABLE : error.message;
  }
  if (doc && !saved && answer.text.trim()) {  // stopped online: the server can't save it for us
    doc.data.messages.push({ role: "assistant", text: answer.text.trim(), steps });
    keepChat([doc], false);
  }
  busy = busy === mine ? null : busy;
  answer.writing = false;
  if (!started && !mine.signal.aborted) {  // nothing was saved: put things back
    here.messages = before;
    if (!again && !$("ask").value) $("ask").value = text;
    if (chat === here && !here.id) chat = null;
  } else if (!answer.text) here.messages.pop();
  if (failure) toast(failure);
  try {
    await refresh();
    if (chat === here && here.id && !busy) {
      const title = data.chats.find((c) => c.id === here.id)?.title;
      if (title) here.title = title;
    }
  } catch { /* the message above already says it */ }
  const near = atBottom();
  draw();
  if (near) bottom();
}
const atBottom = () => $("page").scrollHeight - $("page").scrollTop - $("page").clientHeight < 80;
const bottom = () => { $("page").scrollTop = $("page").scrollHeight; };
function drawAnswer(answer) {
  const old = $("writing");
  if (!old) return;
  const near = atBottom();
  old.replaceWith(answerBox(answer));
  if (near) bottom();
}
function answerBox(answer) {
  return h("div", { id: "writing" },
    answer.labels.map((label) => h("div", { class: "step" }, icon("check"), label)),
    answer.text ? h("div", { class: "said" }, answer.text) : h("div", { class: "wait", role: "status" }, logo(), "Thinking"), answer.text && sources(answer));
}
/** Links to what Infi read on the internet for this answer. */
function sources(m) {
  const all = (m.steps || []).flatMap((s) => s.result?.items || (s.result?.source ? [{ title: s.result.title, url: s.result.source }] : [])).filter((s) => /^https:\/\//.test(s.url));
  return all.length ? h("div", { class: "from" }, all.map((s, i) => h("a", { href: s.url, target: "_blank", rel: "noopener noreferrer" }, h("b", {}, all.length > 1 ? `Read ${i + 1}` : s.title), new URL(s.url).hostname.replace(/^www\./, "")))) : null;
}

// ---------------------------------------------------------------- drawing
function draw() {
  drawSide(); drawTop(); drawPage(); drawComposer();
}
const openCode = () => { location.href = "/code"; };
function drawSide() {
  $("side").hidden = !sideOpen;
  const waiting = data.lessons.filter((l) => !l.version).length;
  const item = (label, name, onclick, on, note) => h("button", { type: "button", class: "item", onclick, "aria-current": on ? "page" : null }, icon(name), h("span", {}, label), h("span", { class: "soft small" }, note || ""));
  const scroll = $("recent")?.scrollTop || 0;
  $("side").replaceChildren(
    h("div", { class: "brand" }, logo(), h("span", {}, "Infinity"), iconButton("panel", "Hide sidebar", () => { sideOpen = false; draw(); })),
    item("New chat", "add", newChat, view === "chat" && !chat),
    item("Search", "find", search),
    item("Code", "code", openCode),
    item("Projects", "folder", () => go("projects"), view === "projects"),
    item("Studio", "studio", () => go("studio"), view === "studio", data.job.state === "running" ? "Training" : waiting ? waiting + " new" : ""),
    h("div", { class: "label" }, data.chats.length ? "Recent" : "Your chats will appear here"),
    h("div", { id: "recent" }, data.chats.map((c) => h("div", { class: "recent" },
      h("button", { type: "button", onclick: () => openChat(c.id), "aria-current": view === "chat" && chat?.id === c.id ? "page" : null }, c.title),
      iconButton("more", "Rename or delete " + c.title, () => editChat(c))))),
    h("button", { type: "button", class: "item", style: "min-height:52px", onclick: () => go("settings"), "aria-current": view === "settings" ? "page" : null },
      h("span", { class: "who", "aria-hidden": "true" }, "Y"), h("span", {}, "You"), h("span", { class: "soft small" }, "Settings")));
  $("recent").scrollTop = scroll;
}
function drawTop() {
  $("top").replaceChildren(...[
    !sideOpen && iconButton("menu", "Show sidebar", () => { sideOpen = true; draw(); }),
    h("h1", {}, PAGES[view] || chat?.title || ""),
    !sideOpen && iconButton("add", "New chat", newChat)].filter(Boolean));
}
function drawComposer() {
  $("composer").hidden = view !== "chat";
  document.body.classList.toggle("home", view === "chat" && !chat);
  $("ask").placeholder = chat ? "Reply to Infi" : "Ask, plan or chat";
  $("live").setAttribute("aria-pressed", live);
  $("live").replaceChildren(icon("globe"), live ? "Internet" : "Internet off");
  $("model").replaceChildren(`${data.model} ${data.version}`, icon("down"));
  $("send").setAttribute("aria-label", busy ? "Stop" : "Send");
  $("send").replaceChildren(icon(busy ? "stop" : "up"));
  $("starters").hidden = !!chat;
  $("starters").replaceChildren(...STARTERS.map((text) => h("button", { type: "button", onclick: () => text === STARTERS[3] ? openCode() : talk(text) }, text)));
  grow();
}
function drawPage() {
  $("outline")?.remove();
  const page = { projects: projectsPage, studio: studioPage, settings: settingsPage }[view] || (chat ? chatPage : homePage);
  const scroll = $("page").scrollTop;
  $("page").replaceChildren(page());
  $("page").scrollTop = scroll;
}
function homePage() {
  const hour = new Date().getHours();
  const hello = hour < 5 ? "Still up?" : hour < 12 ? "Good morning." : hour < 18 ? "Good afternoon." : "Good evening.";
  const where = data.projects.find((p) => p.id === project);
  return h("div", { class: "hello" }, $("art").content.cloneNode(true), h("h2", {}, hello + " What's on your mind?"),
    where && data.projects.length > 1 && h("p", { class: "soft" }, "New chat in " + where.name));
}
function chatPage() {
  const last = chat.messages.length - 1;
  const box = h("div", { class: "talk" }, chat.messages.map((m, i) => {
    if (m.role === "user") return h("div", { class: "me", id: "q" + i }, m.text);
    if (m.writing) return answerBox(m);
    return h("div", {},
      (m.labels || []).map((label) => h("div", { class: "step" }, icon("check"), label)),
      h("div", { class: "said" + (m.lesson ? " soft" : "") }, m.text),
      sources(m),
      m.lesson && h("div", { class: "lesson" }, h("small", {}, "Your correction, saved for training"), m.lesson),
      teaching === i && teachForm(m, i),
      h("div", { class: "acts" },
        action("copy", "Copy", async (e) => { const label = e.currentTarget.lastChild; try { await navigator.clipboard.writeText(m.lesson || m.text); label.textContent = "Copied"; } catch { toast("Your browser blocked copying."); } }),
        !(m.labels || []).length && action("edit", m.lesson ? "Change correction" : "Correct", () => { teaching = i; draw(); $("right").focus(); }),
        i === last && !busy && action("retry", "Try again", () => talk())));
  }), chat.messages.at(-1)?.role === "user" && h("div", { class: "acts" }, action("retry", "Get an answer", () => talk())));
  const asked = chat.messages.map((m, i) => [m, i]).filter(([m]) => m.role === "user");
  if (asked.length > 1) document.querySelector("main").append(h("div", { id: "outline", role: "group", "aria-label": "Questions in this chat" },
    asked.map(([m, i]) => h("button", { type: "button", onclick: () => $("q" + i).scrollIntoView({ block: "start" }) }, m.text.length > 46 ? m.text.slice(0, 45) + "…" : m.text))));
  return box;
}
const action = (name, label, onclick) => h("button", { type: "button", onclick }, icon(name), h("span", {}, label));
function teachForm(m, i) {
  const input = h("input", { id: "right", class: "field", maxlength: "600", autocomplete: "off", value: m.lesson || "" });
  return h("form", { class: "teach", onsubmit: async (e) => {
    e.preventDefault();
    const text = input.value.trim(), here = chat;
    if (!text) return;
    if (await act("correct", { id: here.id, index: i, answer: text })) { m.lesson = text; teaching = null; draw(); }
  } }, h("label", { for: "right" }, "What's the right answer?"), input,
    h("p", { class: "soft small", style: "margin-bottom:10px" }, "Teach things that stay true. Skip anything that changes, like prices or news."),
    h("div", { class: "row" }, h("button", { class: "solid" }, "Save"), h("button", { type: "button", class: "line", onclick: () => { teaching = null; draw(); } }, "Cancel")));
}
function projectsPage() {
  const open = data.projects.find((p) => p.id === project) || data.projects[0];
  const chats = data.chats.filter((c) => c.project === open.id);
  return h("div", { class: "sheet" },
    h("div", { class: "head" }, h("div", {}, h("h2", {}, "Projects"), h("p", { class: "soft", style: "margin-top:10px" }, "Keep related chats together, with instructions Infi follows in each one.")),
      h("button", { type: "button", class: "solid", onclick: () => editProject() }, "New project")),
    h("div", { class: "cards" }, data.projects.map((p) => {
      const n = data.chats.filter((c) => c.project === p.id).length;
      return h("button", { type: "button", class: "card", "aria-pressed": String(p.id === open.id), onclick: () => { project = p.id; save("project", p.id); draw(); } },
        h("span", { style: "font-size:18px;font-weight:500" }, p.name), h("span", { class: "soft" }, p.about || "No instructions yet"), h("span", { class: "soft small" }, n === 1 ? "1 chat" : n + " chats"));
    })),
    h("div", { class: "row", style: "margin-bottom:10px" }, h("h3", { style: "flex:1" }, "Chats in " + open.name),
      h("button", { type: "button", class: "line", onclick: () => editProject(open) }, "Edit project"),
      h("button", { type: "button", class: "line", onclick: () => { project = open.id; newChat(); } }, "New chat here")),
    chats.length ? chats.map((c) => h("button", { type: "button", class: "hit", style: "border-top:1px solid var(--line);border-radius:0", onclick: () => openChat(c.id) }, h("span", {}, c.title), h("span", { class: "soft small" }, "Open")))
      : h("p", { class: "soft" }, "Nothing here yet."));
}
function studioPage() {
  const { report, job, lessons } = data;
  const fresh = lessons.filter((l) => !l.version), gained = report.right - report.was;
  const dot = (kind) => h("span", { class: "dot " + kind });
  return h("div", { class: "sheet" },
    h("div", { class: "head" }, h("div", {}, h("h2", {}, `${data.model} ${data.version}`), h("p", { class: "soft", style: "margin-top:8px" }, "The model answering your chats now.")),
      h("div", { class: "nums" },
        h("div", {}, h("div", {}, String(report.right), h("span", {}, " of " + report.of)), h("p", { class: "soft" }, "test questions right")),
        h("div", {}, h("div", { style: "color:var(--acc)" }, (gained < 0 ? "" : "+") + gained), h("p", { class: "soft" }, "from training")))),
    h("div", { class: "cols" },
      h("section", { class: "panel" }, h("h3", { style: "margin-bottom:8px" }, "Skills"),
        report.skills.map((s) => h("div", { class: "skill" }, h("span", {}, s.name),
          h("span", { class: "dots", role: "img", "aria-label": `${s.now} of ${s.of} right, was ${s.was}` },
            Array.from({ length: s.of }, (_, i) => dot(i < Math.min(s.was, s.now) ? "knew" : i < s.now ? "learned" : ""))))),
        h("div", { class: "keys" }, h("span", {}, dot("knew"), "Right before training"), h("span", {}, dot("learned"), "Gained in training"), h("span", {}, dot(""), "Still wrong"))),
      h("section", { class: "panel" }, h("h3", {}, "Next version"),
        h("p", { class: "soft", style: "margin:4px 0 14px;font-size:15px" }, fresh.length ? `${fresh.length} ${fresh.length === 1 ? "correction" : "corrections"} ready to learn` : "Press Correct under a wrong answer in chat to add a lesson."),
        fresh.map((l) => h("div", { class: "li" }, h("div", {}, h("div", { class: "soft small" }, l.q), l.a), iconButton("close", "Remove: " + l.q, () => act("delete_lesson", { id: l.id })))),
        trainBox(job, fresh.length),
        lessons.length > fresh.length && h("p", { class: "soft small", style: "margin-top:12px" }, `Already learned from you: ${lessons.length - fresh.length}`))));
}
function trainBox(job, fresh) {
  if (ONLINE) return h("div", {}, h("button", { type: "button", class: "solid", style: "width:100%;margin-top:8px", disabled: !fresh, onclick: saveLessons }, "Download corrections"),
    h("p", { class: "soft small", style: "margin-top:12px" }, "Training needs a bigger computer than this link runs on. Download your corrections and use them to train the next version there."));
  if (job.state === "running") {
    const part = job.total ? Math.round(job.step / job.total * 100) : 0;
    return h("div", { role: "status" }, h("p", {}, `Training ${data.model} ${job.version}`), h("div", { class: "bar" }, h("div", { style: `width:${job.phase === "Taking its test" ? 100 : part}%` })),
      h("p", { class: "soft small" }, job.phase + (job.phase === "Learning" ? `, ${part}%` + (job.minutes ? `, about ${Math.max(1, Math.round(job.minutes))} min left` : "") : "")),
      h("p", { class: "soft small", style: "margin:4px 0 12px" }, "You can keep chatting, but answers will be slower. Keep the app open."),
      h("button", { type: "button", class: "line", onclick: () => act("stop_training") }, "Stop training"));
  }
  const name = `${data.model} ${job.version}`;
  const news = {
    done: `${name} is ready and in use. It got ${job.right} of ${job.of} test questions right. The version before it got ${job.previous}.`,
    rejected: `${name} got ${job.right} of ${job.of}, but ${data.model} ${job.current} got ${job.previous}. So the better one stays, and your lessons are kept.`,
    failed: "Training didn't finish, and nothing changed. The computer may have run out of memory: training needs about 9 GB free. Details are in user_data/versions/training.log.",
    stopped: "Training was stopped. Nothing changed.",
  }[job.state];
  return h("div", {}, h("button", { type: "button", class: "solid", style: "width:100%;margin-top:8px", disabled: !fresh, onclick: () => act("train").then((ok) => ok && watch()) }, "Train the next version"),
    h("p", { class: "soft small", role: "status", style: "margin-top:12px" }, news || "Takes about half an hour on a 4-core computer. The new version is only used if it scores at least as well as this one."));
}
function saveLessons() {
  const lessons = data.lessons.filter((l) => !l.version).map(({ q, a }) => ({ q, a }));
  const url = URL.createObjectURL(new Blob([JSON.stringify(lessons, null, 1)], { type: "application/json" }));
  h("a", { href: url, download: "infi-corrections.json" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function settingsPage() {
  const manner = h("textarea", { class: "field", id: "manner", rows: "3", maxlength: "500", placeholder: "For example: keep answers short and use simple words." });
  manner.value = data.manner;
  const memory = h("input", { class: "field", id: "memory", maxlength: "200", autocomplete: "off", "aria-label": "Add a memory", placeholder: "For example: I live in Bangalore" });
  const light = document.documentElement.dataset.theme === "light";
  return h("div", { class: "sheet slim" }, h("h2", { style: "margin-bottom:28px" }, "Settings"),
    h("div", { class: "setting row" }, h("h3", { style: "flex:1" }, "Appearance"), h("button", { type: "button", class: "line", onclick: () => { theme(light ? "dark" : "light"); draw(); } }, light ? "Switch to dark" : "Switch to light")),
    h("form", { class: "setting", onsubmit: async (e) => { e.preventDefault(); if (await act("save_manner", { text: manner.value })) toast("Saved."); } },
      h("label", { for: "manner" }, h("h3", {}, "How should Infi talk to you?")), h("p", { class: "soft small", style: "margin:2px 0 10px" }, "Infi is a small model, so it follows simple requests best."), manner,
      h("button", { class: "line", style: "margin-top:10px" }, "Save")),
    h("div", { class: "setting" }, h("h3", {}, "Memory"), h("p", { class: "soft small", style: "margin:2px 0 8px" }, "What Infi remembers in every chat."),
      data.memories.map((m) => h("div", { class: "li" }, h("span", {}, m.text), h("button", { type: "button", class: "soft", style: "min-height:44px;padding:0 12px", onclick: () => act("delete_memory", { id: m.id }) }, "Forget"))),
      h("form", { class: "row", style: "flex-wrap:nowrap;padding-top:10px", onsubmit: async (e) => { e.preventDefault(); if (memory.value.trim() && await act("add_memory", { text: memory.value })) $("memory").focus(); } }, memory, h("button", { class: "solid" }, "Add"))),
    h("p", { class: "setting soft small" }, ONLINE ? "Chats, memories and corrections are saved in this browser only, so clearing its data deletes them. They are sent to the server to answer you, and not kept there. City names are sent out to look up the weather or a time zone."
      : "Chats, memories and corrections stay on this computer. Only city names are sent out, to look up the weather or a time zone."));
}
function theme(name) { document.documentElement.dataset.theme = name; save("theme", name); }

// ---------------------------------------------------------------- dialogs and menus
function dialog(...content) { $("dialog").replaceChildren(...content); $("dialog").showModal(); }
const shut = () => $("dialog").close();
function search() {
  if (small.matches) { sideOpen = false; draw(); }
  const list = h("div");
  const pages = [["New chat", newChat], ...Object.entries(PAGES).map(([key, name]) => [name, () => go(key)])];
  let turn = 0;
  const show = async () => {
    const words = input.value.trim().toLowerCase(), mine = ++turn;
    let ids = data.chats.map((c) => c.id);
    if (words) try { ids = await api("/api/search", { text: words }); } catch (error) { toast(error.message); return; }
    if (mine !== turn) return;
    const hit = (title, kind, run) => h("button", { type: "button", class: "hit", onclick: () => { shut(); run(); } }, h("span", {}, title), h("span", { class: "soft small" }, kind));
    const rows = [...data.chats.filter((c) => ids.includes(c.id)).slice(0, 20).map((c) => hit(c.title, "Chat", () => openChat(c.id))),
      ...pages.filter(([name]) => name.toLowerCase().includes(words)).map(([name, run]) => hit(name, "Page", run))];
    list.replaceChildren(...(rows.length ? rows : [h("p", { class: "soft", style: "padding:12px 14px" }, "Nothing matches that.")]));
  };
  const input = h("input", { "aria-label": "Search chats and pages", placeholder: "Search chats and pages", autocomplete: "off", oninput: show,
    onkeydown: (e) => { if (e.key === "Enter") list.querySelector("button")?.click(); } });
  dialog(h("div", { class: "find" }, input, iconButton("close", "Close search", shut)), list);
  show();
}
function editChat(c) {
  const input = h("input", { class: "field", maxlength: "80", value: c.title, id: "name" });
  dialog(h("form", { class: "ask", onsubmit: async (e) => { e.preventDefault(); if (await act("rename_chat", { id: c.id, text: input.value })) { if (chat?.id === c.id) chat.title = input.value.trim(); shut(); draw(); } } },
    h("label", { for: "name" }, h("h3", {}, "Chat name")), input,
    h("div", { class: "row" }, h("button", { class: "solid" }, "Save"), h("button", { type: "button", class: "line", onclick: shut }, "Cancel"), h("span", { class: "gap" }),
      sure("Delete chat", async () => { if (chat?.id === c.id) { busy?.abort(); chat = null; } await act("delete_chat", { id: c.id }); shut(); }))));
}
function editProject(p) {
  const name = h("input", { class: "field", maxlength: "60", id: "pname", value: p?.name || "" });
  const about = h("textarea", { class: "field", rows: "3", maxlength: "500", id: "pabout" });
  about.value = p?.about || "";
  dialog(h("form", { class: "ask", onsubmit: async (e) => { e.preventDefault(); if (await act("save_project", { id: p?.id, name: name.value, about: about.value })) { if (!p) { project = data.projects.at(-1).id; save("project", project); } shut(); draw(); } } },
    h("h3", {}, p ? "Edit project" : "New project"), h("label", { for: "pname" }, "Name", name), h("label", { for: "pabout" }, "Instructions for Infi (optional)", about),
    h("div", { class: "row" }, h("button", { class: "solid" }, "Save"), h("button", { type: "button", class: "line", onclick: shut }, "Cancel"), h("span", { class: "gap" }),
      p && data.projects.length > 1 && sure("Delete project", async () => { if (await act("delete_project", { id: p.id })) { project = data.projects[0].id; shut(); draw(); } })),
    p && data.projects.length > 1 && h("p", { class: "soft small" }, "Deleting a project keeps its chats and moves them to another project.")));
}
/** A delete button that asks once more before doing it. */
function sure(label, run) {
  let asked = false;
  return h("button", { type: "button", class: "line", onclick: (e) => { if (asked) run(); else { asked = true; e.currentTarget.textContent = "Press again to delete"; } } }, label);
}
function closeMenu() { $("menu").hidden = true; for (const id of ["plus", "model"]) $(id).setAttribute("aria-expanded", "false"); }
function openMenu(from, ...content) {
  const wasOpen = $(from).getAttribute("aria-expanded") === "true";
  closeMenu();
  if (wasOpen) return;
  $("menu").replaceChildren(...content);
  $("menu").classList.toggle("left", from === "plus");
  $("menu").hidden = false;
  $(from).setAttribute("aria-expanded", "true");
}
function modelMenu() {
  openMenu("model", ...[...data.versions].reverse().map((v) => h("button", { type: "button", onclick: async () => { closeMenu(); if (v !== data.version && await act("use_version", { version: v })) toast(`Now using ${data.model} ${v}.`); } },
    h("b", {}, `${data.model} ${v}`, h("i", {}, v === data.version ? "In use" : "")), data.levels?.[v] && h("span", { class: "soft small" }, `${data.levels[v].about}. ${data.levels[v].of ? `Test score: ${data.levels[v].right} of ${data.levels[v].of}` : "Not scored yet"}`))), h("button", { type: "button", onclick: () => go("studio") }, h("b", {}, "Train a new version"), h("span", { class: "soft small" }, "Open Studio")));
}

// ---------------------------------------------------------------- training progress
let watching = false;
async function watch() {
  if (watching) return;
  watching = true;
  while (data.job.state === "running") {
    await new Promise((done) => setTimeout(done, 3000));
    try { await refresh(); } catch { continue; }
    drawSide();
    if (view === "studio") drawPage();
  }
  watching = false;
  draw();
  if (data.job.state === "done") toast(`${data.model} ${data.version} is ready.`);
}

// ---------------------------------------------------------------- start
function grow() { const box = $("ask"); box.rows = chat ? 1 : 2; box.style.height = "auto"; if (box.value) box.style.height = box.scrollHeight + "px"; }
$("plus").append(icon("add"));
$("plus").addEventListener("click", () => openMenu("plus", h("div", {}, h("b", {}, "Files and building apps"), h("span", { class: "soft small" }, "Coming with a bigger model. This one is too small to do them well."))));
$("model").addEventListener("click", modelMenu);
$("live").addEventListener("click", () => { live = !live; save("live", live ? "on" : "off"); drawComposer(); });
$("ask").addEventListener("input", grow);
Mic.attach($("mic"), $("ask"), toast);
$("ask").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (!busy) talk($("ask").value); } });
$("composer").addEventListener("submit", (e) => { e.preventDefault(); if (busy) busy.abort(); else talk($("ask").value); });
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && data) { e.preventDefault(); if (!$("dialog").open) search(); }
  if (e.key === "Escape") closeMenu();
});
document.addEventListener("pointerdown", (e) => { if (!e.target.closest("#menu, #plus, #model")) closeMenu(); });
small.addEventListener("change", () => { sideOpen = !small.matches; if (data) draw(); });
document.documentElement.dataset.theme = load("theme") || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
const starting = refresh().then(() => {
  const saved = Number(load("project"));
  project = (data.projects.find((p) => p.id === saved) || data.projects[0]).id;
  draw(); $("ask").focus();
  if (data.job.state === "running") watch();
}, (error) => toast(error.message));
