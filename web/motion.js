"use strict";
/* Everything that moves on a website made by Infi: the drawn scenes, the sideways scroll, and parts that rise into view. No libraries. */
const Motion = (() => {
  const TAU = Math.PI * 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t;
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const random = (seed) => () => ((seed = Math.imul(seed ^ (seed >>> 15), 1 | seed) + 0x6D2B79F5 | 0) >>> 0) / 4294967296;
  const parts = (c) => { const d = document.createElement("canvas").getContext("2d"); d.fillStyle = c; const h = d.fillStyle; return [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)); };
  const mix = (a, b, t) => { const x = parts(a), y = parts(b); return "#" + x.map((v, i) => Math.round(lerp(v, y[i], t)).toString(16).padStart(2, "0")).join(""); };
  const fade = (c, a) => `rgba(${parts(c).join(",")},${a})`;

  /* Each scene gets the canvas and returns draw(t, pointer, scroll). t is in seconds. */
  const scenes = {
    /* Discs flying past, as if you travel through them. */
    tunnel(s) {
      const n = 9, word = (s.word + "   ").toUpperCase();
      const skin = (i) => i % 4 === 1 ? [s.hot, mix(s.bg, s.hot, .34)] : i % 2 ? [mix(s.bg, s.ink, .42), mix(s.bg, s.ink, .13)] : [mix(s.bg, s.ink, .3), mix(s.bg, s.ink, .07)];
      const skins = Array.from({ length: 4 }, (_, i) => skin(i));
      return (t, p) => {
        const { g, w, h } = s, cx = w * (s.inner ? .6 : .56) + p.x * w * .05, cy = h * .46 + p.y * h * .05, base = Math.max(w, h) * .3;
        const go = t * .085 * s.speed;
        for (let k = n - 1; k >= 0; k--) {
          const at = (k + 1 - go % 1) / n, z = .14 + at * 5.4, i = ((k + Math.floor(go)) % 4 + 4) % 4, r = base / z;
          if (r > Math.max(w, h) * 1.9) continue;
          const x = cx + (w / 2 - cx) * (1 - 1 / z) * .12, seen = clamp((1 - at) * 6, 0, 1) * clamp(z * 3.2 - .5, 0, 1), [edge, body] = skins[i];
          g.globalAlpha = seen; g.lineCap = "butt";
          g.strokeStyle = body; g.lineWidth = r * .42; g.beginPath(); g.arc(x, cy, r * .78, 0, TAU); g.stroke();
          g.strokeStyle = edge; g.lineWidth = r * .035; for (const q of [.99, .575]) { g.beginPath(); g.arc(x, cy, r * q, 0, TAU); g.stroke(); }
          if (r > 60) {
            g.fillStyle = edge; g.font = `800 ${r * .19}px ${s.face}`; g.textAlign = "center"; g.textBaseline = "middle";
            const turn = go * .5 + i * 1.4, step = .155;
            for (const half of [0, Math.PI]) for (let c = 0; c < Math.min(word.trim().length, 14); c++) {
              const a = turn + half + (c - word.trim().length / 2) * step * 1.08;
              g.save(); g.translate(x + Math.cos(a) * r * .78, cy + Math.sin(a) * r * .78); g.rotate(a + Math.PI / 2); g.fillText(word[c], 0, 0); g.restore();
            }
          }
        }
        g.globalAlpha = 1;
      };
    },
    /* A length of silk, drawn as many fine threads. */
    ribbon(s) {
      return (t, p) => {
        const { g, w, h } = s, lines = s.inner ? 46 : 84, v = t * .22 * s.speed;
        for (let i = 0; i < lines; i++) {
          const u = i / lines, fold = Math.sin(u * 5 + v * 2);
          g.strokeStyle = fade(mix(s.hot, s.dark ? "#ffffff" : s.ink, clamp(fold * .5, 0, .55)), .16 + .62 * (fold * .5 + .5));
          g.lineWidth = 1.1 + 1.5 * (fold * .5 + .5); g.beginPath();
          for (let k = 0; k <= 46; k++) {
            const q = k / 46, x = (q * 1.3 - .15) * w;
            const twist = Math.sin(q * 3.6 + v + p.x * .6), y = h * ((w < 760 && !s.inner ? .74 : .52) + (w < 760 && !s.inner ? .1 : .2) * Math.sin(q * 4.4 - v * 1.3) + .07 * Math.sin(q * 9 + v * 2)) + (u - .5) * h * .56 * twist + Math.sin(q * 6 + u * 3 + v) * h * .035 + p.y * 24;
            k ? g.lineTo(x, y) : g.moveTo(x, y);
          }
          g.stroke();
        }
      };
    },
    /* A cup from above, still turning after the stir. */
    steam(s) {
      const r = random(s.seed * 97 + 5), puffs = Array.from({ length: 16 }, () => [r(), r(), r(), r()]);
      return (t, p) => {
        const { g, w, h } = s, R = Math.min(w * .42, h * .5) * (s.inner ? .84 : 1), cx = w * (s.inner ? .56 : w < 760 ? .6 : .72) + p.x * 26, cy = h * (w < 760 && !s.inner ? .3 : .5) + p.y * 26, v = t * .35 * s.speed;
        const plate = s.dark ? mix(s.bg, s.ink, .16) : "#ffffff", cup = s.dark ? mix(s.bg, s.ink, .88) : mix(s.bg, s.ink, .09), tea = mix(s.hot, "#1c0d06", .58), foam = mix(s.hot, "#fff3df", .7);
        const disc = (q, c) => { g.fillStyle = c; g.beginPath(); g.arc(cx, cy, R * q, 0, TAU); g.fill(); };
        g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = R * .16; g.shadowOffsetY = R * .07; disc(1, plate); g.shadowBlur = g.shadowOffsetY = 0;
        g.strokeStyle = fade(s.hot, .8); g.lineWidth = R * .012; g.beginPath(); g.arc(cx, cy, R * .94, 0, TAU); g.stroke();
        g.save(); g.translate(cx, cy); g.rotate(.5); g.strokeStyle = cup; g.lineWidth = R * .09; g.beginPath(); g.ellipse(R * .74, 0, R * .17, R * .13, 0, 0, TAU); g.stroke(); g.restore();
        disc(.68, cup); disc(.6, tea);
        g.save(); g.beginPath(); g.arc(cx, cy, R * .6, 0, TAU); g.clip(); g.lineCap = "round";
        for (let arm = 0; arm < 3; arm++) {
          for (let k = 0; k < 70; k++) {
            const q = k / 70, a = arm * TAU / 3 + q * 7.5 - v * (1.6 - q), d = q * R * .56, a2 = a + 7.5 / 70, d2 = (k + 1) / 70 * R * .56;
            g.strokeStyle = fade(foam, .82 * (1 - q * .72)); g.lineWidth = R * (.085 * Math.sin(q * Math.PI) + .008);
            g.beginPath(); g.moveTo(cx + Math.cos(a) * d, cy + Math.sin(a) * d); g.lineTo(cx + Math.cos(a2) * d2, cy + Math.sin(a2) * d2); g.stroke();
          }
        }
        g.restore();
        for (const [a, b, c, d] of puffs) {
          const life = (t * .07 * s.speed * (.6 + b) + a) % 1, x = cx + (c - .5) * R * .9 + Math.sin(life * 5 + d * 9) * R * .2, y = cy - life * R * 1.25, z = R * (.16 + life * .4);
          const q = g.createRadialGradient(x, y, 0, x, y, z); q.addColorStop(0, `rgba(255,255,255,${.13 * Math.sin(life * Math.PI)})`); q.addColorStop(1, "rgba(255,255,255,0)");
          g.fillStyle = q; g.fillRect(x - z, y - z, z * 2, z * 2);
        }
      };
    },
    /* Wooden-toy shapes that fall, bounce and run from the pointer. */
    shapes(s) {
      const r = random(s.seed * 31 + 7), tones = [s.hot, mix(s.hot, s.ink, .72), mix(s.hot, "#ffffff", s.dark ? .55 : .35), mix(s.hot, "#2447d8", .7), mix(s.hot, "#0f9d6b", .75)];
      const all = Array.from({ length: s.inner ? 8 : 17 }, (_, i) => ({ x: r(), y: -r() * 1.4, vx: (r() - .5) * .2, vy: 0, a: r() * TAU, va: (r() - .5) * 2, z: .05 + r() * .055, k: i % 5, c: tones[i % 5] }));
      let last = 0;
      const shape = (g, k, z) => {
        g.beginPath();
        if (k === 0) g.arc(0, 0, z, 0, TAU);
        else if (k === 1) g.roundRect(-z * .88, -z * .88, z * 1.76, z * 1.76, z * .28);
        else if (k === 2) { g.arc(0, z * .4, z * 1.05, Math.PI, 0); g.closePath(); }
        else if (k === 3) for (let i = 0; i < 10; i++) { const q = i % 2 ? z * .55 : z * 1.12, a = i * TAU / 10 - Math.PI / 2; g.lineTo(Math.cos(a) * q, Math.sin(a) * q); }
        else { g.arc(0, 0, z, 0, TAU); g.arc(0, 0, z * .46, 0, TAU, true); }
        g.fill();
      };
      const step = (dt, p) => {
        const { w, h } = s, m = w < 760 && !s.inner ? h * .62 : Math.max(w * .8, h);
        for (const b of all) {
          const z = b.z * m;
          b.vy += 1.15 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.a += b.va * dt;
          const X = b.x * w, Y = b.y * h, dx = X - p.px, dy = Y - p.py, d = Math.hypot(dx, dy);
          if (d < z + 90 && d > 0 && p.on) { b.vx += dx / d * 2.4 * dt * 3; b.vy += dy / d * 3.4 * dt * 3; }
          if (Y > h - z) { b.y = (h - z) / h; if (b.vy > 0) b.vy *= -.56; b.vx *= .985; b.va = b.vx * w / z; if (Math.abs(b.vy) < .09) b.vy = 0; }
          if (X < z || X > w - z) { b.x = clamp(X, z, w - z) / w; b.vx *= -.8; }
          b.vx = clamp(b.vx, -1.2, 1.2); b.vy = clamp(b.vy, -2.2, 2.2);
        }
        for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) {
          const a = all[i], b = all[j], dx = (b.x - a.x) * w, dy = (b.y - a.y) * h, d = Math.hypot(dx, dy) || 1, need = (a.z + b.z) * m * .97;
          if (d < need) { const q = (need - d) / 2 / d; a.x -= dx * q / w; b.x += dx * q / w; a.y -= dy * q / h; b.y += dy * q / h; const hit = ((b.vx - a.vx) * dx + (b.vy - a.vy) * dy) / d; if (hit < 0) { a.vx += hit * dx / d * .7; a.vy += hit * dy / d * .7; b.vx -= hit * dx / d * .7; b.vy -= hit * dy / d * .7; } }
        }
      };
      return (t, p) => {
        const { g, w, h } = s, m = w < 760 && !s.inner ? h * .62 : Math.max(w * .8, h), dt = clamp((t - last) * s.speed, 0, .034);
        if (!last) for (let i = 0; i < 260; i++) step(.02, { on: false });
        last = t; step(dt, p);
        if (t % 9 < dt && s.speed) for (const b of all) b.vy = -.75 - b.z * 5;
        for (const b of all) { g.save(); g.translate(b.x * w, b.y * h); g.rotate(b.a); g.fillStyle = b.c; shape(g, b.k, b.z * m); g.restore(); }
      };
    },
    /* Glossy beads drifting around each other. */
    pearls(s) {
      const r = random(s.seed * 53 + 3), all = Array.from({ length: s.inner ? 7 : 15 }, (_, i) => ({ a: r() * TAU, d: .14 + r() * .42, z: r(), y: r() - .5, q: i ? .045 + r() * .085 : .2, k: i % 3 }));
      const base = s.dark ? mix(s.bg, "#ffffff", .84) : "#ffffff", tones = [base, mix(base, s.hot, .3), s.hot];
      return (t, p) => {
        const { g, w, h } = s, m = Math.min(w, h * 1.25), cx = w * (s.inner ? .55 : w < 760 ? .6 : .76), cy = h * (s.inner ? .5 : w < 760 ? .72 : .54), v = t * .13 * s.speed;
        const at = all.map((b) => { const a = b.a + v * (1.3 - b.d), z = Math.sin(a) * .5 + .5; return { ...b, x: cx + Math.cos(a) * b.d * m * (w < 760 ? 1 : .8) + p.x * 46 * z, Y: cy + b.y * m * .8 + Math.sin(a * 1.7 + v) * m * .06 + p.y * 46 * z, near: z, R: b.q * m * (.62 + z * .7) }; }).sort((a, b) => a.near - b.near);
        for (const b of at) {
          const c = tones[b.k], G = g.createRadialGradient(b.x - b.R * .36, b.Y - b.R * .42, b.R * .04, b.x, b.Y, b.R);
          G.addColorStop(0, "#ffffff"); G.addColorStop(.22, mix(c, "#ffffff", .5)); G.addColorStop(.66, c); G.addColorStop(.93, mix(c, s.dark ? "#000000" : s.hot, .42)); G.addColorStop(1, mix(c, "#ffffff", .12));
          g.globalAlpha = .5 + b.near * .5; g.shadowColor = fade(s.dark ? "#000000" : mix(s.hot, "#000000", .3), .3); g.shadowBlur = b.R * .5; g.shadowOffsetY = b.R * .28;
          g.fillStyle = G; g.beginPath(); g.arc(b.x, b.Y, b.R, 0, TAU); g.fill();
        }
        g.globalAlpha = 1; g.shadowBlur = g.shadowOffsetY = 0;
      };
    },
    /* Hills in layers, with a low sun. */
    landscape(s) {
      const r = random(s.seed * 71 + 9), waves = Array.from({ length: 6 }, () => [r() * 9, r() * 9, r() * 9]);
      return (t, p, sc) => {
        const { g, w, h } = s, v = t * .02 * s.speed, sky = g.createLinearGradient(0, 0, 0, h);
        const top = s.dark ? s.bg : mix(s.bg, s.hot, .1), low = mix(s.bg, s.hot, s.dark ? .4 : .42);
        sky.addColorStop(0, top); sky.addColorStop(.72, low); g.fillStyle = sky; g.fillRect(0, 0, w, h);
        const R = Math.min(w, h) * .17, sx = w * (s.inner ? .62 : .7) + p.x * 14, sy = h * (w < 760 && !s.inner ? .6 : .43) + sc * h * .22 + Math.sin(t * .12 * s.speed) * h * .015;
        const glow = g.createRadialGradient(sx, sy, R * .5, sx, sy, R * 3.4); glow.addColorStop(0, fade(s.dark ? mix(s.hot, "#ffffff", .5) : "#ffffff", .55)); glow.addColorStop(1, fade("#ffffff", 0));
        g.fillStyle = glow; g.fillRect(0, 0, w, h); g.fillStyle = s.dark ? mix(s.hot, "#fff4de", .72) : "#fffaf0"; g.beginPath(); g.arc(sx, sy, R, 0, TAU); g.fill();
        for (let i = 0; i < 6; i++) {
          const q = i / 5, [a, b, c] = waves[i], y0 = h * (w < 760 && !s.inner ? .66 + q * .27 : .5 + q * .4) - sc * h * .1 * q, tall = h * (.15 - q * .05), dx = v * (1 + q * 4) + p.x * .05 * (1 + q * 2);
          g.fillStyle = mix(low, s.dark ? mix(s.bg, s.hot, .05) : mix(s.hot, "#0d1a16", .62), .14 + q * .82); g.beginPath(); g.moveTo(0, h);
          for (let x = 0; x <= w + 12; x += 12) { const u = x / Math.max(w, 900) * 3 + dx; g.lineTo(x, y0 - tall * (Math.sin(u * 1.1 + a) * .6 + Math.sin(u * 2.7 + b) * .28 + Math.abs(Math.sin(u * 4.3 + c)) * .16 * (1 - q))); }
          g.lineTo(w, h); g.fill();
        }
        g.strokeStyle = fade(s.ink, .65); g.lineWidth = 2; g.lineCap = "round";
        for (let i = 0; i < 5; i++) { const x = (i * .037 + .16 + t * .013 * s.speed) % 1.2 * w - w * .1, y = h * (.27 + (i * 37 % 11) / 150) + Math.sin(t + i) * 5, f = 4 + Math.sin(t * 5 * s.speed + i * 2) * 4; g.beginPath(); g.moveTo(x - 9, y - f); g.quadraticCurveTo(x - 3, y - f * .2, x, y); g.quadraticCurveTo(x + 3, y - f * .2, x + 9, y - f); g.stroke(); }
      };
    },
    /* A small city that keeps building itself. */
    blocks(s) {
      const r = random(s.seed * 41 + 1), n = s.inner ? 7 : 10, tall = Array.from({ length: n * n }, () => [r(), r(), r()]);
      return (t, p) => {
        const { g, w, h } = s, u = Math.min(w, h * 1.3) / n * (s.inner ? .62 : .66), cx = w * (s.inner ? .56 : w < 760 ? .55 : .7) + p.x * 24, cy = h * (w < 760 && !s.inner ? .22 : .32) + p.y * 18, v = t * .5 * s.speed;
        const wall = s.dark ? mix(s.bg, s.ink, .22) : mix(s.bg, "#ffffff", .7);
        const quad = (c, pts) => { g.fillStyle = c; g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fill(); };
        for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
          const [q, z, c] = tall[a * n + b]; if (c < .13) continue;
          const wave = Math.sin((a + b) * .55 - v + z * 2) * .5 + .5, H = u * (.18 + q * q * 3.4 * (.35 + .65 * wave)), x = cx + (a - b) * u * .87, y = cy + (a + b) * u * .5, e = u * .8, hot = q > .8;
          const top = hot ? s.hot : wall, L = mix(top, "#000000", s.dark ? .34 : .12), R = mix(top, "#000000", s.dark ? .56 : .25);
          quad(L, [[x - e * .87, y - H], [x, y + e * .5 - H], [x, y + e * .5], [x - e * .87, y]]); quad(R, [[x + e * .87, y - H], [x, y + e * .5 - H], [x, y + e * .5], [x + e * .87, y]]); quad(top, [[x, y - e * .5 - H], [x + e * .87, y - H], [x, y + e * .5 - H], [x - e * .87, y - H]]);
        }
      };
    },
    /* The business's own words, sliding past in both directions. */
    type(s) {
      const list = s.words.filter(Boolean); if (!list.length) list.push(s.word);
      return (t, p, sc) => {
        const { g, w, h } = s, rows = s.inner ? 4 : 5, size = h / rows * 1.02; g.save(); g.translate(w / 2, h / 2); g.rotate(-.1 + p.x * .015); g.translate(-w / 2, -h / 2);
        g.font = `${s.weight} ${size}px ${s.face}`; g.textBaseline = "middle"; g.textAlign = "left";
        for (let i = -1; i <= rows; i++) {
          const k = (i + 1 + s.seed) % list.length, text = list[k].toUpperCase() + "   ", W = Math.max(40, g.measureText(text).width), dir = i % 2 ? 1 : -1;
          let x = ((t * 34 * s.speed * (1 + (i & 1) * .4) + sc * 420 + i * 190) * dir) % W; if (x > 0) x -= W;
          g.fillStyle = i === (rows >> 1) - (s.inner ? 0 : 1) ? (s.inner ? s.hot : mix(s.bg, s.hot, .34)) : mix(s.inner ? s.under : s.bg, s.ink, s.dark ? .13 : .1);
          for (; x < w * 1.15; x += W) g.fillText(text, x - w * .05, (i + .5) * h / rows * 1.04);
        }
        g.restore();
      };
    },
    /* A cloud of points that keeps becoming something else. */
    orbit(s) {
      const N = s.inner ? 620 : 1500, forms = [
        (i) => { const y = 1 - 2 * (i + .5) / N, a = i * 2.39996, q = Math.sqrt(1 - y * y); return [Math.cos(a) * q, y, Math.sin(a) * q]; },
        (i) => { const a = i / N * TAU * 21, b = i / N * TAU, q = .74 + .3 * Math.cos(a); return [Math.cos(b) * q, .3 * Math.sin(a), Math.sin(b) * q]; },
        (i) => { const n = Math.ceil(Math.sqrt(N)), x = i % n / n * 2.4 - 1.2, z = Math.floor(i / n) / n * 2.4 - 1.2; return [x, .22 * Math.sin(x * 4) * Math.cos(z * 4), z]; },
        (i) => { const q = i / N, a = q * TAU * 5 + (i & 1) * Math.PI; return [Math.cos(a) * .46, q * 2.1 - 1.05, Math.sin(a) * .46]; }].map((f) => Array.from({ length: N }, (_, i) => f(i)));
      const cool = mix(s.hot, s.ink, .72);
      return (t, p) => {
        const { g, w, h } = s, R = Math.min(w * .42, h * .42), cx = w * (s.inner ? .55 : w < 760 ? .58 : .7), cy = h * (w < 760 && !s.inner ? .34 : .5), k = t * .13 * Math.max(.3, s.speed) + s.seed, a = forms[Math.floor(k) % 4], b = forms[(Math.floor(k) + 1) % 4];
        const q = clamp((k % 1 - .5) * 2.4, 0, 1), e = q * q * (3 - 2 * q), ry = t * .22 * s.speed + p.x * .8, rx = .42 + p.y * .5, [cs, sn, cX, sX] = [Math.cos(ry), Math.sin(ry), Math.cos(rx), Math.sin(rx)];
        for (let i = 0; i < N; i++) {
          const m = clamp(e * 1.6 - i / N * .6, 0, 1), x = lerp(a[i][0], b[i][0], m), y = lerp(a[i][1], b[i][1], m), z = lerp(a[i][2], b[i][2], m), X = x * cs - z * sn, Z = x * sn + z * cs, Y = y * cX - Z * sX, D = y * sX + Z * cX, f = 2.6 / (3 + D);
          g.globalAlpha = clamp(.95 - (D + 1) * .36, .12, 1); g.fillStyle = i % 5 ? s.hot : cool; const d = (s.inner ? 1.5 : 2.1) * f * (i % 5 ? 1 : 1.5); g.beginPath(); g.arc(cx + X * R * f * 1.15, cy + Y * R * f * 1.15, d, 0, TAU); g.fill();
        }
        g.globalAlpha = 1;
      };
    },
    /* One big bloom opening, with petals coming loose. */
    petals(s) {
      const r = random(s.seed * 17 + 11), loose = Array.from({ length: s.inner ? 9 : 22 }, () => [r(), r(), r(), r()]), tones = [s.hot, mix(s.hot, "#ffffff", .42), mix(s.hot, "#ffffff", .7), mix(s.hot, "#5a0b2e", .4)];
      const petal = (g, L, W) => { g.beginPath(); g.moveTo(0, 0); g.bezierCurveTo(W, -L * .25, W * .95, -L * .95, 0, -L); g.bezierCurveTo(-W * .95, -L * .95, -W, -L * .25, 0, 0); g.fill(); };
      return (t, p, sc) => {
        const { g, w, h } = s, R = Math.min(w * .4, h * .5), cx = w * (s.inner ? .58 : w < 760 ? .62 : .72) + p.x * 20, cy = h * (w < 760 && !s.inner ? .3 : .5) + p.y * 20, v = t * s.speed, open = .84 + .1 * Math.sin(v * .35) + sc * .3, n = 58;
        for (let i = n; i > 0; i--) { const q = i / n, a = i * 2.39996 + v * .035, d = R * .62 * Math.sqrt(q) * open; g.save(); g.translate(cx + Math.cos(a) * d * .55, cy + Math.sin(a) * d * .55); g.rotate(a + Math.PI / 2 + Math.sin(v * .5 + i) * .03); g.fillStyle = mix(tones[i % 3], tones[3], (1 - q) * .62); g.shadowColor = "rgba(40,0,20,.2)"; g.shadowBlur = 14; petal(g, R * (.2 + q * .5), R * (.1 + q * .2)); g.restore(); }
        g.shadowBlur = 0;
        for (const [a, b, c, d] of loose) { const life = (v * .035 * (.6 + b) + a) % 1, x = ((c + Math.sin(life * 6 + d * 9) * .06 + life * .12) % 1.1) * w, y = (life * 1.2 - .1) * h, z = 9 + d * 19; g.save(); g.translate(x, y); g.rotate(life * 9 * (d - .5) + a * 6); g.scale(1, .35 + .65 * Math.abs(Math.sin(life * 11 + b * 7))); g.fillStyle = fade(tones[Math.floor(c * 3)], .9); petal(g, z * 1.7, z * .8); g.restore(); }
      };
    },
  };

  let live = [], watch, frame = 0, pointer = { x: 0, y: 0, tx: 0, ty: 0, mx: -999, my: -999 }, clock = 0, before = 0, off = [];
  const SPEED = { calm: .45, lively: 1, cinematic: 1.55 };
  function setup(canvas, speed) {
    const css = getComputedStyle(document.documentElement), val = (n) => css.getPropertyValue(n).trim();
    const under = getComputedStyle(canvas.parentElement).backgroundColor.match(/[\d.]+/g).map(Number), clear = under[3] === 0;
    const bg = val("--bg"), onHot = !clear && "#" + under.slice(0, 3).map((v) => Math.round(v).toString(16).padStart(2, "0")).join("") === val("--hot");
    const big = document.querySelector(".big"), face = big ? getComputedStyle(big).fontFamily : "sans-serif", weight = big ? getComputedStyle(big).fontWeight : 800;
    const lum = (c) => parts(c).reduce((a, v, i) => a + v * [.3, .59, .11][i], 0);
    const s = { canvas, g: canvas.getContext("2d"), word: canvas.dataset.word, words: canvas.dataset.words.split("|"), seed: +canvas.dataset.seed, inner: canvas.classList.contains("in") || !!canvas.closest(".editorial .hero"), speed, face, weight, bg, under: bg, ink: val("--ink"), hot: val("--hot"), seen: false, w: 0, h: 0 };
    if (onHot) { s.under = s.bg = val("--hot"); s.ink = val("--on"); s.hot = lum(s.ink) > 128 ? mix(s.bg, "#ffffff", .62) : mix(s.bg, "#000000", .6); }
    s.dark = lum(s.bg) < 128;
    s.size = () => { const b = canvas.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 1.75); s.w = b.width; s.h = b.height; const W = Math.round(b.width * d), H = Math.round(b.height * d); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; } s.d = d; };
    s.size(); s.draw = (scenes[canvas.dataset.scene] || scenes.type)(s); s.t = 20 + s.seed * 3;
    return s;
  }
  function paint(s, dt) {
    if (!s.w) { s.size(); if (!s.w) return; }
    const b = s.canvas.getBoundingClientRect(), near = { x: pointer.x, y: pointer.y, px: pointer.mx - b.left, py: pointer.my - b.top, on: pointer.mx > -999 };
    s.t += dt; s.g.setTransform(s.d, 0, 0, s.d, 0, 0); s.g.clearRect(0, 0, s.w, s.h);
    s.draw(s.t, near, clamp(-b.top / Math.max(1, b.height), 0, 1));
  }
  function scroll() {
    for (const row of document.querySelectorAll("[data-slide]")) {
      const box = row.closest(".slide"), b = box.getBoundingClientRect(), go = clamp(-b.top / Math.max(1, b.height - innerHeight), 0, 1);
      if (!still.matches) row.style.transform = `translate3d(${-go * (row.offsetWidth - innerWidth)}px,0,0)`;
    }
    for (const bar of document.querySelectorAll("[data-fill]")) { const b = bar.parentElement.getBoundingClientRect(); bar.style.setProperty("--done", still.matches ? 1 : clamp((innerHeight * .92 - b.top) / (innerHeight * .62), 0, 1)); }
  }
  function loop(now) {
    frame = requestAnimationFrame(loop);
    const dt = Math.min(.05, (now - before) / 1000 || 0); before = now;
    pointer.x += (pointer.tx - pointer.x) * .06; pointer.y += (pointer.ty - pointer.y) * .06;
    for (const s of live) if (s.seen) paint(s, dt);
  }
  function stop() { cancelAnimationFrame(frame); live = []; watch?.disconnect(); off.forEach((f) => f()); off = []; }
  function start() {
    stop();
    const on = (el, name, fn, o) => { el.addEventListener(name, fn, o); off.push(() => el.removeEventListener(name, fn, o)); };
    const root = document.documentElement, speed = SPEED[document.body.dataset.pace] || 1;
    root.classList.add("js"); document.body.classList.remove("go"); void document.body.offsetWidth; document.body.classList.add("go");
    watch = new IntersectionObserver((all) => all.forEach((e) => { const s = live.find((x) => x.canvas === e.target); if (s) s.seen = e.isIntersecting; else if (e.isIntersecting) e.target.classList.add("in"); }), { rootMargin: "0px 60px -4% 60px" });
    live = [...document.querySelectorAll("canvas.scene")].map((c) => setup(c, still.matches ? 0 : speed));
    live.forEach((s) => watch.observe(s.canvas)); document.querySelectorAll("[data-rise]").forEach((el) => watch.observe(el));
    on(window, "scroll", scroll, { passive: true });
    const size = new ResizeObserver(() => { live.forEach((s) => { s.size(); if (still.matches) paint(s, 0); }); scroll(); });
    live.forEach((s) => size.observe(s.canvas)); off.push(() => size.disconnect());
    on(window, "pointermove", (e) => { pointer.tx = e.clientX / innerWidth * 2 - 1; pointer.ty = e.clientY / innerHeight * 2 - 1; pointer.mx = e.clientX; pointer.my = e.clientY; }, { passive: true });
    on(document, "pointerleave", () => { pointer.mx = -999; });
    const menu = document.querySelector(".menu"); if (menu) on(menu, "click", () => menu.setAttribute("aria-expanded", menu.closest(".top").classList.toggle("open")));
    const form = document.querySelector("form[data-mail]"); if (form) on(form, "submit", (e) => { e.preventDefault(); const f = new FormData(form); if (form.dataset.mail) location.href = `mailto:${form.dataset.mail}?subject=${encodeURIComponent("Message from " + f.get("name"))}&body=${encodeURIComponent(f.get("text") + "\n\n" + f.get("name") + ", " + f.get("reach"))}`; });
    scroll();
    const draw = () => { live.forEach((s) => { const css = document.querySelector(".big"); if (css) s.face = getComputedStyle(css).fontFamily; paint(s, 0); }); };
    draw(); document.fonts?.ready.then(draw);
    if (!still.matches) { before = performance.now(); frame = requestAnimationFrame(loop); }
  }
  return { start, stop, scenes: Object.keys(scenes) };
})();
if (!document.documentElement.hasAttribute("data-stage")) Motion.start();
