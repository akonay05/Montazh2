// Flat 2D "sticker" style characters & props (reference style). Face centre = (0,0) at scale 1.
const OL = '#3B2219', GOLD = '#E3B54A', CREAM = '#F6EBDD';
const W = 1080, H = 1920;
const lerp = (a, b, k) => a + (b - a) * k;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const ease = x => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
const sm = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const back = x => { x = clamp(x); const c = 1.9; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
function rnd(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
const _cv = document.createElement('canvas').getContext('2d');
function textW(s, size, weight = 800) { _cv.font = `${weight} ${size}px Montserrat`; return _cv.measureText(s).width; }

// ---------- character ----------
function eyes(mood, look, blink, skin) {
  let s = '';
  for (const d of [-1, 1]) {
    const x = d * 33, y = -10, lx = x + look * 7;
    if (blink || (mood === 'wink' && d === 1)) {
      s += `<path d="M${x - 24},${y} Q${x},${y + 9} ${x + 24},${y}" fill="none" stroke="${OL}" stroke-width="5" stroke-linecap="round"/>`;
    } else {
      s += `<path d="M${x - 25},${y} Q${x},${y - 22} ${x + 25},${y} Q${x},${y + 13} ${x - 25},${y}Z" fill="#FBF6EE"/>
      <circle cx="${lx}" cy="${y - 2}" r="10.5" fill="#5A341E"/><circle cx="${lx}" cy="${y - 2}" r="5.5" fill="#1a0d07"/>
      <circle cx="${lx + 3.5}" cy="${y - 6}" r="3.2" fill="#fff"/>
      <path d="M${x - 27},${y + 1} Q${x},${y - 25} ${x + 27},${y - 1}" fill="none" stroke="${OL}" stroke-width="5" stroke-linecap="round"/>`;
      if (mood === 'sad') s += `<path d="M${x - 26},${y - 4} Q${x},${y - 20} ${x + 26},${y - 4} L${x + 26},${y - 28} L${x - 26},${y - 28}Z" fill="${skin}"/>`;
    }
    const by = mood === 'surprised' ? -50 : mood === 'sad' ? -36 : -40;
    const tilt = mood === 'sad' ? -d * 6 : mood === 'stern' ? d * 6 : 0;
    s += `<path d="M${x - d * 27},${by + 4 + tilt} Q${x - d * 2},${by - 10} ${x + d * 24},${by + 2 - tilt}" fill="none" stroke="#24140c" stroke-width="8" stroke-linecap="round"/>`;
  }
  return s;
}
function mouth(mood, talk) {
  if (mood === 'open' || mood === 'surprised') return `<ellipse cx="0" cy="70" rx="11" ry="${8 + talk * 4}" fill="#6B2A22"/>`;
  if (mood === 'smile' || mood === 'wink') return `<path d="M-24,62 Q0,84 24,62 Q0,72 -24,62Z" fill="#8E3B2F"/><path d="M-26,61 Q0,86 26,61" fill="none" stroke="${OL}" stroke-width="3.5" stroke-linecap="round"/>`;
  if (mood === 'sad') return `<path d="M-18,72 Q0,62 18,72" fill="none" stroke="${OL}" stroke-width="4" stroke-linecap="round"/>`;
  return `<path d="M-19,66 Q0,${72 + talk * 5} 19,66" fill="${talk > .2 ? '#7a3328' : 'none'}" stroke="${OL}" stroke-width="4" stroke-linecap="round"/>`;
}
const HEAD = 'M0,-112 C70,-112 84,-42 80,8 C76,70 42,112 0,114 C-42,112 -76,70 -80,8 C-84,-42 -70,-112 0,-112Z';
function braid(x0, y0, x1, y1, n) {
  let s = '';
  for (let i = 0; i <= n; i++) {
    const k = i / n, x = lerp(x0, x1, k) + Math.sin(i * 1.3) * 3, y = lerp(y0, y1, k);
    s += `<ellipse cx="${x + (i % 2 ? 5 : -5)}" cy="${y}" rx="${17 - k * 5}" ry="${22 - k * 4}" fill="#2a1712" stroke="${OL}" stroke-width="2.5" transform="rotate(${i % 2 ? 25 : -25},${x},${y})"/>`;
  }
  s += `<path d="M${x1 - 10},${y1 + 18} L${x1 + 10},${y1 + 18} L${x1 + 6},${y1 + 44} L${x1 - 6},${y1 + 44}Z" fill="#cfd6dc" stroke="${OL}" stroke-width="2.5"/>`;
  for (const dx of [-9, 0, 9]) s += `<circle cx="${x1 + dx}" cy="${y1 + 54}" r="6" fill="#e6ebef" stroke="${OL}" stroke-width="2"/>`;
  return s;
}
function hatBack(hat, o) {
  if (hat === 'kimeshek') return `<path d="M-122,-40 Q-126,-178 0,-182 Q126,-178 122,-40 L132,230 Q0,280 -132,230Z" fill="#F4F1EA" stroke="${OL}" stroke-width="3.5"/>`;
  if (hat === 'jaulyk') return `<path d="M-112,-50 Q-118,-170 0,-174 Q118,-170 112,-50 L150,250 Q0,290 -150,250Z" fill="${o.scarf || '#F4F1EA'}" stroke="${OL}" stroke-width="3.5"/>`;
  if (hat === 'girl') return `<path d="M-90,-40 Q-96,-128 0,-130 Q96,-128 90,-40 L96,90 L-96,90Z" fill="#2a1712" stroke="${OL}" stroke-width="3"/>`;
  return '';
}
function hatFront(hat, o) {
  const c = o.hatColor || '#2F7F86';
  if (hat === 'kalpak') {
    let s = `<path d="M-98,-50 Q-98,-162 -38,-208 Q0,-236 38,-208 Q98,-162 98,-50 Q0,-82 -98,-50Z" fill="#F2EEE5" stroke="${OL}" stroke-width="3.5"/>`;
    s += `<path d="M-60,-150 Q0,-120 60,-150 M-80,-105 Q0,-75 80,-105" fill="none" stroke="#cbbfa9" stroke-width="3" stroke-dasharray="7 7"/>`;
    s += `<path d="M-102,-48 Q-108,-96 -80,-122 L-58,-66Z M102,-48 Q108,-96 80,-122 L58,-66Z" fill="#1d1a1a" stroke="${OL}" stroke-width="3"/>`;
    return s + `<path d="M-98,-50 Q0,-82 98,-50" fill="none" stroke="#1d1a1a" stroke-width="10"/>`;
  }
  if (hat === 'takiya') {
    let s = `<path d="M-86,-42 Q-88,-130 0,-133 Q88,-130 86,-42 Q0,-66 -86,-42Z" fill="${c}" stroke="${OL}" stroke-width="3.5"/>`;
    let z = 'M-80,-80'; for (let i = 0; i <= 10; i++) z += ` L${-80 + i * 16},${-80 + (i % 2 ? -14 : 0) - Math.cos((i - 5) / 5) * 0}`;
    return s + `<path d="${z}" fill="none" stroke="${GOLD}" stroke-width="4"/><path d="M-86,-44 Q0,-68 86,-44" fill="none" stroke="${OL}" stroke-width="8" opacity=".55"/>`;
  }
  if (hat === 'borik') {
    let s = `<path d="M-78,-84 Q-74,-172 0,-178 Q74,-172 78,-84Z" fill="${c}" stroke="${OL}" stroke-width="3.5"/><path d="M0,-176 V-88 M-40,-160 Q-30,-120 -42,-88 M40,-160 Q30,-120 42,-88" stroke="${GOLD}" stroke-width="4" fill="none"/>`;
    s += `<path d="M-100,-38 Q-104,-98 0,-102 Q104,-98 100,-38 Q0,-60 -100,-38Z" fill="#6b4326" stroke="${OL}" stroke-width="3.5"/>`;
    for (let i = 0; i < 16; i++) s += `<path d="M${-92 + i * 12},${-46 - Math.sin(i / 15 * Math.PI) * 22} l4,-14" stroke="#4a2c18" stroke-width="3"/>`;
    return s;
  }
  if (hat === 'helmet') {
    let s = `<path d="M-94,-36 L-104,96 Q-84,128 -72,70 L-80,-10Z M94,-36 L104,96 Q84,128 72,70 L80,-10Z" fill="#7d8790" stroke="${OL}" stroke-width="3"/>`;
    for (let i = 0; i < 14; i++) s += `<circle cx="${(i % 2 ? 1 : -1) * (84 + rnd(i) * 10)}" cy="${-10 + (i >> 1) * 15}" r="3" fill="#5d666e"/>`;
    s += `<path d="M-6,-150 L0,-236 L6,-150Z" fill="#c9d0d6" stroke="${OL}" stroke-width="3"/>`;
    s += `<path d="M-94,-44 Q-96,-160 0,-164 Q96,-160 94,-44 Q0,-70 -94,-44Z" fill="#a9b3bc" stroke="${OL}" stroke-width="3.5"/><path d="M-50,-140 Q-70,-100 -64,-60" stroke="#e6ecf0" stroke-width="10" fill="none" stroke-linecap="round" opacity=".8"/>`;
    s += `<path d="M-94,-46 Q0,-72 94,-46" fill="none" stroke="${GOLD}" stroke-width="12"/><path d="M-6,-60 L0,-40 L6,-60" fill="${GOLD}"/>`;
    s += `<path d="M0,-236 q-30,-40 -10,-70 q10,30 30,10 q10,40 -20,60Z" fill="#fff" stroke="${OL}" stroke-width="2.5" opacity=".95"/>`;
    return s;
  }
  if (hat === 'kimeshek') {
    let s = `<path d="M-104,-56 Q-106,-170 0,-174 Q106,-170 104,-56 Q0,-96 -104,-56Z" fill="#fbf9f4" stroke="${OL}" stroke-width="3.5"/><path d="M-80,-120 Q0,-150 80,-120 M-92,-88 Q0,-120 92,-88" fill="none" stroke="#d9d3c6" stroke-width="3"/>`;
    s += `<path d="M-86,-46 Q0,-96 86,-46 L84,-24 Q0,-74 -84,-24Z" fill="#fbf9f4" stroke="${OL}" stroke-width="3"/>`;
    s += `<path d="M-82,52 Q-60,150 0,152 Q60,150 82,52 L96,120 Q0,214 -96,120Z" fill="#fbf9f4" stroke="${OL}" stroke-width="3.5"/>`;
    return s + `<path d="M-60,170 Q0,190 60,170" stroke="#B8283C" stroke-width="7" fill="none"/>`;
  }
  if (hat === 'jaulyk') return `<path d="M-96,-40 Q-100,-150 0,-152 Q100,-150 96,-40 Q0,-96 -96,-40Z" fill="${o.scarf || '#F4F1EA'}" stroke="${OL}" stroke-width="3.5"/><path d="M-90,-52 Q0,-104 90,-52" stroke="#B8283C" stroke-width="6" fill="none"/>`;
  if (hat === 'girl') {
    let s = `<path d="M-84,-40 Q-86,-122 0,-124 Q86,-122 84,-40 Q40,-96 0,-92 Q-40,-96 -84,-40Z" fill="#2a1712" stroke="${OL}" stroke-width="3"/>`;
    s += `<path d="M-84,-56 Q0,-128 84,-56" fill="none" stroke="${GOLD}" stroke-width="7"/>`;
    for (let i = 0; i < 7; i++) { const a = Math.PI * (.18 + i * .107); s += `<circle cx="${-Math.cos(a) * 84}" cy="${-56 - Math.sin(a) * 52}" r="6" fill="#C8283A" stroke="${OL}" stroke-width="1.5"/>`; }
    return s;
  }
  if (hat === 'bare') return `<path d="M-82,-30 Q-90,-124 0,-126 Q90,-124 82,-30 Q60,-80 0,-84 Q-60,-80 -82,-30Z" fill="#24140c" stroke="${OL}" stroke-width="3"/>`;
  return '';
}
// person bust: x,y = face centre; s = scale
function person(o) {
  const { x = 540, y = 800, s = 1, t = 0, hat = 'kalpak', robe = '#2F6E8E', mood = 'neutral', look = 0, beard = '', skin = '#D9A27A',
    talk = 0, kid = false, seed = 0, op = 1, flip = 1, braids = false, armor = false, dark = 0 } = o;
  const shade = '#B9805A';
  const blink = ((t * .55 + rnd(seed) * 7) % 3.6) < .11;
  const sway = Math.sin(t * 1.3 + seed) * 1.6;
  const hs = kid ? 'scale(1.04,.94)' : '';
  let g = '';
  // robe / body
  const rl = lerp(robe, '#000', .22);
  g += `<path d="M-46,176 L46,176 L0,330Z" fill="#F3EEE6"/>`;
  g += `<path d="M-206,760 L-206,420 Q-212,214 -74,180 L-42,176 L-8,330 L-8,760Z" fill="${robe}" stroke="${OL}" stroke-width="4"/>`;
  g += `<path d="M206,760 L206,420 Q212,214 74,180 L42,176 L8,330 L8,760Z" fill="${robe}" stroke="${OL}" stroke-width="4"/>`;
  g += `<path d="M-206,420 Q-200,300 -150,250 M206,420 Q200,300 150,250" stroke="${rl}" stroke-width="5" fill="none"/>`;
  for (let i = 0; i < 26; i++) g += `<circle cx="${(i % 2 ? 1 : -1) * (40 + rnd(i + seed) * 150)}" cy="${260 + rnd(i * 3 + seed) * 480}" r="3" fill="${rl}" opacity=".5"/>`;
  g += `<path d="M-42,176 L-8,330 L-8,760 M42,176 L8,330 L8,760" stroke="${GOLD}" stroke-width="8" fill="none"/>`;
  if (armor) {
    g += `<path d="M-150,300 Q0,250 150,300 L140,520 Q0,560 -140,520Z" fill="#8d97a0" stroke="${OL}" stroke-width="3.5"/>`;
    for (let r = 0; r < 5; r++) for (let c = 0; c < 9; c++) g += `<rect x="${-128 + c * 28}" y="${300 + r * 42}" width="24" height="36" rx="5" fill="#a9b3bc" stroke="#5d666e" stroke-width="2"/>`;
    g += `<circle cx="0" cy="410" r="34" fill="${GOLD}" stroke="${OL}" stroke-width="3"/><circle cx="0" cy="410" r="16" fill="#B8283C"/>`;
  }
  // neck
  g += `<path d="M-30,80 L-30,184 Q0,200 30,184 L30,80Z" fill="${shade}" stroke="${OL}" stroke-width="3"/>`;
  // head group
  let h = hatBack(hat, o);
  h += `<ellipse cx="-80" cy="12" rx="13" ry="22" fill="${skin}" stroke="${OL}" stroke-width="3"/><ellipse cx="80" cy="12" rx="13" ry="22" fill="${skin}" stroke="${OL}" stroke-width="3"/>`;
  h += `<path d="${HEAD}" fill="${skin}" stroke="${OL}" stroke-width="3.5"/>`;
  h += `<path d="M30,-100 C76,-80 84,-20 78,20 C72,74 40,110 0,114 C40,90 62,40 60,-10 C58,-60 46,-86 30,-100Z" fill="${shade}" opacity=".35"/>`;
  h += `<ellipse cx="-44" cy="30" rx="18" ry="10" fill="#E07A6A" opacity=".22"/><ellipse cx="44" cy="30" rx="18" ry="10" fill="#E07A6A" opacity=".22"/>`;
  h += eyes(mood, look, blink && mood !== 'wink', skin);
  h += `<path d="M2,-4 Q9,24 12,36 Q6,46 -8,42" fill="none" stroke="${OL}" stroke-width="3.5" stroke-linecap="round"/>`;
  if (beard === 'white') {
    h += `<path d="M-74,26 Q-84,130 -34,214 Q0,250 34,214 Q84,130 74,26 Q60,96 26,100 Q0,92 -26,100 Q-60,96 -74,26Z" fill="#F1EEE8" stroke="${OL}" stroke-width="3"/>`;
    h += `<path d="M-30,140 Q-24,190 -10,214 M10,150 Q20,190 12,220 M-50,110 Q-50,150 -40,170" stroke="#cfc8bc" stroke-width="3" fill="none"/>`;
    h += `<path d="M-46,64 Q-22,46 0,56 Q22,46 46,64 Q24,70 0,64 Q-24,70 -46,64Z" fill="#fff" stroke="${OL}" stroke-width="2.5"/>`;
    h += `<path d="M-40,-70 Q-10,-80 20,-70 M-30,-58 Q0,-64 30,-58" stroke="${shade}" stroke-width="3" fill="none" opacity=".7"/>`;
  } else {
    h += mouth(mood, talk);
    if (beard === 'mustache') h += `<path d="M-40,60 Q-26,40 0,52 Q26,40 40,60 Q48,52 50,62 Q30,64 0,58 Q-30,64 -50,62 Q-48,52 -40,60Z" fill="#24140c"/>`;
    if (beard === 'goatee') h += `<path d="M-36,58 Q0,44 36,58 Q0,54 -36,58Z M-12,92 Q0,124 12,92Z" fill="#24140c"/>`;
  }
  h += hatFront(hat, o);
  if (braids) h += braid(-78, 60, -110, 520, 13) + braid(78, 60, 110, 520, 13);
  g += `<g transform="${hs}">${h}</g>`;
  if (dark) g += `<rect x="-260" y="-300" width="520" height="1100" fill="#0b0a1a" opacity="${dark}" style="mix-blend-mode:multiply"/>`;
  return `<g transform="translate(${x},${y}) rotate(${sway * .5}) scale(${s * flip},${s})" opacity="${op}" filter="url(#sticker)">${g}</g>`;
}

// ---------- props / backgrounds ----------
function sky(id, stops) {
  return `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient></defs><rect width="${W}" height="${H}" fill="url(#${id})"/>`;
}
function glow(x, y, r, c, op = 1) {
  const id = 'gl' + c.slice(1) + Math.round(r);
  return `<defs><radialGradient id="${id}"><stop offset="0" stop-color="${c}" stop-opacity="1"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs><circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id})" opacity="${op}"/>`;
}
function stars(t, n = 60, h = 1400, seed = 0) {
  let s = '';
  for (let i = 0; i < n; i++) s += `<circle cx="${rnd(i + seed) * W}" cy="${rnd(i + 99 + seed) * h}" r="${1 + rnd(i + 7) * 2.6}" fill="#fff" opacity="${.25 + .6 * Math.abs(Math.sin(t * (1 + rnd(i)) + i))}"/>`;
  return s;
}
function streaks(t, op = .1) {
  let s = '';
  for (let i = 0; i < 4; i++) { const x = 100 + i * 260 + Math.sin(t * .3 + i) * 40; s += `<path d="M${x},-50 L${x + 160},-50 L${x - 300},1300 L${x - 380},1300Z" fill="#fff" opacity="${op * (.5 + rnd(i) * .7)}"/>`; }
  return s;
}
function clouds(t, y0, c = '#fff', op = .35, seed = 0) {
  let s = '';
  for (let i = 0; i < 6; i++) { const x = ((rnd(i + seed) * 1400 + t * (12 + rnd(i) * 10)) % 1500) - 200; s += `<ellipse cx="${x}" cy="${y0 + rnd(i + 5 + seed) * 300}" rx="${220 + rnd(i + 2) * 160}" ry="${26 + rnd(i + 3) * 18}" fill="${c}" opacity="${op}"/>`; }
  return `<g filter="url(#blur8)">${s}</g>`;
}
function mountains(y, c1, c2, snow = true, seed = 0) {
  let p = `M-50,${H} L-50,${y + 160}`, caps = '';
  for (let i = 0; i <= 7; i++) {
    const x = i * 170 - 40 + rnd(i + seed) * 60, py = y + rnd(i + 3 + seed) * 160;
    p += ` L${x},${py} L${x + 85},${y + 150 + rnd(i + 9 + seed) * 80}`;
    if (snow) caps += `<path d="M${x - 34},${py + 54} L${x},${py} L${x + 32},${py + 50} L${x + 14},${py + 40} L${x},${py + 58} L${x - 14},${py + 42}Z" fill="#F4F1F6" opacity=".92"/>`;
  }
  p += ` L${W + 50},${y + 160} L${W + 50},${H}Z`;
  return `<path d="${p}" fill="${c1}"/>` + caps + `<path d="${p}" fill="${c2}" opacity=".35" transform="translate(0,40)"/>`;
}
function hills(y, c, amp = 40, seed = 0) {
  let p = `M-20,${H} L-20,${y}`;
  for (let i = 0; i <= 12; i++) p += ` Q${i * 100 - 50},${y - amp * rnd(i + seed) - 10} ${i * 100},${y + Math.sin(i + seed) * amp * .4}`;
  return `<path d="${p} L${W + 20},${H}Z" fill="${c}"/>`;
}
function grass(y, c1, c2, t, n = 140) {
  let s = `<rect x="0" y="${y}" width="${W}" height="${H - y}" fill="${c1}"/>`;
  for (let i = 0; i < n; i++) { const x = rnd(i) * W, yy = y + 20 + rnd(i + 3) * (H - y), l = 22 + rnd(i + 5) * 26, b = Math.sin(t * 1.5 + x * .01) * 6; s += `<path d="M${x},${yy} q${b},-${l / 2} ${b * 1.6 + 4},-${l}" stroke="${c2}" stroke-width="4" fill="none" stroke-linecap="round" opacity=".8"/>`; }
  return s;
}
function yurt(x, y, s = 1, c = '#F1EADF', band = '#B8283C') {
  return `<g transform="translate(${x},${y}) scale(${s})"><path d="M-150,0 L-150,-90 Q-140,-170 0,-200 Q140,-170 150,-90 L150,0Z" fill="${c}" stroke="${OL}" stroke-width="3"/>
  <path d="M-150,-80 Q0,-110 150,-80" stroke="${band}" stroke-width="12" fill="none"/><path d="M-40,0 L-40,-80 L40,-80 L40,0Z" fill="#B8283C" stroke="${OL}" stroke-width="3"/>
  <path d="M-30,-196 Q0,-215 30,-196" stroke="#7a5236" stroke-width="10" fill="none"/></g>`;
}
function warrior(x, y, s, t, i, flag = '#C8283A') {
  const b = Math.sin(t * 2 + i) * 4;
  let g = `<circle cx="0" cy="-150" r="26" fill="#1b1424"/><path d="M-6,-176 L0,-206 L6,-176Z" fill="#1b1424"/><path d="M-60,0 Q-64,-110 -26,-122 L26,-122 Q64,-110 60,0Z" fill="#1b1424"/>`;
  g += `<path d="M44,-110 L56,-330" stroke="#1b1424" stroke-width="6"/>`;
  if (flag) { const w = Math.sin(t * 4 + i); g += `<path d="M56,-330 Q96,${-322 + w * 8} 136,${-316 + w * 4} Q100,${-296 + w * 6} 60,-288Z" fill="${flag}" opacity=".9"/>`; }
  return `<g transform="translate(${x},${y + b}) scale(${s})">${g}</g>`;
}
function pill(x, y, txt, o = {}) {
  const { size = 40, bg = CREAM, fg = OL, sc = 1, op = 1, glowC = '', rot = 0, stroke = OL } = o;
  const w = textW(txt, size) + size * 1.1, h = size * 1.62;
  let s = glowC ? glow(0, 0, w * .75, glowC, .55) : '';
  s += `<rect x="${-w / 2}" y="${-h / 2 + 5}" width="${w}" height="${h}" rx="${h * .32}" fill="#000" opacity=".28"/>`;
  s += `<rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="${h * .32}" fill="${bg}" stroke="${stroke}" stroke-width="3.5"/>`;
  s += `<text x="0" y="${size * .36}" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="${size}" fill="${fg}">${txt}</text>`;
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${sc})" opacity="${op}">${s}</g>`;
}
function link(x1, y1, x2, y2, k, c = GOLD, wdt = 5, dash = '') {
  // elbow connector, drawn progressively (k 0..1)
  const my = (y1 + y2) / 2, pts = [[x1, y1], [x1, my], [x2, my], [x2, y2]];
  let L = 0; const seg = []; for (let i = 1; i < 4; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); L += d; }
  let rem = L * clamp(k), p = `M${x1},${y1}`;
  for (let i = 1; i < 4 && rem > 0; i++) { const f = Math.min(1, rem / Math.max(seg[i - 1], .01)); p += ` L${lerp(pts[i - 1][0], pts[i][0], f)},${lerp(pts[i - 1][1], pts[i][1], f)}`; rem -= seg[i - 1]; }
  return `<path d="${p}" fill="none" stroke="${c}" stroke-width="${wdt}" stroke-linejoin="round" ${dash ? `stroke-dasharray="${dash}"` : ''}/>`;
}
function besik(x, y, s, t) {
  const r = Math.sin(t * 2) * 4;
  return `<g transform="translate(${x},${y}) rotate(${r}) scale(${s})" filter="url(#sticker)">
  <path d="M-200,40 Q0,150 200,40 L190,-10 Q0,80 -190,-10Z" fill="#9b6a3f" stroke="${OL}" stroke-width="4"/>
  <path d="M-180,-20 Q-180,-190 0,-200 Q180,-190 180,-20" fill="none" stroke="#9b6a3f" stroke-width="22"/><path d="M-180,-20 Q-180,-190 0,-200 Q180,-190 180,-20" fill="none" stroke="${GOLD}" stroke-width="5" stroke-dasharray="14 10"/>
  <path d="M-170,-10 Q0,70 170,-10 L160,-60 Q0,10 -160,-60Z" fill="#B8283C" stroke="${OL}" stroke-width="3.5"/>
  <circle cx="-70" cy="-62" r="44" fill="#E8B48E" stroke="${OL}" stroke-width="3.5"/><path d="M-88,-64 q8,6 14,0 M-64,-64 q8,6 14,0" stroke="${OL}" stroke-width="3.5" fill="none"/><ellipse cx="-70" cy="-44" rx="7" ry="4" fill="#B8584a"/>
  <path d="M-116,-80 Q-110,-112 -70,-112 Q-30,-112 -24,-80" fill="#F4F1EA" stroke="${OL}" stroke-width="3"/>
  ${[...Array(5)].map((_, i) => `<path d="M${-120 + i * 70},-36 l30,24" stroke="${GOLD}" stroke-width="5"/>`).join('')}</g>`;
}
