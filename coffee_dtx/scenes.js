// COFFEE DTX — кинематографиялық монтаж. draw(t) әр кадрды салады.
// ---------------------------------------------------------------- helpers
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const oc = k => 1 - Math.pow(1 - k, 3);
const ioc = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const ob = k => { const c = 1.7; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const P = (t, a, d) => cl((t - a) / d);
const $ = id => document.getElementById(id);
const W = window.WORDS;
const T = i => W[i][0];
const TE = i => W[i][1];
const DUR = 35.77;
window.TOTAL_DUR = DUR;
function css(el, o) {
  if (o.o !== undefined) el.style.opacity = o.o;
  let tr = '';
  if (o.x !== undefined || o.y !== undefined) tr += `translate(${o.x || 0}px,${o.y || 0}px) `;
  if (o.rx !== undefined) tr += `perspective(1400px) rotateX(${o.rx}deg) `;
  if (o.ry !== undefined) tr += `perspective(1400px) rotateY(${o.ry}deg) `;
  if (o.r !== undefined) tr += `rotate(${o.r}deg) `;
  if (o.s !== undefined) tr += `scale(${o.s}) `;
  el.style.transform = tr;
  if (o.bl !== undefined) el.style.filter = o.bl > 0.05 ? `blur(${o.bl}px)` : 'none';
}
// in/out envelope: appear at a (dur din), disappear at b (dur dout)
function env(t, a, b, din = .35, dout = .25) {
  const i = P(t, a, din), o = 1 - P(t, b - dout, dout);
  return { i, o, v: Math.min(oc(i), o), on: t >= a && t < b };
}
// standard "pop" for an element
function pop(el, t, a, b, extra = {}) {
  const e = env(t, a, b, extra.din || .38, extra.dout || .22);
  el.style.visibility = e.on ? 'visible' : 'hidden';
  if (!e.on) return e;
  const s = lerp(.6, 1, ob(e.i)) * lerp(.9, 1, e.o) * (extra.s || 1);
  css(el, { o: e.v, x: extra.x || 0, y: (extra.y || 0) + (1 - oc(e.i)) * (extra.dy ?? 40), s, r: extra.r });
  return e;
}
function H(html) { const d = document.createElement('div'); d.innerHTML = html.trim(); return d.firstChild; }
function add(parent, html, style = '') { const e = H(html); if (style) e.style.cssText += style; parent.appendChild(e); return e; }

// ---------------------------------------------------------------- svg assets
const SV = {
  x: (c = '#ff4b5c', w = 16) => `<svg viewBox="0 0 100 100" width="100%" height="100%"><path d="M24 24L76 76M76 24L24 76" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/></svg>`,
  ok: (c = '#35e08a', w = 14) => `<svg viewBox="0 0 100 100" width="100%" height="100%"><path d="M22 54l18 18 40-42" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  plate: `<svg viewBox="0 0 400 400" width="100%" height="100%"><defs>
    <radialGradient id="pl1" cx="42%" cy="36%"><stop offset="0" stop-color="#fff"/><stop offset=".7" stop-color="#efe9f7"/><stop offset="1" stop-color="#c9bddd"/></radialGradient>
    <radialGradient id="pl2" cx="50%" cy="45%"><stop offset="0" stop-color="#fdfbff"/><stop offset="1" stop-color="#ddd3ee"/></radialGradient></defs>
    <circle cx="200" cy="200" r="192" fill="url(#pl1)"/><circle cx="200" cy="200" r="128" fill="url(#pl2)" stroke="#d4c8e8" stroke-width="5"/>
    <ellipse cx="150" cy="120" rx="60" ry="22" fill="#fff" opacity=".7" transform="rotate(-30 150 120)"/></svg>`,
  fork: `<svg viewBox="0 0 60 300" width="100%" height="100%"><defs><linearGradient id="mt" x1="0" x2="1"><stop offset="0" stop-color="#bfb6d1"/><stop offset=".45" stop-color="#fff"/><stop offset="1" stop-color="#a99fc0"/></linearGradient></defs><g fill="url(#mt)"><rect x="8" y="0" width="9" height="84" rx="4.5"/><rect x="25.5" y="0" width="9" height="84" rx="4.5"/><rect x="43" y="0" width="9" height="84" rx="4.5"/><path d="M8 70H52V90Q52 115 38 122V290Q38 300 30 300Q22 300 22 290V122Q8 115 8 90Z"/></g></svg>`,
  knife: `<svg viewBox="0 0 60 300" width="100%" height="100%"><path fill="url(#mt)" d="M22 0Q54 24 50 150L40 160V290Q40 300 31 300Q22 300 22 290Z"/></svg>`,
  drop: `<svg viewBox="0 0 200 230" width="100%" height="100%"><defs>
    <radialGradient id="dg" cx="38%" cy="55%" r="70%"><stop offset="0" stop-color="#fff1b8"/><stop offset=".35" stop-color="#ffcc4d"/><stop offset=".8" stop-color="#f08a1c"/><stop offset="1" stop-color="#b95a07"/></radialGradient></defs>
    <path d="M100 8C100 8 28 100 28 148a72 72 0 0 0 144 0C172 100 100 8 100 8Z" fill="url(#dg)"/>
    <ellipse cx="72" cy="140" rx="16" ry="30" fill="#fff" opacity=".65" transform="rotate(18 72 140)"/><circle cx="82" cy="190" r="7" fill="#fff" opacity=".5"/></svg>`,
  burger: `<svg viewBox="0 0 240 200" width="100%" height="100%"><defs>
    <linearGradient id="bn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc06a"/><stop offset="1" stop-color="#d9771d"/></linearGradient></defs>
    <path d="M20 92C20 40 70 12 120 12S220 40 220 92Z" fill="url(#bn)"/>
    <g fill="#fff6d8"><ellipse cx="80" cy="45" rx="7" ry="4"/><ellipse cx="120" cy="34" rx="7" ry="4"/><ellipse cx="160" cy="48" rx="7" ry="4"/><ellipse cx="105" cy="62" rx="7" ry="4"/><ellipse cx="145" cy="70" rx="7" ry="4"/></g>
    <path d="M14 98q15 14 30 0t30 0 30 0 30 0 30 0 30 0 30 0 18 0v12H14Z" fill="#5fd068"/>
    <path d="M30 104h180l-40 34z" fill="#ffd23f"/>
    <rect x="18" y="110" width="204" height="34" rx="17" fill="#6b3416"/>
    <path d="M22 150h196v18q0 20-30 20H52q-30 0-30-20Z" fill="url(#bn)"/></svg>`,
  donut: `<svg viewBox="0 0 220 220" width="100%" height="100%"><defs>
    <radialGradient id="dn" cx="40%" cy="35%"><stop offset="0" stop-color="#ffd9a0"/><stop offset="1" stop-color="#d98a3a"/></radialGradient></defs>
    <circle cx="110" cy="110" r="100" fill="url(#dn)"/>
    <path d="M110 22c50 0 86 34 86 80 0 14-10 12-16 20s-6 20-18 18-14-14-24-10-16 16-30 14-14-14-26-16-20 8-30 2 0-18-8-26-18-4-20-14c0-38 36-68 86-68Z" fill="#ff7eb6"/>
    <circle cx="110" cy="104" r="34" fill="#2a1456"/>
    <g stroke-width="7" stroke-linecap="round"><path d="M70 60l12 6" stroke="#fff"/><path d="M140 52l10-8" stroke="#ffd23f"/><path d="M160 92l12 4" stroke="#7de0ff"/><path d="M62 108l-6 12" stroke="#ffd23f"/><path d="M96 50l8-10" stroke="#7de0ff"/><path d="M150 136l10 8" stroke="#fff"/><path d="M80 142l-12 4" stroke="#7de0ff"/></g></svg>`,
  bolt: `<svg viewBox="0 0 120 200" width="100%" height="100%"><defs><linearGradient id="bl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff3b0"/><stop offset=".5" stop-color="#ffc54d"/><stop offset="1" stop-color="#ff8a3d"/></linearGradient></defs><path d="M72 4L10 116h44L38 196l72-118H64Z" fill="url(#bl)"/></svg>`,
  loop: (c = '#ffc54d') => `<svg viewBox="0 0 120 120" width="100%" height="100%"><g fill="none" stroke="${c}" stroke-width="12" stroke-linecap="round"><path d="M98 50A40 40 0 0 0 26 40"/><path d="M22 70A40 40 0 0 0 94 80"/></g><path d="M14 22v26h26" fill="none" stroke="${c}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path d="M106 98V72H80" fill="none" stroke="${c}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  flag: `<svg viewBox="0 0 120 160" width="100%" height="100%"><rect x="14" y="6" width="9" height="150" rx="4" fill="#fff"/><path d="M23 10h80l-18 26 18 26H23Z" fill="#35e08a"/><g fill="#0b2a19" opacity=".35"><rect x="23" y="10" width="20" height="17"/><rect x="63" y="10" width="20" height="17"/><rect x="43" y="27" width="20" height="17"/><rect x="23" y="44" width="20" height="18"/><rect x="63" y="44" width="20" height="18"/></g></svg>`,
  arrowUp: `<svg viewBox="0 0 200 300" width="100%" height="100%"><defs><linearGradient id="au" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#ff8a3d" stop-opacity="0"/><stop offset=".5" stop-color="#ffc54d"/><stop offset="1" stop-color="#fff3b0"/></linearGradient></defs><path d="M100 0L190 100H130V300H70V100H10Z" fill="url(#au)"/></svg>`,
  chev: `<svg viewBox="0 0 120 70" width="100%" height="100%"><path d="M14 14l46 42 46-42" fill="none" stroke="#ffc54d" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  send: `<svg viewBox="0 0 100 100" width="100%" height="100%"><path d="M50 78V26M28 46l22-22 22 22" fill="none" stroke="#fff" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
};
const CAN = `<div style="position:relative;width:120px;height:170px">
  <div style="position:absolute;inset:14px 0 0 0;border-radius:14px/10px;background:linear-gradient(90deg,#2e1560,#8a5ae0 38%,#5a2ca0 70%,#2a1250)"></div>
  <div style="position:absolute;left:0;right:0;top:0;height:28px;border-radius:50%;background:linear-gradient(#b99af0,#6d43c0)"></div>
  <div style="position:absolute;left:28px;top:48px;width:64px;height:64px;border-radius:50%;background:radial-gradient(circle at 40% 40%,#ffb45e,#c8601c);box-shadow:0 0 0 4px #2a1250"></div>
  <div style="position:absolute;left:0;right:0;top:122px;text-align:center;color:#fff;font:800 17px D;letter-spacing:1px;line-height:1.05">COFFEE<br>DTX</div></div>`;

// ---------------------------------------------------------------- timeline blocks
const B = [
  { a: 0, type: 'full', zoom: [[0, 1.34], [.6, 1.12], [T(4), 1.12], [T(4) + .3, 1.22], [T(7), 1.24], [3.4, 1.28]] },
  { a: T(8) - .1, type: 'split', side: 1 },
  { a: T(11) - .02, type: 'gfx', id: 'g1', wipe: 'circle', wx: 540, wy: 900 },
  { a: T(18) - .04, type: 'split', side: -1 },
  { a: T(25) - .06, type: 'full', zoom: [[T(25), 1.2], [T(25) + .5, 1.12], [T(27), 1.13], [T(27) + .3, 1.2], [T(31), 1.24]] },
  { a: T(31) - .02, type: 'gfx', id: 'g2', wipe: 'slide' },
  { a: T(35) - .02, type: 'full', zoom: [[T(35), 1.3], [T(35) + .45, 1.13], [T(37), 1.13], [T(37) + .25, 1.27], [T(39), 1.3]] },
  { a: T(39) - .04, type: 'split', side: 1 },
  { a: T(48) - .04, type: 'split', side: -1 },
  { a: T(56) - .04, type: 'split', side: 1 },
  { a: T(63), type: 'gfx', id: 'g3', wipe: 'circle', wx: 140, wy: 1500 },
  { a: T(72) - .04, type: 'full', zoom: [[T(72), 1.12], [T(77), 1.17], [T(81), 1.15], [T(81) + .3, 1.08], [DUR, 1.1]] },
];
B.forEach((b, i) => b.b = i + 1 < B.length ? B[i + 1].a : DUR + 1);
const blockAt = t => { let k = 0; for (let i = 0; i < B.length; i++) if (t >= B[i].a) k = i; return k; };
const TR = .55;
window.SFX = [];
B.forEach((b, i) => { if (i) SFX.push([b.a - .12, b.type === 'gfx' ? 'whoosh' : 'swoosh']); });

function zoomAt(b, t) {
  const z = b.zoom; if (!z) return 1.12;
  if (t <= z[0][0]) return z[0][1];
  for (let i = 0; i < z.length - 1; i++) if (t < z[i + 1][0]) return lerp(z[i][1], z[i + 1][1], ioc(P(t, z[i][0], z[i + 1][0] - z[i][0])));
  return z[z.length - 1][1];
}
function layoutOf(k, t) {
  const b = B[k];
  const dx = Math.sin(t * .7) * 7, dy = Math.sin(t * .53 + 1) * 6;
  if (b.type === 'full') { const z = zoomAt(b, t), cx = 540, cy = 640; return { S: z, tx: cx * (1 - z) + dx, ty: cy * (1 - z) + dy, bg: 1 }; }
  if (b.type === 'split') { const S = .8; return { S, tx: 540 + b.side * 250 - 540 * S + dx * .6, ty: 1920 * (1 - S) + 6 + dy * .5, bg: 0 }; }
  return null;
}
function camera(t) {
  const k = blockAt(t), b = B[k];
  let cur = layoutOf(k, t);
  if (!cur) { // gfx: keep previous layout (hidden under the graphic)
    const pk = k - 1; cur = layoutOf(pk, t); return { ...cur, hidden: P(t, b.a, .45) >= 1 };
  }
  const lt = t - b.a;
  if (k > 0 && lt < TR) {
    let prev = layoutOf(k - 1, t);
    const e = ioc(lt / TR);
    if (!prev) { // coming from gfx: slide in from the side
      prev = { ...cur, tx: cur.tx + (b.side || 1) * 420 * (cur.bg ? 0 : 1), S: cur.S * (cur.bg ? 1.12 : 1) };
    }
    // the original background fades quickly so its frame edge never shows while the person moves
    const eb = cur.bg > prev.bg ? ioc(cl((lt - .3) / .25)) : ioc(cl(lt / .22));
    return { S: lerp(prev.S, cur.S, e), tx: lerp(prev.tx, cur.tx, e), ty: lerp(prev.ty, cur.ty, e), bg: lerp(prev.bg, cur.bg, eb) };
  }
  return cur;
}

// ---------------------------------------------------------------- video canvas
const cv = $('cv'), ctx = cv.getContext('2d');
const cache = new Map();
function img(src) {
  if (cache.has(src)) return cache.get(src);
  const im = new Image(); im.src = src;
  const pr = im.decode().then(() => im).catch(() => null);
  cache.set(src, pr);
  if (cache.size > 40) cache.delete(cache.keys().next().value);
  return pr;
}
const CUTS = window.CUTS || [];
function nearestCut(f) {
  let lo = 0, hi = CUTS.length - 1; if (hi < 0) return -1;
  while (lo < hi) { const m = (lo + hi) >> 1; if (CUTS[m] < f) lo = m + 1; else hi = m; }
  let best = CUTS[lo]; if (lo > 0 && Math.abs(CUTS[lo - 1] - f) < Math.abs(best - f)) best = CUTS[lo - 1];
  return best;
}
const pad = n => String(n).padStart(4, '0');
async function drawVideo(t) {
  const cam = camera(t);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, 1080, 1920);
  if (cam.hidden) return cam;
  const f = Math.min(1072, Math.round(t * 30));
  ctx.setTransform(cam.S, 0, 0, cam.S, cam.tx, cam.ty);
  if (cam.bg > .001) {
    const fr = await img(`file://${FRAMES}/f${pad(f)}.jpg`);
    ctx.globalAlpha = cam.bg; if (fr) ctx.drawImage(fr, 0, 0); ctx.globalAlpha = 1;
  }
  if (cam.bg < .999) {
    const c = nearestCut(f);
    const cut = c >= 0 ? await img(`file://${FRAMES}/c${pad(c)}.webp`) : null;
    // soft glow behind the person
    const g = ctx.createRadialGradient(540, 900, 50, 540, 900, 900);
    g.addColorStop(0, `rgba(190,150,255,${.55 * (1 - cam.bg)})`); g.addColorStop(1, 'rgba(190,150,255,0)');
    ctx.fillStyle = g; ctx.fillRect(-200, 0, 1480, 1920);
    if (cut) {
      ctx.shadowColor = `rgba(8,0,25,${.55 * (1 - cam.bg)})`; ctx.shadowBlur = 60; ctx.shadowOffsetY = 24;
      ctx.drawImage(cut, 0, 0);
      ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    }
  }
  return cam;
}

