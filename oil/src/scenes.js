// Scene illustrations (SVG strings). They are painted over with the #oil filter in Reel.tsx.
import { OUT, SK, SKD, clamp, ease, rnd, heart, sparkle, person } from './lib.js';

export const W = 1080, H = 1920;

// ---------- text (edit here) ----------
// box = uppercase headline in the green plate, line = italic serif line under it
export const SLIDES = [
  { k: 'hook', d: 3.4, num: '', box: 'Ана болғанша білмеген 5 шындық', line: '3-шісі жылатады…' },
  { k: 'tea', d: 3.4, num: '№1', box: 'Ыстық шайды ішіп үлгеру —', line: 'үлкен жетістік' },
  { k: 'sleep', d: 3.2, num: '№2', box: 'Ұйқы —', line: 'ең қымбат байлық' },
  { k: 'mama', d: 4.2, num: '№3', box: 'Анамның мені неге сонша уайымдағанын', line: 'енді түсіндім' },
  { k: 'hand', d: 3.8, num: '№4', box: 'Кішкентай қолдың саусағымды ұстауы —', line: 'бүкіл әлемге татиды' },
  { k: 'strong', d: 3.6, num: '№5', box: 'Мен бұрынғы мен емеспін.', line: 'Мен — одан да мықтымын' },
  { k: 'end', d: 3.8, num: '', box: 'Анаңа жібер', line: 'Қайсысы сені жылатты? Комментке жаз' },
];
let acc = 0;
SLIDES.forEach(s => { s.start = acc; acc += s.d; s.end = acc; });
export const TOTAL = acc;

// ---------- helpers ----------
const bg = (id, a, b, c) => `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset=".55" stop-color="${b}"/><stop offset="1" stop-color="${c || b}"/></linearGradient></defs><rect x="-100" y="-100" width="${W + 200}" height="${H + 200}" fill="url(#${id})"/>`;
function glow(x, y, r, c, op) {
  const id = 'gl' + Math.round(x * 3 + y * 7 + r);
  return `<defs><radialGradient id="${id}"><stop offset="0" stop-color="${c}" stop-opacity="${op}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs><circle cx="${x}" cy="${y}" r="${r}" fill="url(#${id})"/>`;
}
// impasto clouds: clusters of cream blobs with a pink shadow underneath
function clouds(t, list, cream = '#FBF1E4', shade = '#E9B9C0') {
  let s = '';
  list.forEach(([x, y, k], j) => {
    const dx = Math.sin(t * .25 + j) * 18;
    for (let i = 0; i < 7; i++) {
      const cx = x + dx + (i - 3) * 62 * k, cy = y - Math.sin(i / 6 * Math.PI) * 60 * k;
      s += `<ellipse cx="${cx}" cy="${cy + 14 * k}" rx="${78 * k}" ry="${56 * k}" fill="${shade}"/>`;
    }
    for (let i = 0; i < 7; i++) {
      const cx = x + dx + (i - 3) * 62 * k, cy = y - Math.sin(i / 6 * Math.PI) * 60 * k;
      s += `<ellipse cx="${cx}" cy="${cy}" rx="${70 * k}" ry="${52 * k}" fill="${cream}"/>`;
    }
  });
  return s;
}
function floaters(t, n, col, seed = 0) {
  let s = '';
  for (let i = 0; i < n; i++) {
    const p = (t * (.07 + rnd(i + seed) * .07) + rnd(i + 40 + seed)) % 1;
    const x = rnd(i + 7 + seed) * W + Math.sin(t + i) * 20, y = 1500 - p * 1300;
    s += i % 2 ? heart(x, y, .3 + rnd(i) * .2, col, Math.sin(p * Math.PI) * .8) : sparkle(x, y, 12 + rnd(i) * 14, Math.sin(p * Math.PI) * .9, '#FFF4D8');
  }
  return s;
}
const floor = c => `<rect x="-100" y="1640" width="${W + 200}" height="700" fill="${c}"/>`;
const MOM = { outfit: 'mom', hairStyle: 'long', hair: '#2E1C16' };
function cup(x, y, t) {
  let s = '';
  for (let i = 0; i < 3; i++) {
    const p = (t * .6 + i / 3) % 1;
    s += `<path d="M${x - 30 + i * 30},${y - 40 - p * 120} q20,-25 0,-50 q-20,-25 0,-50" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round" opacity="${Math.sin(p * Math.PI) * .7}"/>`;
  }
  return s + `<path d="M${x + 70},${y + 10} q55,0 50,45 q-5,40 -55,35" stroke="#F4EBDD" stroke-width="16" fill="none"/>
    <path d="M${x - 80},${y - 20} h160 l-14,130 q-4,24 -30,24 h-72 q-26,0 -30,-24Z" fill="#F4EBDD"/>
    <path d="M${x + 40},${y - 20} h40 l-14,130 q-4,24 -30,24 h-10Z" fill="#D9CBB8"/>
    <ellipse cx="${x}" cy="${y - 20}" rx="80" ry="16" fill="#8E5A2E"/>`;
}
function clock(x, y, t) {
  const m = t * 900, h = t * 75;
  return `<circle cx="${x}" cy="${y}" r="96" fill="#7A5236"/><circle cx="${x}" cy="${y}" r="84" fill="#F6EEDF"/>
    ${[...Array(12)].map((_, i) => `<line x1="${x}" y1="${y - 72}" x2="${x}" y2="${y - 60}" stroke="#5a3a2a" stroke-width="5" transform="rotate(${i * 30},${x},${y})"/>`).join('')}
    <line x1="${x}" y1="${y}" x2="${x}" y2="${y - 42}" stroke="#3a2a22" stroke-width="9" stroke-linecap="round" transform="rotate(${h},${x},${y})"/>
    <line x1="${x}" y1="${y}" x2="${x}" y2="${y - 66}" stroke="#A8434F" stroke-width="6" stroke-linecap="round" transform="rotate(${m},${x},${y})"/>
    <circle cx="${x}" cy="${y}" r="9" fill="#3a2a22"/>`;
}
function zzz(x, y, t) {
  let s = '';
  for (let i = 0; i < 3; i++) {
    const p = (t * .45 + i / 3) % 1;
    s += `<text x="${x + p * 90}" y="${y - p * 200}" font-family="Cormorant Garamond" font-style="italic" font-weight="600" font-size="${70 + p * 50}" fill="#FFF4D8" opacity="${Math.sin(p * Math.PI)}">z</text>`;
  }
  return s;
}

