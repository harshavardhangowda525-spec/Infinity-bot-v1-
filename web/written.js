"use strict";
/* Websites that Infi wrote itself: whole pages made from its code, fonts, and the coloured code view. */
const Written = (() => {
  const FONTS = { Shoulders: ["shoulders", "900"], Archivo: ["archivo", "800"], Gloock: ["gloock", "400"], Bricolage: ["bricolage", "800"], Young: ["young", "400"], Figtree: ["figtree", "400 600"] };
  const GAPS = { phone: "Your phone number", email: "Your email", address: "Your address", hours: "Your opening hours" };
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
  const used = (code) => Object.keys(FONTS).filter((f) => new RegExp(`(?:font-family:|[\\d.)a-z] )${f}\\b`).test(code) || code.includes(`${f},`));
  const face = (f, src) => `@font-face{font-family:${f};src:url(${src}) format("woff2");font-weight:${FONTS[f][1]};font-display:swap${f === "Archivo" ? ";font-stretch:125%" : ""}}`;
  /** Puts in what the person told us, wherever Infi left a gap for it. */
  const fill = (code, details) => Object.entries(details || {}).reduce((c, [k, v]) => GAPS[k] ? c.replaceAll(new RegExp(`<(p|span) class="todo">${GAPS[k]}</\\1>`, "g"), (_, tag) => `<${tag}>${esc(v)}</${tag}>`) : c, code);
  const gaps = (code) => Object.entries(GAPS).filter(([, words]) => code.includes(`class="todo">${words}`)).map(([k]) => k);
  const titles = (code) => Object.fromEntries([...(code.match(/<nav>[\s\S]*?<\/nav>/)?.[0] || "").matchAll(/<a href="([a-z0-9-]+\.html)">([^<]+)<\/a>/g)].map((m) => [m[1], m[2]]).filter(([f]) => f !== "index.html"));
  const TODO = ".todo{outline:2px dashed;outline-offset:6px;opacity:.75}@media(prefers-reduced-motion:reduce){*{animation-duration:.01s!important;animation-iteration-count:1!important}}";
  const extra = (code, src) => `<style>\n${used(code).map((f) => face(f, src(FONTS[f][0]))).join("\n")}\n${TODO}\n</style>\n`;
  /** One finished page: the homepage as written, or its frame around another <main>. */
  function page(site, file, src) {
    let code = site.code;
    if (file !== "index.html" && site.mains?.[file]) {
      const open = code.indexOf("<main>"), close = code.indexOf("</main>") + 7;
      code = code.slice(0, open) + site.mains[file] + code.slice(close).replace(/<script>[\s\S]*?<\/script>\n?/g, "");
      code = code.replace(/<title>/, `<title>${esc(titles(site.code)[file] || "")} | `);
    }
    return fill(code, site.details).replace("</head>", extra(code, src) + "</head>");
  }
  function files(site) {
    const out = { "index.html": page(site, "index.html", (f) => `fonts/${f}.woff2`) };
    for (const f of Object.keys(site.mains || {})) out[f] = page(site, f, (x) => `fonts/${x}.woff2`);
    return out;
  }
  const fonts = (site) => used(site.code).map((f) => FONTS[f][0]);
  const loaded = {};
  /** The fonts as text, because the sealed preview can't fetch anything. */
  async function ready() {
    await Promise.all(Object.values(FONTS).map(async ([f]) => {
      if (loaded[f]) return;
      const blob = await (await fetch(`/fonts/${f}.woff2`)).blob();
      loaded[f] = await new Promise((done) => { const r = new FileReader(); r.onload = () => done(r.result); r.readAsDataURL(blob); });
    }));
  }
  const HELPER = `<script>addEventListener("click",(e)=>{const a=e.target.closest("a");if(!a)return;const to=a.getAttribute("href")||"";if(to[0]==="#"){e.preventDefault();document.getElementById(to.slice(1))?.scrollIntoView({behavior:"smooth"});}else{e.preventDefault();parent.postMessage({to},"*");}});addEventListener("scroll",()=>parent.postMessage({at:scrollY},"*"),{passive:true});addEventListener("message",(e)=>{if(e.source===parent&&e.data.y)scrollTo(0,e.data.y);});<\/script>`;
  const preview = (site, file) => page(site, file, (f) => loaded[f] || "").replace(/<body>/, "<body>" + HELPER);
  /** What can already be shown of a page that is still being written: every finished part. */
  function soFar(code) {
    const at = Math.max(code.lastIndexOf("</section>") + 10, code.lastIndexOf("</nav>") + 6, code.lastIndexOf("</footer>") + 9);
    return code.includes("</style>") && at > 20 ? code.slice(0, at) + "\n</main></body></html>" : "";
  }
  /** One line of code as coloured pieces. */
  function line(text) {
    const row = document.createElement("span"); row.className = "ln"; let last = 0;
    for (const m of text.matchAll(/(<\/?[a-zA-Z][\w-]*|\/?>)|("[^"]*"|'[^']*'|`[^`]*`)|(#[0-9a-fA-F]{3,8}\b)|(@[\w-]+|--[\w-]+|\b(?:const|let|for|if|new|return|function)\b)|([a-z-]+)(?=:)/g)) {
      row.append(text.slice(last, m.index)); last = m.index + m[0].length;
      const bit = document.createElement("i"); bit.className = ["tg", "st", "nu", "kw", "pr"][m.slice(1).findIndex((x) => x !== undefined)]; bit.textContent = m[0]; row.append(bit);
    }
    row.append(text.slice(last)); return row;
  }
  return { page, files, fonts, ready, preview, soFar, line, titles, gaps, fill };
})();
if (typeof module !== "undefined") module.exports = Written;