// ---------------------------------------------------------------- studio / gfx backgrounds
const orbs = $('orbs'), gorbs = $('gorbs');
const ORB = [[200, 400, 420, '#9a62ff'], [880, 1250, 380, '#ff8a3d'], [700, 300, 300, '#6c8cff'], [150, 1500, 300, '#c45cff']];
ORB.forEach(o => { add(orbs, `<div class="orb" style="width:${o[2]}px;height:${o[2]}px;background:${o[3]};opacity:.35"></div>`); add(gorbs, `<div class="orb" style="width:${o[2]}px;height:${o[2]}px;background:${o[3]};opacity:.35"></div>`); });
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const PTS = Array.from({ length: 26 }, () => ({ x: rnd() * 1080, y: rnd() * 1920, s: .4 + rnd() * .9, v: 8 + rnd() * 22, ph: rnd() * 6 }));
PTS.forEach(p => { p.a = add(orbs, '<div class="pt"></div>'); p.b = add(gorbs, '<div class="pt"></div>'); });
function updBack(t) {
  [...orbs.children].filter(e => e.classList.contains('orb')).forEach((e, i) => { const o = ORB[i]; css(e, { x: o[0] - o[2] / 2 + Math.sin(t * .4 + i) * 60, y: o[1] - o[2] / 2 + Math.cos(t * .33 + i * 2) * 50 }); });
  [...gorbs.children].filter(e => e.classList.contains('orb')).forEach((e, i) => { const o = ORB[i]; css(e, { x: o[0] - o[2] / 2 + Math.cos(t * .4 + i) * 70, y: o[1] - o[2] / 2 + Math.sin(t * .3 + i * 2) * 60 }); });
  PTS.forEach(p => {
    const y = ((p.y - t * p.v * 3) % 1920 + 1920) % 1920, x = p.x + Math.sin(t * .8 + p.ph) * 20;
    const tw = .35 + .65 * (.5 + .5 * Math.sin(t * 2 + p.ph));
    css(p.a, { x, y, s: p.s, o: tw }); css(p.b, { x, y, s: p.s, o: tw });
  });
  $('floor').style.backgroundPosition = `0 ${t * 40}px`;
  document.querySelector('#gfx .floor2').style.backgroundPosition = `0 ${t * 55}px`;
}

