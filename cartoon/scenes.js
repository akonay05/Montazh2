// Phrases (*word* = yellow script, ~word~ = rose script). big:true -> centred big text
const PHRASES = [
  { s: 1, t: '*Роддомнан* шығасың...' },
  { s: 1, t: '*Шашу,* *гүл,* камера, *күлкі.*' },
  { s: 2, t: 'Бәрі *бөпені* көргісі келеді.' },
  { s: 2, t: 'Бірі бетінен *сүйгісі* келеді, бірі «кімге *ұқсайды?»* дейді.' },
  { s: 3, t: 'Ал сен *ше?*', big: true, dur: 1.9 },
  { s: 4, t: '*9* *ай* көтерген, ~өлім~ мен *өмірдің* арасында жүрген сен...' },
  { s: 4, t: 'Бір сәтте ~көлеңкеде~ қалып қоясың.' },
  { s: 5, t: 'Ешкім сенің ~жараңды,~ ~ұйқысыз~ көзіңді, «енді не істеймін?» деп тұрған *жүрегіңді* көрмейді.' },
  { s: 6, t: 'Бәрі сұрайды: «Бөпе қалай? Тоқ па? Ұйықтады ма?»' },
  { s: 6, t: 'Ал: «*Өзің* *қалайсың?* Шаршамадың ба?» дегенді ~ешкім~ сұрамайды.' },
  { s: 7, t: 'Декрет — ~демалыс~ ~емес.~' },
  { s: 7, t: 'Ол өзін ~ұмытып,~ басқа адам үшін өмір сүру.' },
  { s: 8, t: 'Анаға той да, сыйлық та керек емес.' },
  { s: 8, t: 'Тек «сен *жалғыз* *емессің,* сен *мықтысың»* деген бір ауыз *сөз* керек.' },
  { s: 9, t: 'Себебі ана *тыныш* болса, бала да *тыныш* ұйықтайды.' },
  { s: 10, t: 'Ал сен роддомнан шыққанда не *сездің?*' },
  { s: 10, t: 'Саған сол сәтте не ~жетіспеді?~ Комментке жазшы 👇', dur: 3.0 },
];
let T = 0.25;
for (const [i, p] of PHRASES.entries()) {
  const n = p.t.split(/\s+/).length;
  if (typeof VOICE !== 'undefined') { p.wt = VOICE.words[i]; p.start = p.wt[0]; }
  else { p.start = T; p.dur = p.dur || Math.max(1.35, 0.45 + 0.185 * n); T += p.dur; p.wt = p.t.split(/\s+/).map((_, k) => p.start + k * .06); }
}
PHRASES.forEach((p, i) => { p.end = i + 1 < PHRASES.length ? PHRASES[i + 1].start : (typeof VOICE !== 'undefined' ? VOICE.total : p.start + p.dur); });
const TOTAL = PHRASES[PHRASES.length - 1].end + 0.6;
const SCENES = [];
for (let k = 1; k <= 10; k++) {
  const ps = PHRASES.filter(p => p.s === k);
  SCENES.push({ k, start: k === 1 ? 0 : ps[0].start, end: k === 10 ? TOTAL : PHRASES.find(p => p.s === k + 1).start });
}
const HOOK_END = PHRASES[3].start;

const W = 1080, H = 1920;
function bgGrad(id, a, b, c) {
  return `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset=".6" stop-color="${b}"/><stop offset="1" stop-color="${c}"/></linearGradient></defs><rect width="${W}" height="${H}" fill="url(#${id})"/>`;
}
function glow(x, y, r, c, op) {
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#glow_${c.slice(1)})" opacity="${op}"/><defs><radialGradient id="glow_${c.slice(1)}"><stop offset="0" stop-color="${c}" stop-opacity="1"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs>`;
}
function window_(x, y, w, h, sky, t, moon = true) {
  let s = `<rect x="${x - 14}" y="${y - 14}" width="${w + 28}" height="${h + 28}" rx="12" fill="#6b4a36" stroke="${OUT}" stroke-width="3"/>
  <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${sky}"/>`;
  if (moon) s += `<circle cx="${x + w * .68}" cy="${y + h * .32}" r="48" fill="#FFF3C4"/><circle cx="${x + w * .68 + 22}" cy="${y + h * .32 - 14}" r="44" fill="${sky}"/>`;
  for (let i = 0; i < 9; i++) s += sparkle(x + 20 + rnd(i) * (w - 40), y + 20 + rnd(i + 30) * (h - 40), 6 + rnd(i + 9) * 6, .4 + .6 * Math.abs(Math.sin(t * 2 + i)), '#fff');
  s += `<path d="M${x + w / 2},${y} V${y + h} M${x},${y + h / 2} H${x + w}" stroke="#6b4a36" stroke-width="12"/>`;
  return s;
}
function thoughtBubble(x, y, w, h, op, inner = '') {
  return `<g opacity="${op}"><circle cx="${x - w * .3}" cy="${y + h * .62}" r="16" fill="#fff"/><circle cx="${x - w * .38}" cy="${y + h * .78}" r="9" fill="#fff"/>
  <rect x="${x - w / 2}" y="${y - h / 2}" width="${w}" height="${h}" rx="${h / 2.4}" fill="#fff" stroke="${OUT}" stroke-width="3"/>${inner}</g>`;
}