// ---------- scenes (drawn in a 1080x1920 space; Reel.tsx lifts them up to leave room for text) ----------
export const SCENE = {
  hook(t) {
    let s = bg('b0', '#D99AAE', '#EDB7B4', '#C98F86') + clouds(t, [[220, 420, 1.3], [860, 300, 1.1], [600, 640, .9]]);
    s += glow(540, 1150, 700, '#FFF0DC', .7) + floor('#7E8A55');
    s += person({ x: 540, y: 860, s: .95, ...MOM, mood: 'happy', arms: 'hold', t, lean: Math.sin(t * 2) * 3, babyRot: Math.sin(t * 3) * 4 });
    return s + floaters(t, 14, '#E86A86');
  },
  tea(t) {
    let s = bg('b1', '#E9C9A0', '#E7B98E', '#B98763') + glow(540, 1000, 650, '#FFF4DD', .8);
    s += `<rect x="-100" y="300" width="${W + 200}" height="40" fill="#C79B72"/>` + floor('#8A6446');
    s += clock(840, 760, t);
    s += person({ x: 380, y: 860, s: .9, ...MOM, mood: 'tired', arms: 'hold', t, lean: Math.sin(t * 1.4) * 3, babyRot: Math.sin(t * 4) * 6 });
    s += `<rect x="600" y="1380" width="460" height="40" rx="10" fill="#6B4A33"/><rect x="640" y="1420" width="34" height="260" fill="#5A3D2A"/><rect x="980" y="1420" width="34" height="260" fill="#5A3D2A"/>`;
    return s + cup(820, 1250, t);
  },
  sleep(t) {
    let s = bg('b2', '#1E2448', '#3D3A6E', '#5B4A78');
    for (let i = 0; i < 34; i++) s += `<circle cx="${rnd(i) * W}" cy="${300 + rnd(i + 9) * 700}" r="${3 + rnd(i + 3) * 4}" fill="#FFF1C9" opacity="${.4 + .6 * Math.abs(Math.sin(t * 2 + i))}"/>`;
    s += glow(820, 640, 320, '#FFE9B0', .55) + `<circle cx="820" cy="640" r="96" fill="#FFEFC2"/><circle cx="790" cy="620" r="22" fill="#F1DDA8"/><circle cx="850" cy="670" r="14" fill="#F1DDA8"/>`;
    s += clouds(t, [[260, 520, .9]], '#6F6A9A', '#4C4880') + floor('#2C2A50');
    s += glow(400, 1150, 520, '#FFB86B', .35);
    s += person({ x: 420, y: 880, s: .9, ...MOM, mood: 'sleep', arms: 'hold', t, lean: Math.sin(t * 1.2) * 6, babyRot: Math.sin(t * 2) * 5 });
    return s + zzz(540, 740, t);
  },
  mama(t, u) {
    let s = bg('b3', '#E3A9B8', '#F0C6C4', '#C98E98') + clouds(t, [[180, 380, 1.1], [880, 480, 1.2]]);
    s += glow(540, 1100, 650, '#FFF0F2', .8) + floor('#7E8A55');
    s += person({ x: 330, y: 880, s: .88, outfit: 'grandma', hairStyle: 'scarf', scarf: '#E8D6B8', mood: 'happy', arms: 'down', t, lean: 8 });
    s += person({ x: 740, y: 860, s: .9, ...MOM, mood: 'closed', arms: 'hold', t, lean: -10, tear: u > .3 ? clamp((u - .3) * 2) : 0, babyRot: Math.sin(t * 2) * 3 });
    for (let i = 0; i < 6; i++) { const p = (t * .4 + i / 6) % 1; s += heart(535 + Math.sin(t * 2 + i) * 40, 1050 - p * 420, .45 + rnd(i) * .3, i % 2 ? '#D9546F' : '#F09AAE', Math.sin(p * Math.PI)); }
    return s;
  },
  hand(t, u) {
    let s = bg('b4', '#8C9860', '#5F6B3B', '#3E4727') + glow(540, 1150, 520, '#F7E6C4', .45);
    const g = ease((u - .2) / .3), ap = ease(u / .3);
    s += `<g transform="translate(${1250 - 200 * ap},1180) rotate(-6)">
      <path d="M0,-150 Q-140,-150 -190,-90 L-560,-70 Q-610,-66 -610,-20 Q-610,26 -560,30 L-200,40 Q-170,150 0,170Z" fill="${SK}"/>
      <path d="M-190,-90 L-560,-70 Q-610,-66 -610,-40 L-200,-50Z" fill="#F8DCC6"/>
      <path d="M-200,40 Q-260,60 -330,62 Q-380,64 -380,100 Q-380,134 -330,132 L-170,126" fill="${SKD}"/>
      <path d="M-596,-48 q22,-4 30,26" fill="#F6D7CC"/>
      <path d="M-400,-70 q8,48 0,94" stroke="${SKD}" stroke-width="7" fill="none"/>
      <path d="M0,-150 L200,-150 L200,170 L0,170Z" fill="#2A2427"/></g>`;
    const bx = -150 + 360 * ap;
    s += `<g transform="translate(${bx},1160)">
      <path d="M-300,-70 Q60,-90 170,-40 L170,80 Q60,110 -300,90Z" fill="#E8D6B8"/>
      <path d="M-300,40 Q60,30 170,50 L170,80 Q60,110 -300,90Z" fill="#CDB896"/>
      <ellipse cx="230" cy="10" rx="80" ry="72" fill="${SK}"/>
      ${[0, 1, 2, 3].map(i => `<path d="M${262 + i * 22},${-40 - g * 10} q${18 - g * 4},${50 + g * 30} ${-4},${70 + g * 40}" stroke="${SKD}" stroke-width="7" fill="${SK}" stroke-linecap="round"/>`).join('')}
      <ellipse cx="200" cy="40" rx="24" ry="13" fill="#E88B8B" opacity=".45"/></g>`;
    for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + t; s += sparkle(560 + Math.cos(a) * (240 + 20 * Math.sin(t * 3 + i)), 1180 + Math.sin(a) * 210, 16 + 10 * g, g * (.6 + .4 * Math.sin(t * 4 + i)), '#FFF4D8'); }
    return s + floaters(t, 10, '#E88AA0', 5);
  },
  strong(t, u) {
    let s = bg('b5', '#F0B98A', '#E9967A', '#B9645A');
    for (let i = 0; i < 14; i++) { const a0 = i / 14 * Math.PI * 2 + t * .3, a1 = (i + .5) / 14 * Math.PI * 2 + t * .3; s += `<path d="M540,1000 L${540 + Math.cos(a0) * 1500},${1000 + Math.sin(a0) * 1500} L${540 + Math.cos(a1) * 1500},${1000 + Math.sin(a1) * 1500}Z" fill="#FFE7C4" opacity=".28"/>`; }
    s += glow(540, 1000, 560, '#FFF3DC', .9) + floor('#6E7A48');
    const z = .86 + .08 * ease(u / .4);
    s += person({ x: 540, y: 940 - (z - .86) * 500, s: z, ...MOM, mood: 'happy', arms: 'hold', t, babyRot: Math.sin(t * 3) * 4 });
    return s + floaters(t, 16, '#FFFFFF', 9);
  },
  end(t) {
    let s = bg('b6', '#D99AAE', '#EDB7B4', '#C98F86') + clouds(t, [[200, 360, 1.2], [880, 470, 1.1]]);
    s += glow(540, 1100, 680, '#FFF0DC', .75) + floor('#7E8A55');
    s += person({ x: 360, y: 880, s: .86, outfit: 'grandma', hairStyle: 'scarf', scarf: '#E8D6B8', mood: 'happy', arms: 'down', t, lean: 8 });
    s += person({ x: 730, y: 870, s: .88, ...MOM, mood: 'happy', arms: 'hold', t, lean: -8, babyRot: Math.sin(t * 2) * 4 });
    s += heart(545, 760 + Math.sin(t * 3) * 14, 1.4 + .1 * Math.sin(t * 6), '#D9465F');
    return s + floaters(t, 18, '#E86A86', 3);
  },
};