// ---------------------------------------------------------------- overlays (on top of video)
const fx = $('fx');
const O = {};
// A — hook card
O.A = add(fx, `<div class="abs" style="left:170px;top:70px;width:740px;padding:26px 40px 32px;border-radius:48px;
  background:linear-gradient(160deg,#4a22a0,#22104a);box-shadow:0 40px 100px rgba(40,10,90,.45),inset 0 2px 0 rgba(255,255,255,.25);text-align:center">
  <div class="mono" style="color:#cdb8ff;margin-bottom:14px">САЛМАҚ ТАСТАУ</div>
  <div class="n3d" id="a3" style="font-size:150px">ТОП-3</div>
  <div style="display:flex;justify-content:center;align-items:center;gap:22px;margin-top:18px">
    <div class="big" id="aq" style="font-size:64px">ҚАТЕЛІК</div>
    <div id="ax" style="display:flex;gap:12px"><div class="xx" style="width:64px;height:64px;border-radius:50%;background:#ff4b5c22;border:3px solid #ff4b5c">${SV.x('#ff4b5c', 14)}</div><div class="xx" style="width:64px;height:64px;border-radius:50%;background:#ff4b5c22;border:3px solid #ff4b5c">${SV.x('#ff4b5c', 14)}</div><div class="xx" style="width:64px;height:64px;border-radius:50%;background:#ff4b5c22;border:3px solid #ff4b5c">${SV.x('#ff4b5c', 14)}</div></div>
  </div>
  <div id="astop" class="abs" style="right:-30px;top:-40px;width:150px;height:150px;border-radius:50%;background:#ff4b5c;box-shadow:0 20px 50px rgba(255,75,92,.6);padding:26px">${SV.x('#fff', 18)}</div></div>`);
// B — thought bubble
O.B = add(fx, `<div class="abs card" style="left:110px;top:250px;width:470px;height:190px;border-radius:60px;display:flex;align-items:center;justify-content:center;gap:26px">
  <div id="bdots" style="display:flex;gap:18px"><i style="width:30px;height:30px;border-radius:50%;background:#8e5cf0;display:block"></i><i style="width:30px;height:30px;border-radius:50%;background:#8e5cf0;display:block"></i><i style="width:30px;height:30px;border-radius:50%;background:#8e5cf0;display:block"></i></div>
  <div id="bfood" style="display:flex;gap:20px;align-items:center"><div style="width:130px;height:130px">${SV.donut}</div><div style="width:140px;height:118px">${SV.burger}</div></div>
  <div style="position:absolute;left:70px;bottom:-34px;width:52px;height:52px;border-radius:50%;background:#fff"></div>
  <div style="position:absolute;left:40px;bottom:-72px;width:28px;height:28px;border-radius:50%;background:#fff"></div></div>`);