const SCENE_FN = {
  1(t, u, sc) { // hospital exit
    let s = bgGrad('g1', '#2A3B7E', '#6E5A8E', '#E9A27C');
    s += glow(540, 1300, 700, '#FFB36B', .5);
    s += `<rect x="80" y="430" width="920" height="1100" fill="#EBDCC9" stroke="${OUT}" stroke-width="4"/><rect x="60" y="400" width="960" height="44" fill="#C9B39C" stroke="${OUT}" stroke-width="4"/>`;
    for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) if (!(r === 2 && (c === 1 || c === 2)))
      s += `<rect x="${130 + c * 220}" y="${500 + r * 190}" width="140" height="130" rx="8" fill="#FFD98A" stroke="${OUT}" stroke-width="3" opacity="${.75 + .25 * Math.sin(t + r + c)}"/>`;
    s += `<rect x="330" y="455" width="420" height="86" rx="14" fill="#fff" stroke="${OUT}" stroke-width="4"/><text x="540" y="513" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="44" fill="#C83A4A">ПЕРЗЕНТХАНА</text>`;
    s += `<rect x="380" y="960" width="320" height="570" fill="#8FB6D8" stroke="${OUT}" stroke-width="4"/><path d="M540,960 V1530" stroke="${OUT}" stroke-width="4"/>`;
    s += `<rect x="0" y="1530" width="${W}" height="400" fill="#9C7A64"/><rect x="0" y="1530" width="${W}" height="16" fill="#7c5d4a"/>`;
    // balloons
    s += balloon(880, 560 + Math.sin(t) * 10, '#FF6F91', t, 1) + balloon(970, 520 + Math.sin(t + 1) * 10, '#FFD35C', t, 2) + balloon(930, 450 + Math.sin(t + 2) * 10, '#7FC8F8', t, 3);
    s += person({ x: 300, y: 800, s: .78, outfit: 'man', hairStyle: 'short', mood: 'big', stubble: true, arms: 'down', t });
    s += person({ x: 790, y: 790, s: .8, outfit: 'aunt', hairStyle: 'long', hair: '#22140f', mood: 'big', arms: 'camera', flash: Math.max(0, 1 - ((t * 1.3) % 1) * 5) * (t > .6 ? 1 : 0), t });
    s += person({ x: 190, y: 860, s: .82, outfit: 'grandma', hairStyle: 'scarf', mood: 'happy', arms: 'flowers', t });
    s += person({ x: 540, y: 830, s: .92, outfit: 'mom', mood: 'smile', arms: 'hold', t, lean: Math.sin(t * 1.5) * 2 });
    // falling candies & confetti (shashu)
    const cc = ['#FF6F91', '#FFD35C', '#7FC8F8', '#9BE08B', '#C59BFF'];
    for (let i = 0; i < 46; i++) {
      const tt = t * (160 + rnd(i) * 140) + rnd(i + 5) * 2000;
      const y = (tt % 2100) - 150, x = rnd(i + 11) * W + Math.sin(t * 2 + i) * 30;
      s += i % 3 === 0 ? candy(x, y, t * 120 + i * 40, cc[i % 5]) : `<rect x="${x}" y="${y}" width="16" height="26" fill="${cc[i % 5]}" transform="rotate(${t * 200 + i * 37},${x},${y})"/>`;
    }
    return s;
  },
  2(t, u) { // everyone around baby
    let s = bgGrad('g2', '#3A2E6E', '#8A5A7A', '#E9A27C') + glow(470, 900, 650, '#FFC27A', .55);
    s += `<rect x="0" y="1560" width="${W}" height="400" fill="#9C7A64"/>`;
    s += person({ x: 1010, y: 900, s: .85, outfit: 'mom', mood: 'sad', arms: 'down', filter: 'gray', op: .9, look: -1 });
    s += person({ x: 770, y: 650, s: .95, outfit: 'man', hairStyle: 'short', mood: 'surprised', stubble: true, arms: 'down', lean: -10, look: -1 });
    s += person({ x: 470, y: 760, s: 1.0, outfit: 'grandma', hairStyle: 'scarf', mood: 'happy', arms: 'hold', babyRot: Math.sin(t * 2) * 3 });
    s += person({ x: 190, y: 800, s: .92, outfit: 'aunt', hairStyle: 'long', hair: '#22140f', mood: u > .35 ? 'kiss' : 'big', arms: 'reach', rot: 8, lean: 12 });
    // hearts rising from baby
    for (let i = 0; i < 7; i++) { const p = ((t * .5 + i / 7) % 1); s += heart(590 + rnd(i) * 120 + Math.sin(t * 3 + i) * 20, 1020 - p * 560, .5 + rnd(i + 3) * .4, i % 2 ? '#FF6B8B' : '#FF9EB3', Math.sin(p * Math.PI)); }
    // question bubble from man
    const q = ease((u - .45) * 4);
    s += thoughtBubble(880, 380, 190, 150, q, `<text x="880" y="420" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="110" fill="#C83A4A">?</text>`);
    return s;
  },
  3(t, u) { // close-up "Ал сен ше?"
    let s = `<rect width="${W}" height="${H}" fill="#0E1638"/>` + glow(540, 1150, 820, '#C0602F', .55) + glow(540, 300, 500, '#3A4FA8', .5);
    for (let i = 0; i < 18; i++) s += sparkle(rnd(i) * W, rnd(i + 40) * 900, 5 + rnd(i + 2) * 6, .3 + .5 * Math.abs(Math.sin(t * 2 + i)));
    s += `<g transform="translate(540,1180) scale(${3.05 + u * .2}) translate(-540,-760)">` + person({ x: 540, y: 760, s: 1, outfit: 'mom', mood: 'sad', arms: 'hold', look: 0, tear: clamp((u - .3) * 1.4) }) + '</g>';
    return s;
  },
  4(t, u) { // mother left in shadow
    let s = bgGrad('g4', '#1A2156', '#3A3166', '#6E4A58');
    s += glow(780, 900, 520, '#FFC27A', .8) + `<rect x="0" y="1560" width="${W}" height="400" fill="#5b4a50"/>`;
    s += person({ x: 900, y: 820, s: .72, outfit: 'man', hairStyle: 'short', mood: 'big', stubble: true, arms: 'down' });
    s += person({ x: 640, y: 830, s: .72, outfit: 'aunt', hairStyle: 'long', hair: '#22140f', mood: 'big', arms: 'camera', flash: Math.max(0, 1 - ((t * 1.1) % 1) * 5) });
    s += person({ x: 780, y: 880, s: .78, outfit: 'grandma', hairStyle: 'scarf', mood: 'happy', arms: 'hold' });
    // shadow growing over left
    const sh = .75 * sm(u * 1.6);
    s += `<defs><linearGradient id="shd" x1="0" x2="1"><stop offset="0" stop-color="#05081c" stop-opacity="${.25 + .6 * sh}"/><stop offset="${.35 + .25 * sh}" stop-color="#05081c" stop-opacity="${.2 + .55 * sh}"/><stop offset="${.55 + .2 * sh}" stop-color="#05081c" stop-opacity="0"/></linearGradient></defs>`;
    const mom = person({ x: 260, y: 780, s: .95, outfit: 'mom', mood: 'sad', arms: 'down', look: 1, tear: clamp((u - .6) * 2), filter: u > .4 ? 'gray' : null });
    // glowing heart on belly (9 months memory)
    const hb = (1 - sm((u - .35) * 3)) * (1 + .12 * Math.sin(t * 9));
    s += mom + `<rect width="${W}" height="${H}" fill="url(#shd)"/>`;
    s += glow(260, 1100, 190, '#FF8FA8', .8 * (1 - sm((u - .35) * 3))) + heart(260, 1100, 1.3 * hb, '#FF6B8B', 1 - sm((u - .35) * 3));
    return s;
  },
  5(t, u) { // night, sleepless
    let s = `<rect width="${W}" height="${H}" fill="#18234F"/>` + `<rect y="1450" width="${W}" height="500" fill="#2A2440"/>`;
    s += window_(110, 260, 380, 460, '#0B1230', t);
    s += `<circle cx="830" cy="420" r="110" fill="#F3EBDD" stroke="${OUT}" stroke-width="6"/><circle cx="830" cy="420" r="8" fill="${OUT}"/>
      <path d="M830,420 L830,345 M830,420 L880,420" stroke="${OUT}" stroke-width="8" stroke-linecap="round"/><text x="830" y="500" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="30" fill="${OUT}">03:00</text>`;
    s += glow(780, 1050, 420, '#FFB36B', .35);
    s += `<rect x="560" y="1250" width="470" height="300" rx="30" fill="#6F5A8A" stroke="${OUT}" stroke-width="4"/><rect x="580" y="1200" width="200" height="90" rx="40" fill="#EDE3F2" stroke="${OUT}" stroke-width="4"/>`;
    s += person({ x: 400, y: 760, s: 1.0, outfit: 'mom', mood: 'tired', arms: 'hold', rot: Math.sin(t * 2.2) * 3, babyRot: Math.sin(t * 2.2) * 4, look: .5 });
    const q = ease((u - .35) * 4);
    s += thoughtBubble(800, 760, 300, 170, q, `<text x="800" y="800" text-anchor="middle" font-family="Bad Script" font-size="64" fill="#5E3F7A">енді не...?</text>`);
    s += `<rect width="${W}" height="${H}" fill="#0a1030" opacity=".18"/>`;
    return s;
  },
  6(t, u, sc) { // phone messages
    let s = `<rect width="${W}" height="${H}" fill="#1B1F45"/>` + glow(540, 1150, 500, '#6FA2FF', .35);
    s += person({ x: 540, y: 1090, s: .95, outfit: 'mom', mood: 'tired', arms: 'phone', look: 0 });
    // chat panel
    s += `<rect x="110" y="140" width="860" height="${820}" rx="46" fill="#F4F1FA" stroke="${OUT}" stroke-width="5"/>
      <rect x="110" y="140" width="860" height="110" rx="46" fill="#7E5A9B"/><rect x="110" y="200" width="860" height="50" fill="#7E5A9B"/>
      <text x="540" y="212" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="40" fill="#fff">Туыстар 💬</text>`;
    const p9 = PHRASES[8], p10 = PHRASES[9];
    const msgs = ['Бөпе қалай? 👶', 'Тоқ па? 🍼', 'Ұйықтады ма? 😴', 'Бөпеге сәлем! 💕'];
    msgs.forEach((m, i) => {
      const a = ease((t - (i < 3 ? p9.wt[[2, 4, 6][i]] : p9.wt[6] + .7)) * 5);
      if (a <= 0) return;
      const y = 300 + i * 125, w = 40 + m.length * 23;
      s += `<g opacity="${a}" transform="translate(${(1 - a) * -40},0)"><rect x="150" y="${y}" width="${w}" height="92" rx="40" fill="#fff" stroke="#d8d0e6" stroke-width="3"/><text x="${180}" y="${y + 60}" font-family="Montserrat" font-weight="600" font-size="38" fill="#2a2440">${m}</text></g>`;
    });
    const g = ease((t - p10.wt[1]) * 2);
    if (g > 0) {
      const y = 810, w = 560, gl = .45 + .2 * Math.sin(t * 4);
      s += `<g opacity="${g * gl}"><rect x="${930 - w}" y="${y}" width="${w}" height="100" rx="44" fill="none" stroke="#C83A4A" stroke-width="4" stroke-dasharray="16 12"/>
        <text x="${930 - w / 2}" y="${y + 64}" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="40" fill="#C83A4A">Өзің қалайсың? ❤️</text></g>`;
    }
    return s;
  },
  7(t, u, sc) { // reality of maternity leave
    let s = `<rect width="${W}" height="${H}" fill="#24356E"/>`;
    for (let r = 0; r < 22; r++) for (let c = 0; c < 12; c++) s += `<rect x="${c * 92 + 4}" y="${620 + r * 92}" width="86" height="86" fill="#2E4A8E" opacity=".5"/>`;
    s += `<rect y="0" width="${W}" height="600" fill="#8A5634"/>${[0, 1, 2, 3].map(i => `<rect x="${30 + i * 262}" y="60" width="240" height="480" rx="10" fill="#9C6440" stroke="${OUT}" stroke-width="4"/><circle cx="${230 + i * 262}" cy="300" r="10" fill="#E8C07A"/>`).join('')}`;
    // stove + pot + steam
    s += `<rect x="700" y="1150" width="360" height="420" fill="#E8D48A" stroke="${OUT}" stroke-width="4"/><rect x="760" y="1040" width="220" height="120" rx="20" fill="#A9B3BF" stroke="${OUT}" stroke-width="4"/>`;
    for (let i = 0; i < 4; i++) { const p = (t * .6 + i / 4) % 1; s += `<circle cx="${830 + i * 30 + Math.sin(t * 3 + i) * 18}" cy="${1020 - p * 300}" r="${20 + p * 30}" fill="#fff" opacity="${.35 * (1 - p)}"/>`; }
    s += `<rect y="1560" width="${W}" height="400" fill="#6B4A36"/>`;
    // laundry basket & toys
    s += `<path d="M40,1460 L280,1460 L250,1640 L70,1640Z" fill="#D9B58A" stroke="${OUT}" stroke-width="4"/><circle cx="110" cy="1450" r="40" fill="#F7A8C0"/><circle cx="190" cy="1440" r="46" fill="#A9D6C2"/><rect x="140" y="1410" width="70" height="50" fill="#FFD35C"/>`;
    s += `<rect x="420" y="1620" width="70" height="70" fill="#FF6F91" stroke="${OUT}" stroke-width="3" transform="rotate(12,455,1655)"/><rect x="520" y="1650" width="60" height="60" fill="#7FC8F8" stroke="${OUT}" stroke-width="3"/>`;
    s += person({ x: 500, y: 800, s: .95, outfit: 'mom', mood: 'tired', arms: 'hold', rot: Math.sin(t * 3) * 2, look: 1 });
    // thought cloud: "resting at home" -> crossed
    const p11 = PHRASES[10]; const co = ease((t - sc.start) * 3) * (1 - ease((t - PHRASES[11].start - .3) * 3));
    if (co > 0) {
      let inner = `<rect x="290" y="250" width="500" height="150" rx="40" fill="#5C8A6A" stroke="${OUT}" stroke-width="3"/>`;
      inner += `<g transform="translate(470,250) scale(.36)">${face({ mood: 'happy' })}</g><path d="M560,280 q40,-40 80,0" stroke="#999" stroke-width="5" fill="none"/><rect x="660" y="250" width="50" height="60" rx="8" fill="#fff" stroke="${OUT}" stroke-width="3"/>`;
      inner += `<text x="540" y="200" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="34" fill="#5E3F7A">«үйде демалып отыр»</text>`;
      const x = ease((t - p11.start - .7) * 4);
      if (x > 0) inner += `<path d="M300,140 L${300 + 480 * x},${140 + 300 * x}" stroke="#E23A4A" stroke-width="18" stroke-linecap="round"/>${x >= 1 ? `<path d="M780,140 L${780 - 480 * ease((t - p11.start - .95) * 4)},${140 + 300 * ease((t - p11.start - .95) * 4)}" stroke="#E23A4A" stroke-width="18" stroke-linecap="round"/>` : ''}`;
      s += thoughtBubble(540, 290, 640, 340, co, inner);
    }
    // spinning clock (time passes) in 2nd phrase
    const ck = ease((t - PHRASES[11].start) * 3);
    if (ck > 0) s += `<g opacity="${ck}"><circle cx="540" cy="300" r="130" fill="#F3EBDD" stroke="${OUT}" stroke-width="8"/><path d="M540,300 L${540 + 90 * Math.sin(t * 9)},${300 - 90 * Math.cos(t * 9)}" stroke="${OUT}" stroke-width="10" stroke-linecap="round"/><path d="M540,300 L${540 + 60 * Math.sin(t * .75)},${300 - 60 * Math.cos(t * .75)}" stroke="#C83A4A" stroke-width="12" stroke-linecap="round"/></g>`;
    return s;
  },
  8(t, u) { // husband support
    let s = bgGrad('g8', '#5A3A5E', '#B0654A', '#E9A27C') + glow(540, 760, 700, '#FFD08A', .75);
    s += `<rect y="1400" width="${W}" height="600" fill="#7A4E3A"/><rect x="40" y="1180" width="1000" height="330" rx="60" fill="#2E5E50" stroke="${OUT}" stroke-width="4"/>`;
    s += `<rect x="900" y="560" width="16" height="640" fill="#3a2a20"/><path d="M820,560 L996,560 L960,430 L856,430Z" fill="#FFE0A0" stroke="${OUT}" stroke-width="4"/>`;
    const hug = ease(u * 3);
    s += person({ x: 650, y: 700, s: 1.0, outfit: 'man', hairStyle: 'short', mood: 'smile', stubble: true, arms: 'none', lean: -6 * hug });
    s += person({ x: 420, y: 770, s: .95, outfit: 'mom', mood: u > .3 ? 'happy' : 'sad', arms: 'down', tear: u > .5 ? clamp((u - .5) * 2) : 0, lean: 5 * hug });
    // man's arm around her shoulders
    const ex = lerp(760, 330, hug), ey = lerp(1100, 950, hug);
    s += `<path d="M560,900 Q${lerp(620, 470, hug)},${lerp(1050, 880, hug)} ${ex},${ey}" stroke="${OUT}" stroke-width="62" fill="none" stroke-linecap="round"/><path d="M560,900 Q${lerp(620, 470, hug)},${lerp(1050, 880, hug)} ${ex},${ey}" stroke="#23305E" stroke-width="54" fill="none" stroke-linecap="round"/><circle cx="${ex}" cy="${ey}" r="26" fill="${SK}" stroke="${OUT}" stroke-width="3"/>`;
    // other arm down
    s += `<path d="M766,890 Q808,1000 796,1120" stroke="${OUT}" stroke-width="62" fill="none" stroke-linecap="round"/><path d="M766,890 Q808,1000 796,1120" stroke="#23305E" stroke-width="54" fill="none" stroke-linecap="round"/><circle cx="796" cy="1136" r="26" fill="${SK}" stroke="${OUT}" stroke-width="3"/>`;
    for (let i = 0; i < 8; i++) { const p = ((t * .35 + i / 8) % 1); s += heart(200 + rnd(i) * 680 + Math.sin(t * 2 + i) * 25, 700 - p * 600, .45 + rnd(i + 3) * .5, i % 2 ? '#FF6B8B' : '#FFB0C0', Math.sin(p * Math.PI) * hug); }
    // gift crossed in phrase 13
    return s;
  },
  9(t, u) { // both sleep peacefully
    let s = `<rect width="${W}" height="${H}" fill="#1C2A60"/>` + window_(600, 200, 360, 420, '#0B1230', t) + glow(540, 1050, 560, '#8FA8FF', .35);
    s += `<rect x="40" y="1060" width="1000" height="500" rx="50" fill="#EDE3F2" stroke="${OUT}" stroke-width="4"/><rect x="80" y="1000" width="300" height="150" rx="60" fill="#fff" stroke="${OUT}" stroke-width="4"/>`;
    s += `<g transform="translate(240,1040) rotate(-78) scale(.95)">${face({ mood: 'sleep' })}</g>`;
    s += baby(520, 1080, 1.05, -10);
    s += `<path d="M40,1170 Q540,${1110 + Math.sin(t * 2) * 8} 1040,1170 L1040,1560 L40,1560Z" fill="#8E2F3A" stroke="${OUT}" stroke-width="4"/>`;
    for (let i = 0; i < 6; i++) for (let j = 0; j < 3; j++) s += heart(130 + i * 160, 1260 + j * 110, .35, '#C84B5C', .7);
    for (let i = 0; i < 3; i++) { const p = (t * .5 + i / 3) % 1; s += `<text x="${560 + p * 120}" y="${960 - p * 220}" font-family="Bad Script" font-size="${50 + p * 40}" fill="#FFE9A8" opacity="${Math.sin(p * Math.PI)}">z</text>`; }
    return s;
  },
  10(t, u) { // ending
    let s = bgGrad('g10', '#F6B98A', '#F09A8A', '#8E5A7A') + glow(540, 600, 650, '#FFF1C4', .85);
    s += window_(240, 160, 600, 560, '#FFD9A8', t, false);
    for (let i = 0; i < 14; i++) s += sparkle(rnd(i) * W, 200 + rnd(i + 20) * 1000, 8 + rnd(i + 4) * 10, .3 + .6 * Math.abs(Math.sin(t * 2 + i)));
    s += `<rect y="1600" width="${W}" height="400" fill="#7A4E3A"/>`;
    s += person({ x: 540, y: 800, s: 1.0, outfit: 'mom', mood: 'smile', arms: 'hold', lean: Math.sin(t * 1.4) * 3 });
    return s;
  },
};
