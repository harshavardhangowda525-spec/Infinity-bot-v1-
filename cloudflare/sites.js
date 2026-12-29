// The websites Infi put online, each at /its-name/. They have an address of their own, away from the app and its data.
const KINDS = { html: "text/html", css: "text/css", js: "text/javascript" };
const gone = () => new Response("This website doesn't exist.", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8" } });

export default {
  async fetch(request, env) {
    const url = new URL(request.url), [, name, rest] = /^\/([a-z0-9-]{1,60})(\/.*)?$/.exec(url.pathname) || [];
    if (!name) return gone();
    if (!rest) return Response.redirect(`${url.origin}/${name}/`, 301);
    if (/^\/fonts\/[a-z]{1,30}\.woff2$/.test(rest)) return env.ASSETS.fetch(new URL(rest, url));
    const files = await env.SITES.get(`site/${name}`, "json"), file = rest.slice(1) || "index.html";
    if (!files || !Object.hasOwn(files, file)) return gone();
    return new Response(files[file], { headers: { "Content-Type": `${KINDS[file.split(".").pop()]}; charset=utf-8`, "Cache-Control": "public, max-age=60", "X-Content-Type-Options": "nosniff" } });
  },
};