// C — mistake #2 badge
O.C = add(fx, `<div class="abs" style="left:250px;top:70px;width:580px;text-align:center">
  <div style="display:inline-flex;align-items:center;gap:28px;padding:26px 46px;border-radius:52px;background:linear-gradient(160deg,#4a22a0,#22104a);box-shadow:0 40px 100px rgba(40,10,90,.45)">
    <div class="big" style="font-size:66px">ҚАТЕ</div><div class="n3d" style="font-size:150px">№2</div></div>
  <div id="c2" class="chip red" style="position:relative;margin-top:26px;font-size:44px">Кейінге қалдыру</div></div>`);
// D — finish: progress card, arrows, comment box
O.D1 = add(fx, `<div class="abs card" style="left:120px;top:110px;width:840px;padding:34px 40px">
  <div style="display:flex;justify-content:space-between;align-items:center"><div style="font:800 44px D;color:#1b1030">Арықтау</div><div id="dpct" style="font:900 56px D;color:#5a2ca0">0%</div></div>
  <div style="margin-top:22px;height:34px;border-radius:20px;background:#eee6fb;overflow:hidden"><div id="dbar" style="height:100%;width:0;border-radius:20px;background:linear-gradient(90deg,#8e5cf0,#35e08a)"></div></div>
  <div id="dok" class="abs" style="right:-34px;top:-40px;width:110px;height:110px;border-radius:50%;background:#35e08a;box-shadow:0 18px 40px rgba(53,224,138,.6);padding:12px">${SV.ok('#fff', 15)}</div></div>`);
O.D2 = add(fx, `<div class="abs" style="left:450px;top:1380px;width:180px">
  <div class="ch" style="width:180px;height:100px">${SV.chev}</div><div class="ch" style="width:180px;height:100px;margin-top:-40px">${SV.chev}</div><div class="ch" style="width:180px;height:100px;margin-top:-40px">${SV.chev}</div></div>`);
O.D3 = add(fx, `<div class="abs card" style="left:90px;top:1620px;width:900px;height:150px;border-radius:80px;display:flex;align-items:center;padding:0 26px;gap:26px">
  <div style="width:96px;height:96px;border-radius:50%;background:linear-gradient(140deg,#8e5cf0,#ff8a3d)"></div>
  <div style="flex:1;font:600 44px D;color:#a49bb8;position:relative"><span id="dph">Пікір қосу...</span><span id="dplus" style="position:absolute;left:0;top:-52px;font:900 130px D;color:#5a2ca0">+</span></div>
  <div id="dsend" style="width:104px;height:104px;border-radius:50%;background:#5a2ca0;padding:14px">${SV.send}</div></div>`);
O.D4 = add(fx, `<div class="abs" style="left:540px;top:1690px;width:0;height:0"></div>`);
for (let i = 0; i < 14; i++) add(O.D4, `<div class="abs" style="left:-9px;top:-9px;width:18px;height:18px;border-radius:50%;background:${['#ffc54d', '#ff8a3d', '#8e5cf0', '#35e08a'][i % 4]}"></div>`);

// ---------------------------------------------------------------- split panels (beside the person)
const PL = side => side === 1 ? 60 : 540; // panel left x (person on the other side)
O.S1 = add(fx, `<div class="abs" style="left:${PL(1)}px;top:250px;width:480px;height:1000px">
  <div class="chip red" style="left:0;top:0">ҚАТЕ №1</div>
  <div class="abs" style="left:40px;top:250px;width:400px;height:400px">
    <div id="s1plate" style="width:400px;height:400px;filter:drop-shadow(0 40px 40px rgba(0,0,0,.45))">${SV.plate}</div>
    <div id="s1f" class="abs" style="left:-56px;top:60px;width:46px;height:260px">${SV.fork}</div>
    <div id="s1k" class="abs" style="right:-56px;top:60px;width:46px;height:260px">${SV.knife}</div>
    <div id="s1x" class="abs" style="left:70px;top:40px;width:260px;height:260px;filter:drop-shadow(0 10px 30px rgba(255,75,92,.7))">${SV.x('#ff4b5c', 18)}</div>
  </div>
  <div id="s1t" class="big abs" style="left:0;width:480px;top:720px;text-align:center;font-size:88px">АШТАНУ</div></div>`);
O.S2 = add(fx, `<div class="abs glass" style="left:${PL(-1)}px;top:270px;width:480px;height:820px;padding:36px">
  <div class="mono">ТАМАҚ МӨЛШЕРІ</div>
  <svg class="abs" style="left:20px;top:110px" width="440" height="520" viewBox="0 0 440 520">
    <defs><linearGradient id="spk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff4b5c" stop-opacity=".55"/><stop offset="1" stop-color="#ff4b5c" stop-opacity="0"/></linearGradient></defs>
    <line x1="10" y1="300" x2="430" y2="300" stroke="rgba(255,255,255,.45)" stroke-width="3" stroke-dasharray="10 12"/>
    <text x="14" y="288" fill="rgba(255,255,255,.7)" font-family="D" font-weight="600" font-size="24">норма</text>
    <path id="s2area" d="M250 470 L290 400 L330 60 L370 120 L420 140 L420 470 Z" fill="url(#spk)" opacity="0"/>
    <path id="s2a" d="M10 300 C60 300 80 300 110 380 S180 470 250 470" fill="none" stroke="#cdb8ff" stroke-width="10" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1"/>
    <path id="s2b" d="M250 470 L290 400 L330 60 L370 120 L420 140" fill="none" stroke="#ff4b5c" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 1" style="filter:drop-shadow(0 0 12px #ff4b5c)"/>
    <circle id="s2dot" r="16" fill="#fff" stroke="#ff4b5c" stroke-width="6" cx="330" cy="60"/>
  </svg>
  <div id="s2l1" class="chip glass" style="left:40px;top:640px;font-size:34px">аштану</div>
  <div id="s2l2" class="chip red" style="left:210px;top:110px;font-size:50px">АРТЫҚ ↑</div>
  <div id="s2l3" class="abs" style="left:60px;top:700px;display:flex;gap:10px"><div style="width:110px;height:92px">${SV.burger}</div><div style="width:110px;height:92px">${SV.burger}</div><div style="width:110px;height:92px">${SV.burger}</div></div></div>`);
O.S3 = add(fx, `<div class="abs" style="left:${PL(1)}px;top:250px;width:480px;height:1000px">
  <div style="display:flex;align-items:center;gap:20px"><div class="chip red" style="position:relative">ҚАТЕ</div><div class="n3d" style="font-size:130px">№3</div></div>
  <div id="s3p" class="abs glass" style="left:0;top:230px;width:440px;height:210px;display:flex;align-items:center;gap:30px;padding:0 34px">
    <div style="transform:scale(.95)">${CAN}</div><div><div class="big" style="font-size:58px">ӨНІМ</div><div id="s3pok" style="width:78px;height:78px;margin-top:8px;border-radius:50%;background:#35e08a33;border:3px solid #35e08a">${SV.ok('#35e08a', 14)}</div></div></div>
  <div id="s3plus" class="big abs" style="left:190px;top:440px;font-size:110px;color:#cdb8ff">+</div>
  <div id="s3h" class="abs glass" style="left:0;top:580px;width:440px;height:210px;display:flex;align-items:center;gap:30px;padding:0 34px;border-color:#ffc54d">
    <div id="s3loop" style="width:130px;height:130px">${SV.loop()}</div><div><div class="big" style="font-size:58px;color:#ffc54d">ӘДЕТ</div><div id="s3hx" style="width:78px;height:78px;margin-top:8px;border-radius:50%;background:#ff4b5c33;border:3px solid #ff4b5c">${SV.x('#ff4b5c', 14)}</div></div></div>
  <div id="s3eq" class="big abs" style="left:0;top:820px;width:440px;text-align:center;font-size:90px;color:rgba(255,255,255,.55)">= ?</div></div>`);
