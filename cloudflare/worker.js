// Infinity on Cloudflare. The pages come straight from here. Infi itself runs in a container that only wakes when it is needed.
import { DurableObject } from "cloudflare:workers";

const POLICY = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'";
// Websites that Infi wrote run in a sealed frame: their scripts can't reach this app, its data or the internet.
const SEALED = "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; frame-src 'self'; frame-ancestors 'self'";
const PAGES = { "/": "/index.html", "/code": "/code.html" };
const FILE = /^(?:[a-z0-9-]{1,60}\.(?:html|css|js)|fonts\/[a-z]{1,30}\.woff2)$/;
const PORT = 80, SLEEP = 5 * 60 * 1000;
const json = (value, status = 200, headers = {}) => Response.json(value, { status, headers: { "Cache-Control": "no-store", ...headers } });

/** The computer Infi runs on. There is one, so there is never more than one to pay for. */
export class Infi extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    if (ctx.container?.running) ctx.blockConcurrencyWhile(() => ctx.container.setInactivityTimeout(SLEEP));
  }

  async fetch(request) {
    if (!this.ctx.container) return json({ error: "Infi's computer isn't switched on yet." }, 503);
    if (!await this.withinLimit()) return json({ error: "Infi has used all its hours for this month. You can raise the limit in the Cloudflare settings." }, 429);
    try {
      this.starting ??= this.wake().finally(() => { this.starting = undefined; });
      await this.starting;
      return await this.ctx.container.getTcpPort(PORT).fetch(request);
    } catch (error) {
      console.error(String(error));
      return json({ error: "Infi is still waking up. Please try again in a moment." }, 503);
    }
  }

  async wake() {
    const box = this.ctx.container;
    if (!box.running) box.start({ enableInternet: true, env: this.env.GITHUB_TOKEN ? { GITHUB_TOKEN: this.env.GITHUB_TOKEN } : {} });
    await box.setInactivityTimeout(SLEEP);
    for (let i = 0; ; i++) {
      try {
        const page = await box.getTcpPort(PORT).fetch("http://container/draft.html", { signal: AbortSignal.timeout(2000) });
        await page.body?.cancel();
        return;
      } catch (error) {
        if (i >= 150) throw error;
        await new Promise((done) => setTimeout(done, 300));
      }
    }
  }

  /** Counts the time the container is awake this month, so the bill can't run away. */
  async withinLimit() {
    const now = Date.now(), month = new Date(now).toISOString().slice(0, 7);
    let used = await this.ctx.storage.get("used");
    if (used?.month !== month) used = { month, awake: 0, last: 0 };
    if (used.awake > Number(this.env.HOURS_A_MONTH || 20) * 3600_000) return false;
    used.awake += Math.min(now - used.last, SLEEP);
    used.last = now;
    await this.ctx.storage.put("used", used);
    return true;
  }
}

const hex = (bytes) => [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
async function pass(env) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.PASSCODE), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode("infinity")));
}
const same = (a, b) => a.length === b.length && [...a].reduce((d, c, i) => d | c.charCodeAt(0) ^ b.charCodeAt(i), 0) === 0;

const DOOR = (wrong) => `<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Infinity</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;font:17px/1.5 system-ui,sans-serif;background:#f7f7f5;color:#161616}form{width:min(320px,86vw)}h1{font-size:30px;margin:0 0 18px}label{display:block;margin-bottom:8px}input,button{box-sizing:border-box;width:100%;font:inherit;padding:12px 14px;border-radius:12px;border:1px solid #888}button{margin-top:12px;background:#161616;color:#fff;border:0}p{color:#b00020}@media(prefers-color-scheme:dark){body{background:#141414;color:#f2f2f2}button{background:#f2f2f2;color:#141414}p{color:#ff8a9a}}</style>
<form method="post" action="/enter"><h1>Infinity</h1><label for="p">Passcode</label><input id="p" name="key" type="password" autocomplete="current-password" required autofocus><button>Open</button>${wrong ? '<p role="alert">That passcode isn\'t right.</p>' : ""}</form></html>`;
const door = (wrong) => new Response(DOOR(wrong), { status: 401, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'" } });

/** Lets the owner in. Gives back an answer to send, or nothing if they are already inside. */
async function atTheDoor(request, env, url) {
  if (!env.PASSCODE) return json({ error: "No passcode is set." }, 503);
  const wanted = await pass(env), cookie = /(?:^|; )infinity=([0-9a-f]{64})/.exec(request.headers.get("Cookie") || "")?.[1] || "";
  const key = url.pathname === "/enter" && request.method === "POST" ? String((await request.formData()).get("key") || "").trim() : url.searchParams.get("key");
  if (key !== null) {
    if (!same(await pass({ PASSCODE: key || " " }), wanted)) return door(true);
    return new Response(null, { status: 303, headers: { Location: url.pathname === "/code" ? "/code" : "/", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
      "Set-Cookie": `infinity=${wanted}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax` } });
  }
  if (same(cookie, wanted)) return null;
  return url.pathname.startsWith("/api/") ? json({ error: "Open Infinity again with your passcode." }, 401) : door(false);
}

/** Puts a finished website online, at an address of its own. */
async function publish(request, env) {
  const { name, files, project } = await request.json();
  if (!files || typeof files !== "object" || !files["index.html"] || Object.keys(files).length > 30) return json({ error: "There is no finished website to publish." }, 400);
  const kept = {};
  for (const [path, text] of Object.entries(files)) {
    if (!FILE.test(path)) return json({ error: "That website has a file I can't publish." }, 400);
    if (!path.startsWith("fonts/")) kept[path] = String(text).slice(0, 600_000);
  }
  let site = /^[a-z0-9-]{1,60}$/.test(project || "") && await env.SITES.get(`site/${project}`) !== null ? project : "";
  if (!site) site = `${String(name || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 32).replace(/-+$/, "") || "website"}-${hex(crypto.getRandomValues(new Uint8Array(3)))}`;
  await env.SITES.put(`site/${site}`, JSON.stringify(kept));
  return json({ project: site, address: `${env.SITES_ADDRESS}/${site}/` });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), stopped = await atTheDoor(request, env, url);
    if (stopped) return stopped;
    if (url.pathname.startsWith("/api/")) {
      const origin = request.headers.get("Origin");
      if (origin && origin !== url.origin) return json({ error: "Open Infinity at its own address." }, 403);
      if (request.method === "POST" && !/^application\/json\b/.test(request.headers.get("Content-Type") || "")) return json({ error: "Send JSON." }, 415);
      if (Number(request.headers.get("Content-Length") || 0) > 4_000_000) return json({ error: "That's too long." }, 413);
      if (url.pathname === "/api/accounts") return json({ publish: true, github: !!env.GITHUB_TOKEN });
      if (url.pathname === "/api/publish" && request.method === "POST") return publish(request, env);
      const inside = new Request(`http://container${url.pathname}${url.search}`, request);
      inside.headers.set("X-Forwarded-Host", url.host);
      inside.headers.delete("Cookie");
      return env.INFI.getByName("infi").fetch(inside);
    }
    const page = await env.ASSETS.fetch(new Request(new URL(PAGES[url.pathname] || url.pathname, url), { headers: request.headers }));
    const answer = new Response(page.body, page);
    answer.headers.set("Content-Security-Policy", url.pathname === "/draft.html" ? SEALED : POLICY);
    answer.headers.set("X-Content-Type-Options", "nosniff");
    answer.headers.set("Cache-Control", "no-cache");
    return answer;
  },
};
