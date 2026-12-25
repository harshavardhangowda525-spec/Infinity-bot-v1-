"use strict";
/* Shows one page of a website plan inside the Code page, or a whole website when the plan is in the link. */
const holder = document.body.appendChild(document.createElement("div"));
let site = null, file = "index.html", shown = "";
function show(name, keep) {
  const page = site.pages.find((p) => p.file === name) || site.pages[0], y = scrollY;
  file = page.file;
  if (site.css !== shown) document.getElementById("look").textContent = shown = site.css;
  document.title = page.head; document.body.dataset.pace = site.pace;
  holder.innerHTML = page.body;  // every word in it went through esc() in site.js
  Motion.start();
  scrollTo(0, keep ? y : 0);
  if (keep) document.body.classList.remove("go");
  tell();
}
const partsOf = () => [...document.querySelectorAll("[data-part]")];
function tell() {
  if (parent === window) return;
  const all = partsOf(), at = all.reduce((k, el, i) => el.getBoundingClientRect().top < innerHeight * .5 ? i : k, 0);
  parent.postMessage({ stage: "at", file, parts: all.map((p) => p.dataset.part), part: at }, location.origin);
}
let wait; addEventListener("scroll", () => { clearTimeout(wait); wait = setTimeout(tell, 90); }, { passive: true });
document.addEventListener("click", (e) => {
  const link = e.target.closest("a"); if (!link) return;
  const to = link.getAttribute("href");
  if (/^[a-z0-9-]+\.html$/.test(to)) { e.preventDefault(); show(to); if (parent === window) history.pushState(to, ""); }
  else if (to.startsWith("#")) { e.preventDefault(); document.getElementById(to.slice(1))?.scrollIntoView({ behavior: "smooth" }); }
});
addEventListener("message", (e) => {
  if (e.source !== parent || e.origin !== location.origin || !e.data) return;
  if (e.data.plan) { site = Site.build(e.data.plan, e.data.options); show(e.data.file || file, e.data.keep); }
  if (Number.isInteger(e.data.part)) partsOf()[e.data.part]?.scrollIntoView();
});
if (parent !== window) parent.postMessage({ stage: "ready" }, location.origin);

/* A shared link carries the whole website after the #, squeezed small, so nothing has to be stored anywhere. */
async function open() {
  try {
    const bytes = Uint8Array.from(atob(location.hash.slice(1).replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
    const saved = JSON.parse(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).text());
    site = Site.build(String(saved.plan), { motion: saved.motion, details: saved.details || {} });
    show(typeof history.state === "string" ? history.state : "index.html");
  } catch { holder.textContent = "This link is incomplete. Ask for it again and copy all of it."; holder.style.cssText = "font:18px system-ui;padding:40px;color:#eee"; }
}
if (parent === window) { open(); addEventListener("hashchange", open); addEventListener("popstate", () => site && show(typeof history.state === "string" ? history.state : "index.html")); }