O.S4 = add(fx, `<div class="abs" style="left:${PL(-1)}px;top:250px;width:480px;height:1000px">
  <div id="s4c" class="chip red" style="left:30px;top:0;font-size:44px">ШАМАДАН ТЫС</div>
  <div class="abs glass" style="left:0;top:120px;width:480px;height:420px;padding:30px">
    <svg width="420" height="260" viewBox="0 0 420 260" style="overflow:visible">
      <defs><linearGradient id="gg" x1="0" x2="1"><stop offset="0" stop-color="#35e08a"/><stop offset=".55" stop-color="#ffc54d"/><stop offset="1" stop-color="#ff4b5c"/></linearGradient></defs>
      <path d="M30 230 A180 180 0 0 1 390 230" fill="none" stroke="rgba(255,255,255,.12)" stroke-width="42" stroke-linecap="round"/>
      <path d="M30 230 A180 180 0 0 1 390 230" fill="none" stroke="url(#gg)" stroke-width="42" stroke-linecap="round"/>
      <g id="s4n" style="transform-origin:210px 230px"><path d="M204 230 L210 70 L216 230Z" fill="#fff"/><circle cx="210" cy="230" r="22" fill="#fff"/><circle cx="210" cy="230" r="9" fill="#2a1456"/></g>
    </svg>
    <div id="s4pct" class="big" style="text-align:center;font-size:64px;margin-top:10px">0%</div></div>
  <div id="s4f1" class="abs" style="left:30px;top:600px;width:230px;height:192px;filter:drop-shadow(0 30px 30px rgba(0,0,0,.45))">${SV.burger}</div>
  <div id="s4f2" class="abs" style="left:250px;top:580px;width:210px;height:210px;filter:drop-shadow(0 30px 30px rgba(0,0,0,.45))">${SV.donut}</div>
  <div id="s4f3" class="abs" style="left:150px;top:480px;width:180px;height:180px;filter:drop-shadow(0 30px 30px rgba(0,0,0,.45))">${SV.donut}</div></div>`);
O.S5 = add(fx, `<div class="abs" style="left:${PL(1)}px;top:250px;width:480px;height:1000px">
  <div id="s5ar" class="abs" style="left:150px;top:250px;width:200px;height:300px;filter:drop-shadow(0 0 30px rgba(255,197,77,.7))">${SV.arrowUp}</div>
  <div id="s5sp" class="abs" style="left:0;top:200px;width:480px;height:500px"></div>
  <div id="s5b" class="abs" style="left:20px;top:40px;width:130px;height:216px;filter:drop-shadow(0 0 26px rgba(255,197,77,.8))">${SV.bolt}</div>
  <div id="s5c1" class="chip gold" style="left:160px;top:60px;font-size:54px">ОҢАЙ</div>
  <div id="s5c2" class="chip gold" style="left:200px;top:170px;font-size:54px">ТЕЗ ⚡</div>
  <div id="s5t" class="big abs" style="left:0;top:640px;width:480px;text-align:center;font-size:66px">арықтау</div></div>`);
for (let i = 0; i < 7; i++) add($('s5sp'), `<div class="abs" style="left:${40 + i * 62}px;top:0;width:6px;height:220px;border-radius:4px;background:linear-gradient(transparent,rgba(255,220,150,.8),transparent)"></div>`);

// ---------------------------------------------------------------- full-screen graphic scenes
const gfx = $('gfx');
const G = {};
G.g1 = add(gfx, `<div class="scene">
  <div id="g1c" class="chip glass" style="left:50%;top:230px;font-size:46px;transform-origin:0 0">⟶ АШТАНУ</div>
  <div class="abs" style="left:540px;top:820px;width:0;height:0">
    <div id="g1r1" class="abs" style="left:-380px;top:-380px;width:760px;height:760px;border-radius:50%;border:4px dashed rgba(205,184,255,.45)"></div>
    <div id="g1r2" class="abs" style="left:-300px;top:-300px;width:600px;height:600px;border-radius:50%;border:3px solid rgba(205,184,255,.25);border-top-color:#cdb8ff;border-right-color:#cdb8ff"></div>
    <div id="g1r3" class="abs" style="left:-440px;top:-440px;width:880px;height:880px;border-radius:50%;border:2px solid rgba(255,197,77,.25);border-bottom-color:#ffc54d"></div>
    <div id="g1d" class="abs" style="left:-170px;top:-215px;width:340px;height:390px;filter:drop-shadow(0 40px 50px rgba(255,140,30,.45))">${SV.drop}</div>
    <div id="g1scan" class="abs" style="left:-260px;top:-240px;width:520px;height:8px;border-radius:4px;background:linear-gradient(90deg,transparent,#cdb8ff,transparent);box-shadow:0 0 30px 8px rgba(205,184,255,.6)"></div>
    <div id="g1lbl" class="big abs" style="left:-300px;width:600px;top:220px;text-align:center;font-size:110px">МАЙ</div>
    <div id="g1x" class="abs" style="left:-240px;top:-260px;width:480px;height:480px">${SV.x('#ff4b5c', 14)}</div>
    <div id="g1st" class="abs" style="left:-210px;top:-60px;padding:14px 40px;border:8px solid #ff4b5c;border-radius:24px;color:#ff4b5c;font:900 110px D;background:rgba(20,5,40,.55)">ЕМЕС</div>
  </div>
  <div class="mono abs" id="g1m" style="left:0;right:0;top:1340px;text-align:center">ТАЛДАУ · · ·</div></div>`);
G.g2 = add(gfx, `<div class="scene">
  <div class="abs" style="left:0;right:0;top:330px;height:900px;perspective:1600px">
    <div id="g2a" class="abs card" style="left:110px;top:120px;width:400px;height:480px;overflow:hidden">
      <div style="height:120px;background:linear-gradient(135deg,#8e8a9e,#5e5a70)"></div>
      <div style="font:900 84px D;color:#5e5a70;text-align:center;margin-top:90px">ЕРТЕҢ</div>
      <div id="g2ax" class="abs" style="left:40px;top:130px;width:320px;height:320px">${SV.x('#ff4b5c', 12)}</div></div>
    <div id="g2b" class="abs card" style="left:500px;top:40px;width:470px;height:600px;overflow:hidden">
      <div style="height:140px;background:linear-gradient(135deg,#8e5cf0,#5a2ca0);display:flex;align-items:center;justify-content:center;gap:60px">
        <i style="width:28px;height:28px;border-radius:50%;background:#fff;display:block"></i><i style="width:28px;height:28px;border-radius:50%;background:#fff;display:block"></i></div>
      <div style="font:900 104px D;color:#2a1456;text-align:center;margin-top:90px">БҮГІН</div>
      <div id="g2bok" class="abs" style="left:150px;top:380px;width:170px;height:170px;border-radius:50%;background:#35e08a;padding:16px;box-shadow:0 20px 40px rgba(53,224,138,.55)">${SV.ok('#fff', 14)}</div></div>
  </div>
  <div id="g2btn" class="chip grn" style="left:50%;top:1150px;font-size:56px;padding:26px 60px">Бастау ▶</div>
  <div id="g2rip" class="abs" style="left:540px;top:1200px;width:0;height:0;border-radius:50%;border:6px solid #35e08a"></div></div>`);
G.g3 = add(gfx, `<div class="scene">
  <div id="g3c" class="chip red" style="left:50%;top:220px;font-size:46px">ДҰРЫС ЖҮЙЕ ✕</div>
  <svg class="abs" style="left:0;top:300px" width="1080" height="1150" viewBox="0 0 1080 1150">
    <path id="g3path" d="M110 1060 C 330 1040, 260 760, 520 720 S 820 560, 760 360 S 900 140, 960 120" fill="none" stroke="rgba(255,255,255,.16)" stroke-width="34" stroke-linecap="round"/>
    <path id="g3dash" d="M110 1060 C 330 1040, 260 760, 520 720 S 820 560, 760 360 S 900 140, 960 120" fill="none" stroke="rgba(255,255,255,.4)" stroke-width="6" stroke-dasharray="18 22" stroke-linecap="round"/>
    <path id="g3prog" d="M110 1060 C 330 1040, 260 760, 520 720 S 820 560, 760 360 S 900 140, 960 120" fill="none" stroke="url(#g3gr)" stroke-width="34" stroke-linecap="round" pathLength="1" stroke-dasharray="0 1"/>
    <defs><linearGradient id="g3gr" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#8e5cf0"/><stop offset="1" stop-color="#ffc54d"/></linearGradient></defs>
  </svg>
  <div id="g3flag" class="abs" style="left:930px;top:290px;width:110px;height:150px">${SV.flag}</div>
  <div id="g3dot" class="abs" style="left:0;top:0;width:76px;height:76px;margin:-38px 0 0 -38px;border-radius:50%;background:#fff;box-shadow:0 0 0 12px rgba(255,197,77,.45),0 0 40px 10px rgba(255,197,77,.6)"></div>
  <div id="g3pct" class="big abs" style="left:0;top:0;font-size:70px">0%</div>
  <div id="g3x" class="abs" style="left:0;top:0;width:200px;height:200px;margin:-100px 0 0 -100px">${SV.x('#ff4b5c', 16)}</div></div>`);

// ---------------------------------------------------------------- subtitles
const CH = [0, 3, 6, 8, 9, 11, 14, 18, 21, 25, 27, 31, 33, 35, 37, 39, 41, 45, 48, 51, 54, 56, 58, 61, 63, 66, 67, 69, 72, 76, 79, 81];
const EMPH = { 4: 'hl', 5: 'red', 10: 'red', 16: 'lil', 20: 'red', 27: 'grn', 33: 'grn', 37: 'hl', 39: 'hl', 43: 'lil', 46: 'hl', 49: 'red', 50: 'red', 60: 'hl', 64: 'grn', 65: 'grn', 69: 'red', 77: 'grn', 78: 'grn', 82: 'hl' };
const subs = $('subs');
const chunks = CH.map((s, ci) => {
  const e = ci + 1 < CH.length ? CH[ci + 1] : W.length;
  const line = add(subs, '<div class="line"></div>');
  const ws = [];
  for (let i = s; i < e; i++) { const sp = add(line, `<span class="w ${EMPH[i] || ''}"></span>`); sp.textContent = W[i][2]; ws.push([i, sp]); }
  return { s, e, line, ws };
});
chunks.forEach((c, ci) => {
  c.t0 = T(c.s) - .1;
  const next = chunks[ci + 1];
  const endSpeech = TE(c.e - 1) + .45;
  c.t1 = next ? Math.min(T(next.s) - .1, Math.max(endSpeech, T(next.s) - .1 - (T(next.s) - TE(c.e - 1) > .5 ? 99 : 0))) : DUR + 1;
  if (next && T(next.s) - TE(c.e - 1) > .5) c.t1 = Math.min(endSpeech, T(next.s) - .1);
});
const EM_SFX = [4, 10, 20, 37, 39, 46, 49, 60, 69, 82];
EM_SFX.forEach(i => SFX.push([T(i) - .02, 'pop']));
function subY(t) {
  const k = blockAt(t), y = b => (b.type === 'full' ? 1215 : 1590);
  const lt = t - B[k].a;
  return k > 0 && lt < .4 ? lerp(y(B[k - 1]), y(B[k]), ioc(lt / .4)) : y(B[k]);
}
function updSubs(t) {
  const Y = subY(t);
  chunks.forEach(c => {
    const on = t >= c.t0 && t < c.t1;
    c.line.style.display = on ? '' : 'none';
    if (!on) return;
    const out = P(t, c.t1 - .1, .1);
    c.line.style.top = (Y - 50) + 'px';
    c.line.style.opacity = 1 - out;
    c.ws.forEach(([i, sp]) => {
      const q = P(t, T(i) - .07, .17);
      const em = EMPH[i] ? 1 + .14 * Math.sin(Math.PI * P(t, T(i), .32)) : 1;
      css(sp, { o: oc(q), y: (1 - oc(q)) * 26, s: lerp(.82, 1, ob(q)) * em });
    });
  });
}

// ---------------------------------------------------------------- per-frame scene updates
function setPath(el, k) { el.style.strokeDasharray = `${k} 1`; }
function updOverlays(t) {
  // A — hook card (block 0)
  { const e = pop(O.A, t, T(4) - .05, B[1].a + .15, { dy: -60 });
    if (e.on) {
      css($('a3'), { s: 1 + .12 * Math.sin(Math.PI * P(t, T(4), .35)) });
      O.A.querySelectorAll('.xx').forEach((x, i) => { const q = P(t, T(5) + i * .12, .3); css(x, { o: oc(q), s: lerp(.3, 1, ob(q)) }); });
      const q = P(t, T(7) + .05, .3); css($('astop'), { o: oc(q), s: lerp(2.2, 1, oc(q)), r: lerp(-40, 12, oc(q)) });
      if (P(t, B[1].a - .1, .25) > 0) css(O.A, { o: 1 - P(t, B[1].a - .1, .25), y: -P(t, B[1].a - .1, .25) * 120, s: 1 + .1 * P(t, B[1].a - .1, .25) });
    } }
  // B — thought bubble
  { const e = pop(O.B, t, T(25) + .1, B[5].a + .05, { dy: 30 });
    if (e.on) {
      const sw = P(t, T(28) - .05, .25);
      $('bdots').style.display = sw < 1 ? 'flex' : 'none'; $('bdots').style.opacity = 1 - sw;
      [...$('bdots').children].forEach((d, i) => css(d, { y: -14 * Math.max(0, Math.sin(t * 9 - i * .9)) }));
      $('bfood').style.display = sw > 0 ? 'flex' : 'none'; css($('bfood'), { o: sw, s: lerp(.5, 1, ob(sw)) });
    } }
  // C — mistake #2
  { const e = pop(O.C, t, T(36), B[7].a + .1, { dy: -40 });
    if (e.on) { const q = P(t, T(37), .35); css($('c2'), { o: oc(q), s: lerp(.6, 1, ob(q)) }); } }
  // D — finale
  { const e = pop(O.D1, t, T(76) - .1, DUR + 1, { dy: -50 });
    if (e.on) {
      const k = ioc(P(t, T(76), TE(79) - T(76)));
      $('dbar').style.width = (k * 100) + '%'; $('dpct').textContent = Math.round(k * 100) + '%';
      const q = P(t, TE(79) - .05, .3); css($('dok'), { o: oc(q), s: lerp(2, 1, ob(q)) });
    } }
  { const e = pop(O.D2, t, T(81) - .05, DUR + 1, { dy: -60 });
    if (e.on) O.D2.querySelectorAll('.ch').forEach((c, i) => css(c, { o: .25 + .75 * Math.max(0, Math.sin(t * 7 - i * 1.1)), y: 8 * Math.sin(t * 7 - i) })); }
  { const e = pop(O.D3, t, T(81) + .1, DUR + 1, { dy: 80 });
    if (e.on) {
      const q = P(t, T(82), .3);
      $('dph').style.opacity = 1 - q; css($('dplus'), { o: oc(q), s: lerp(2.4, 1, ob(q)), x: 10 });
      css($('dsend'), { s: 1 + .15 * Math.sin(Math.PI * P(t, T(83), .4)) });
    } }
  { const q = P(t, T(82), .7); O.D4.style.display = q > 0 && q < 1 ? '' : 'none';
    [...O.D4.children].forEach((d, i) => { const a = i / 14 * Math.PI * 2, r = 60 + 260 * oc(q); css(d, { x: Math.cos(a) * r, y: Math.sin(a) * r * .55 - 30, o: 1 - q, s: 1.4 - q }); }); }

  // S1 — mistake #1, starving (person right)
  { const e = pop(O.S1, t, B[1].a + .15, B[2].a + .1, { dy: 60 });
    if (e.on) {
      css($('s1plate').parentNode, { rx: 52 + 4 * Math.sin(t * 1.3), y: 0 });
      css($('s1f'), { r: -8 + 2 * Math.sin(t * 2), y: 4 * Math.sin(t * 1.7) }); css($('s1k'), { r: 8 - 2 * Math.sin(t * 2), y: 4 * Math.sin(t * 1.9) });
      const q = P(t, T(10), .22); css($('s1x'), { o: oc(q), s: lerp(2.4, 1, oc(q)), r: lerp(-30, 0, oc(q)) });
      const sh = q > 0 && q < 1 ? 0 : 0; const shk = Math.sin(t * 90) * 10 * (1 - P(t, T(10) + .2, .3)) * (t > T(10) + .2 ? 1 : 0);
      css($('s1t'), { x: shk + sh, s: 1 + .1 * Math.sin(Math.PI * P(t, T(10), .35)) });
      $('s1t').style.color = t > T(10) ? '#ff4b5c' : '#fff';
    } }
  // S2 — rebound overeating (person left)
  { const e = pop(O.S2, t, B[3].a + .15, B[4].a + .15, { dy: 60 });
    if (e.on) {
      setPath($('s2a'), ioc(P(t, B[3].a + .3, .9)));
      const kb = oc(P(t, T(20) - .05, .55)); setPath($('s2b'), kb);
      $('s2area').style.opacity = kb; $('s2dot').style.opacity = P(t, T(20) + .35, .15);
      $('s2dot').setAttribute('r', 16 + 4 * Math.sin(t * 8));
      css($('s2l1'), { o: P(t, B[3].a + .7, .3) });
      { const q = P(t, T(20) + .2, .3); css($('s2l2'), { o: oc(q), s: lerp(.5, 1, ob(q)) }); }
      [...$('s2l3').children].forEach((b, i) => { const q = P(t, T(21) + i * .17, .3); css(b, { o: oc(q), y: (1 - ob(q)) * -120, s: lerp(.5, 1, ob(q)) }); });
    } }
  // S3 — mistake #3 (person right)
  { const e = pop(O.S3, t, B[7].a + .1, B[8].a + .1, { dy: 60 });
    if (e.on) {
      { const q = P(t, T(41), .4); css($('s3p'), { o: oc(q), x: (1 - oc(q)) * -80, s: lerp(.8, 1, ob(q)) }); }
      { const q = P(t, T(44), .3); css($('s3pok'), { o: oc(q), s: lerp(.3, 1, ob(q)) }); }
      { const q = P(t, T(45) - .1, .3); css($('s3plus'), { o: oc(q), s: lerp(.3, 1, ob(q)) }); }
      { const q = P(t, T(46) - .1, .4); css($('s3h'), { o: oc(q), x: (1 - oc(q)) * -80, s: lerp(.8, 1, ob(q)) }); css($('s3loop'), { r: t * 120 * (1 - P(t, T(47), .3)) }); }
      { const q = P(t, T(47), .3); const shk = t > T(47) + .1 ? Math.sin(t * 80) * 12 * (1 - P(t, T(47) + .1, .35)) : 0;
        css($('s3hx'), { o: oc(q), s: lerp(2.2, 1, oc(q)) }); $('s3h').style.transform += ` translateX(${shk}px)`;
        $('s3h').style.borderColor = q > 0 ? '#ff4b5c' : '#ffc54d'; }
      { const q = P(t, T(47) + .3, .35); css($('s3eq'), { o: oc(q) * .9, s: lerp(.6, 1, ob(q)) }); }
    } }
  // S4 — too much food & sweets (person left)
  { const e = pop(O.S4, t, B[8].a + .12, B[9].a + .1, { dy: 60 });
    if (e.on) {
      const k = ioc(P(t, T(49) - .1, TE(50) - T(49) + .1)); const wob = k >= 1 ? Math.sin(t * 30) * 2.5 : 0;
      const ang = lerp(-80, 82, k) + wob; $('s4n').style.transform = `rotate(${ang}deg)`;
      $('s4pct').textContent = Math.round(lerp(10, 180, k)) + '%'; $('s4pct').style.color = k > .7 ? '#ff4b5c' : '#fff';
      { const q = P(t, T(50), .3); css($('s4c'), { o: oc(q), s: lerp(.5, 1, ob(q)) }); }
      [['s4f1', T(51)], ['s4f2', T(53)], ['s4f3', T(54)]].forEach(([id, a], i) => {
        const q = P(t, a - .05, .45); const bounce = t > T(54) ? Math.abs(Math.sin((t - T(54)) * 9)) * -18 * (1 - P(t, T(54), 1.2)) : 0;
        css($(id), { o: oc(q), y: (1 - ob(q)) * -260 + bounce, r: (1 - oc(q)) * (i % 2 ? 30 : -30) + Math.sin(t * 2 + i) * 3, s: lerp(.6, 1, ob(q)) });
      });
    } }
  // S5 — easy & fast (person right)
  { const e = pop(O.S5, t, B[9].a + .12, B[10].a + .05, { dy: 60 });
    if (e.on) {
      { const q = P(t, T(58) - .05, .3); css($('s5c1'), { o: oc(q), s: lerp(.4, 1, ob(q)), r: -4 }); }
      { const q = P(t, T(60) - .05, .3); css($('s5c2'), { o: oc(q), s: lerp(.4, 1, ob(q)), r: 3 }); css($('s5b'), { o: oc(q), s: lerp(.3, 1, ob(q)), r: 6 * Math.sin(t * 6) }); }
      { const q = P(t, T(61) - .05, .5); css($('s5ar'), { o: oc(q), y: (1 - oc(q)) * 260 - 10 * Math.sin(t * 5) }); css($('s5t'), { o: oc(q), y: (1 - oc(q)) * 40 });
        [...$('s5sp').children].forEach((s, i) => css(s, { o: q * (.4 + .6 * Math.abs(Math.sin(t * 3 + i))), y: ((t * 900 + i * 137) % 500) - 120 })); }
    } }
}

function updGfx(t) {
  const k = blockAt(t);
  let act = null, mode = 'none', p = 0;
  if (B[k].type === 'gfx') { act = B[k]; mode = 'in'; p = ioc(P(t, B[k].a, .45)); }
  else if (k > 0 && B[k - 1].type === 'gfx' && t - B[k].a < .45) { act = B[k - 1]; mode = 'out'; p = ioc(P(t, B[k].a, .45)); }
  gfx.style.display = act ? '' : 'none';
  Object.values(G).forEach(s => s.style.opacity = 0);
  if (!act) return;
  gfx.style.transform = ''; gfx.style.clipPath = 'none'; gfx.style.filter = 'none';
  if (mode === 'in') {
    if (act.wipe === 'circle') gfx.style.clipPath = `circle(${p * 2300}px at ${act.wx}px ${act.wy}px)`;
    else gfx.style.clipPath = `inset(0 0 0 ${(1 - p) * 100}%)`;
  } else {
    gfx.style.transform = `translateY(${-p * 1920}px)`;
  }
  const sc = G[act.id]; sc.style.opacity = 1;
  const lt = t - act.a;
  if (act.id === 'g1') {
    { const q = P(t, T(12) - .05, .35); css($('g1c'), { o: oc(q), x: -260, s: lerp(.6, 1, ob(q)) }); }
    css($('g1r1'), { r: t * 30 }); css($('g1r2'), { r: -t * 55 }); css($('g1r3'), { r: t * 18 });
    const pulse = 1 + .08 * Math.sin(Math.PI * P(t, T(16), .4));
    css($('g1d'), { y: 10 * Math.sin(t * 2.2), s: lerp(.4, 1, ob(P(t, act.a + .1, .5))) * pulse, ry: 18 * Math.sin(t * 1.4) });
    css($('g1scan'), { y: 480 * (.5 + .5 * Math.sin(t * 3.2)), o: .9 * (1 - P(t, T(17), .2)) });
    { const q = P(t, T(16) - .05, .3); css($('g1lbl'), { o: oc(q), y: (1 - oc(q)) * 40 }); }
    { const q = P(t, T(17) - .02, .22); css($('g1st'), { o: oc(q), s: lerp(2.6, 1, oc(q)), r: lerp(-25, -10, oc(q)) }); css($('g1x'), { o: oc(q) * .9, s: lerp(1.6, 1, oc(q)) }); }
    $('g1m').style.opacity = .5 + .5 * Math.sin(t * 6);
  }
  if (act.id === 'g2') {
    { const q = P(t, act.a + .05, .45); css($('g2a'), { o: oc(q) * (1 - P(t, T(32) + .25, .35)), ry: lerp(-60, 18, oc(q)) + P(t, T(32) + .25, .35) * 60, y: P(t, T(32) + .25, .35) * 140 });
      const qx = P(t, T(32), .22); css($('g2ax'), { o: oc(qx), s: lerp(2.2, 1, oc(qx)) }); }
    { const q = P(t, T(33) - .15, .5); css($('g2b'), { o: oc(q), ry: lerp(70, -10, oc(q)), x: lerp(0, -200, ioc(P(t, T(33), .5))), s: lerp(.8, 1.05, oc(q)) });
      const qk = P(t, T(33) + .3, .3); css($('g2bok'), { o: oc(qk), s: lerp(.3, 1, ob(qk)) }); }
    { const q = P(t, T(34) - .1, .3); const press = 1 - .08 * Math.sin(Math.PI * P(t, T(34) + .15, .25)); css($('g2btn'), { o: oc(q), x: -230, s: lerp(.5, 1, ob(q)) * press });
      const r = P(t, T(34) + .2, .6); const rp = $('g2rip'); rp.style.opacity = r > 0 ? 1 - r : 0; const R = r * 520;
      rp.style.width = rp.style.height = R + 'px'; rp.style.left = (540 - R / 2) + 'px'; rp.style.top = (1200 - R / 2) + 'px'; }
  }
  if (act.id === 'g3') {
    const path = $('g3path'), L = path.getTotalLength();
    const stopK = .44;
    const k = stopK * ioc(P(t, act.a + .2, T(69) - act.a - .2));
    setPath($('g3prog'), k);
    const fail = P(t, T(69), .5);
    const pt = path.getPointAtLength(L * k);
    const X = pt.x, Y = pt.y + 300;
    const dot = $('g3dot');
    css(dot, { x: X, y: Y + oc(fail) * 160, o: 1 - fail * .9, s: 1 + .12 * Math.sin(t * 8) * (1 - fail) });
    dot.style.background = fail > 0 ? '#ff4b5c' : '#fff';
    $('g3prog').style.opacity = 1 - .55 * fail;
    $('g3pct').textContent = Math.round(k * 100) + '%';
    css($('g3pct'), { x: X + 60, y: Y - 120 + Math.sin(t * 40) * 6 * fail * (1 - P(t, T(69) + .3, .4)) });
    $('g3pct').style.color = fail > 0 ? '#ff4b5c' : '#fff';
    { const q = P(t, T(69) + .05, .25); css($('g3x'), { x: X, y: Y, o: oc(q), s: lerp(2.4, 1, oc(q)) }); }
    { const q = P(t, T(64) - .05, .35); css($('g3c'), { o: oc(q), x: -230, s: lerp(.5, 1, ob(q)) }); }
    css($('g3flag'), { y: 6 * Math.sin(t * 3), o: 1 - .5 * fail });
  }
}

// ---------------------------------------------------------------- finishing
const grain = $('grain');
(() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); const d = g.createImageData(256, 256);
  for (let i = 0; i < d.data.length; i += 4) { const v = Math.random() * 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; }
  g.putImageData(d, 0, 0); grain.style.backgroundImage = `url(${c.toDataURL()})`; })();
function updFinish(t) {
  const f = Math.round(t * 30);
  grain.style.backgroundPosition = `${(f * 73) % 256}px ${(f * 151) % 256}px`;
  // light leak at block changes
  let leak = 0; B.forEach((b, i) => { if (i) leak = Math.max(leak, Math.sin(Math.PI * cl((t - b.a + .15) / .6)) * .22); });
  leak = Math.max(leak, (1 - P(t, 0, .7)) * .5);
  $('leak').style.opacity = leak;
  $('leak').style.transform = `translateX(${Math.sin(t * 1.3) * 120}px)`;
  $('flash').style.opacity = .55 * (1 - P(t, 0, .25)) + .25 * (1 - P(t, T(4), .15)) * (t >= T(4) ? 1 : 0);
}

// ---------------------------------------------------------------- main
window.draw = async function (t) {
  const cam = await drawVideo(t);
  $('ffade').style.opacity = cam.hidden ? 0 : (1 - cam.bg);
  updBack(t);
  updOverlays(t);
  updGfx(t);
  updSubs(t);
  updFinish(t);
};
SFX.push([T(5) + .0, 'tick'], [T(5) + .12, 'tick'], [T(5) + .24, 'tick'], [T(7) + .05, 'stamp'], [T(10), 'stamp'], [T(17) - .02, 'stamp'],
  [T(32), 'stamp'], [T(33) + .3, 'ding'], [T(34) + .15, 'click'], [T(47), 'error'], [T(69) + .05, 'error'], [TE(79) - .05, 'ding'], [T(82), 'sparkle'], [T(20) + .2, 'rise'], [T(61) - .05, 'rise']);
SFX.sort((a, b) => a[0] - b[0]);
