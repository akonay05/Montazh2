// Cartoon character & prop library (SVG strings). Coordinates: head centre = (0,0).
export const SK = '#F2C9AE', SKD = '#D9A285', OUT = 'rgba(74,42,34,.38)', HAIR = '#2E1C16';
const lerp = (a, b, k) => a + (b - a) * k;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const ease = x => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
const sm = x => { x = clamp(x); return x * x * (3 - 2 * x); };
// deterministic random
function rnd(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

function eye(x, y, mood, look, skin) {
  const lx = x + look * 6;
  if (mood === 'closed' || mood === 'sleep')
    return `<path d="M${x - 22},${y + 8} Q${x},${y + 24} ${x + 22},${y + 8}" fill="none" stroke="${OUT}" stroke-width="5" stroke-linecap="round"/>`;
  if (mood === 'happy')
    return `<path d="M${x - 22},${y + 16} Q${x},${y - 6} ${x + 22},${y + 16}" fill="none" stroke="${OUT}" stroke-width="5" stroke-linecap="round"/>`;
  let s = `<ellipse cx="${x}" cy="${y}" rx="22" ry="26" fill="#fff" stroke="${OUT}" stroke-width="2.5"/>
  <circle cx="${lx}" cy="${y + 4}" r="15" fill="#5A3420"/><circle cx="${lx}" cy="${y + 4}" r="8" fill="#1d0f0a"/>
  <circle cx="${lx + 5}" cy="${y - 3}" r="5" fill="#fff"/><circle cx="${lx - 5}" cy="${y + 10}" r="2.2" fill="#fff"/>`;
  if (mood === 'tired' || mood === 'sad')
    s += `<path d="M${x - 26},${y + (mood === 'tired' ? 2 : -10)} Q${x},${y - (mood === 'tired' ? 12 : 22)} ${x + 26},${y + (mood === 'tired' ? 2 : -10)} L${x + 26},${y - 32} L${x - 26},${y - 32}Z" fill="${skin}"/>
    <path d="M${x - 24},${y + (mood === 'tired' ? 2 : -10)} Q${x},${y - (mood === 'tired' ? 12 : 22)} ${x + 24},${y + (mood === 'tired' ? 2 : -10)}" fill="none" stroke="${OUT}" stroke-width="5" stroke-linecap="round"/>`;
  else
    s += `<path d="M${x - 25},${y - 6} Q${x},${y - 34} ${x + 25},${y - 8}" fill="none" stroke="${OUT}" stroke-width="5.5" stroke-linecap="round"/>`;
  if (mood === 'tired') s += `<path d="M${x - 18},${y + 33} Q${x},${y + 42} ${x + 18},${y + 33}" fill="none" stroke="#B07A8A" stroke-width="3" opacity=".8"/>`;
  return s;
}

function face(o = {}) {
  const { mood = 'smile', hairStyle = 'bun', hair = HAIR, skin = SK, look = 0, tear = 0, scarf = '#4F72B0', stubble = false } = o;
  let s = '';
  // back hair
  if (hairStyle === 'bun') s += `<circle cx="0" cy="-122" r="50" fill="${hair}" stroke="${OUT}" stroke-width="3"/>
    <path d="M-30,-140 Q0,-160 30,-140" stroke="#5a382b" stroke-width="4" fill="none"/>
    <path d="M-110,-10 Q-128,130 -92,180 L92,180 Q128,130 110,-10Z" fill="${hair}" stroke="${OUT}" stroke-width="3"/>`;
  if (hairStyle === 'long') s += `<path d="M-112,-20 Q-150,200 -115,300 Q0,320 115,300 Q150,200 112,-20Z" fill="${hair}" stroke="${OUT}" stroke-width="3"/>`;
  if (hairStyle === 'scarf') s += `<path d="M-122,10 Q-128,-138 0,-140 Q128,-138 122,10 L138,170 Q0,215 -138,170Z" fill="${scarf}" stroke="${OUT}" stroke-width="3"/>
    ${[...Array(9)].map((_, i) => `<circle cx="${-100 + (i % 5) * 50}" cy="${100 + Math.floor(i / 5) * 40}" r="6" fill="#fff" opacity=".6"/>`).join('')}`;
  // ears
  s += `<ellipse cx="-88" cy="12" rx="14" ry="20" fill="${skin}" stroke="${OUT}" stroke-width="3"/><ellipse cx="88" cy="12" rx="14" ry="20" fill="${skin}" stroke="${OUT}" stroke-width="3"/>`;
  s += `<ellipse cx="0" cy="0" rx="90" ry="102" fill="${skin}" stroke="${OUT}" stroke-width="3"/>`;
  if (stubble) s += `<path d="M-70,40 Q0,130 70,40 Q60,100 0,104 Q-60,100 -70,40Z" fill="#6a4a40" opacity=".18"/>`;
  s += `<ellipse cx="-56" cy="48" rx="19" ry="11" fill="#F08080" opacity=".45"/><ellipse cx="56" cy="48" rx="19" ry="11" fill="#F08080" opacity=".45"/>`;
  const em = { smile: 'open', big: 'open', sad: 'sad', tired: 'tired', closed: 'closed', sleep: 'sleep', happy: 'happy', kiss: 'closed', surprised: 'open', neutral: 'open' }[mood] || 'open';
  s += eye(-36, 12, em, look, skin) + eye(36, 12, em, look, skin);
  // brows
  if (mood === 'sad' || mood === 'tired') s += `<path d="M-60,-36 Q-40,-40 -16,-54" stroke="${hair === HAIR ? '#3a2118' : hair}" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M60,-36 Q40,-40 16,-54" stroke="${hair === HAIR ? '#3a2118' : hair}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  else if (mood === 'surprised') s += `<path d="M-60,-48 Q-38,-66 -16,-50" stroke="#3a2118" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M60,-48 Q38,-66 16,-50" stroke="#3a2118" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  else s += `<path d="M-60,-40 Q-38,-52 -16,-44" stroke="#3a2118" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M60,-40 Q38,-52 16,-44" stroke="#3a2118" stroke-width="7" fill="none" stroke-linecap="round"/>`;
  s += `<path d="M-3,30 Q4,42 10,34" stroke="${SKD}" stroke-width="4" fill="none" stroke-linecap="round"/>`;
  const M = {
    smile: `<path d="M-22,60 Q0,80 22,60" stroke="#9C3B3B" stroke-width="5" fill="none" stroke-linecap="round"/>`,
    happy: `<path d="M-26,58 Q0,92 26,58 Q0,68 -26,58Z" fill="#A8323A" stroke="#7a2228" stroke-width="3"/>`,
    big: `<path d="M-30,56 Q0,98 30,56 Q0,66 -30,56Z" fill="#A8323A" stroke="#7a2228" stroke-width="3"/>`,
    sad: `<path d="M-16,72 Q0,62 16,72" stroke="#9C3B3B" stroke-width="5" fill="none" stroke-linecap="round"/>`,
    tired: `<path d="M-12,70 Q0,66 12,70" stroke="#9C3B3B" stroke-width="5" fill="none" stroke-linecap="round"/>`,
    closed: `<path d="M-14,64 Q0,72 14,64" stroke="#9C3B3B" stroke-width="5" fill="none" stroke-linecap="round"/>`,
    sleep: `<ellipse cx="0" cy="66" rx="7" ry="5" fill="#B5545A"/>`,
    kiss: `<ellipse cx="0" cy="64" rx="10" ry="12" fill="#D25A6A" stroke="#7a2228" stroke-width="3"/>`,
    surprised: `<ellipse cx="0" cy="66" rx="12" ry="15" fill="#7a2228"/>`,
    neutral: `<path d="M-12,66 L12,66" stroke="#9C3B3B" stroke-width="5" stroke-linecap="round"/>`,
  };
  s += M[mood] || M.smile;
  if (tear > 0) s += `<path d="M40,${44 + tear * 40} q-9,14 0,20 q9,-6 0,-20Z" fill="#9FD3FF" stroke="#5b9fd6" stroke-width="2" opacity="${clamp(tear * 3)}"/>`;
  // front hair
  if (hairStyle === 'bun' || hairStyle === 'long') s += `<path d="M-94,0 Q-96,-104 0,-108 Q96,-104 94,0 Q80,-60 34,-70 Q50,-50 40,-40 Q0,-80 -44,-62 Q-80,-50 -94,0Z" fill="${hair}" stroke="${OUT}" stroke-width="3"/>`;
  if (hairStyle === 'short') s += `<path d="M-96,-6 Q-112,-118 -10,-122 Q100,-130 98,-6 Q92,-56 60,-70 Q20,-60 -10,-76 Q-50,-60 -70,-64 Q-90,-44 -96,-6Z" fill="${hair}" stroke="${OUT}" stroke-width="3"/>
     ${[...Array(7)].map((_, i) => `<circle cx="${-80 + i * 27}" cy="${-100 - (i % 2) * 10}" r="20" fill="${hair}"/>`).join('')}`;
  if (hairStyle === 'scarf') s += `<path d="M-100,-30 Q-90,-118 0,-122 Q90,-118 100,-30 Q60,-80 0,-84 Q-60,-80 -100,-30Z" fill="${scarf}" stroke="${OUT}" stroke-width="3"/>
     <path d="M-20,100 L0,140 L20,100Z" fill="${scarf}" stroke="${OUT}" stroke-width="3"/>`;
  return s;
}

function baby(x, y, s = 1, rot = 0, awake = false) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})">
  <ellipse cx="10" cy="0" rx="104" ry="64" fill="#F7EEDC" stroke="${OUT}" stroke-width="3" transform="rotate(-10)"/>
  <path d="M-20,-55 Q70,-62 105,-8 Q80,52 0,62 Q46,14 -20,-55Z" fill="#A9D6C2" stroke="${OUT}" stroke-width="3"/>
  <path d="M10,30 Q50,20 90,-10" stroke="#8cc0aa" stroke-width="4" fill="none"/>
  <circle cx="-52" cy="-14" r="46" fill="${SK}" stroke="${OUT}" stroke-width="3"/>
  <path d="M-100,-22 Q-98,-76 -46,-66 Q-8,-58 -6,-24 Q-52,-50 -100,-22Z" fill="#F4B6C6" stroke="${OUT}" stroke-width="3"/>
  <circle cx="-54" cy="-72" r="9" fill="#F4B6C6" stroke="${OUT}" stroke-width="2"/>
  ${awake ? `<circle cx="-70" cy="-6" r="6" fill="#2a160f"/><circle cx="-38" cy="-6" r="6" fill="#2a160f"/><circle cx="-68" cy="-8" r="2" fill="#fff"/><circle cx="-36" cy="-8" r="2" fill="#fff"/>`
      : `<path d="M-78,-6 Q-70,2 -62,-6" stroke="${OUT}" stroke-width="3.5" fill="none" stroke-linecap="round"/><path d="M-46,-6 Q-38,2 -30,-6" stroke="${OUT}" stroke-width="3.5" fill="none" stroke-linecap="round"/>`}
  <ellipse cx="-80" cy="8" rx="9" ry="6" fill="#F08080" opacity=".5"/><ellipse cx="-24" cy="8" rx="9" ry="6" fill="#F08080" opacity=".5"/>
  <ellipse cx="-54" cy="16" rx="5" ry="4" fill="#C26070"/></g>`;
}

const OUTFITS = {
  mom: { top: '#2A2427', card: '#5E6F35', trim: '#7E8F4E', legs: '#2B2A33', shoe: '#1f1a1d' },
  grandma: { top: '#B0645A', card: '#8C4A44', trim: '#EAD2B8', legs: '#7A3F3A', shoe: '#3a2a40', dress: true },
  aunt: { top: '#3F7D6B', card: '#2E5E50', trim: '#CDE7DC', legs: '#2c2c3a', shoe: '#2a2030', dress: true },
  man: { top: '#23305E', card: '#23305E', trim: '#D49A2C', legs: '#3a3530', shoe: '#2a2020', stripes: true },
};

function bouquet(x, y, s = 1) {
  const cols = ['#E8455A', '#F7A8C0', '#FFD35C', '#E8455A', '#FFFFFF', '#F7A8C0'];
  let f = `<path d="M-30,40 L0,150 L30,40Z" fill="#F6E7C8" stroke="${OUT}" stroke-width="3"/>`;
  f += `<path d="M-45,10 L-60,-20 M45,10 L62,-18" stroke="#3E8E5A" stroke-width="10" stroke-linecap="round"/>`;
  [[-28, 0], [0, -14], [28, 2], [-14, 26], [16, 26], [0, 10]].forEach(([a, b], i) => {
    f += `<circle cx="${a}" cy="${b}" r="20" fill="${cols[i]}" stroke="${OUT}" stroke-width="2.5"/><circle cx="${a}" cy="${b}" r="6" fill="#F3C24A"/>`;
  });
  return `<g transform="translate(${x},${y}) scale(${s})">${f}</g>`;
}
function phone(x, y, s = 1, flash = 0) {
  return `<g transform="translate(${x},${y}) scale(${s})"><rect x="-36" y="-62" width="72" height="124" rx="14" fill="#1f2230" stroke="${OUT}" stroke-width="3"/>
  <rect x="-28" y="-52" width="56" height="100" rx="8" fill="#9fc4ff" opacity=".85"/>
  ${flash > 0 ? `<circle cx="0" cy="-40" r="${30 + flash * 50}" fill="#fff" opacity="${flash * .9}"/>` : ''}</g>`;
}
function balloon(x, y, c, t, i) {
  const sw = Math.sin(t * 2 + i) * 8;
  return `<path d="M${x + sw},${y + 70} Q${x - 10},${y + 160} ${x + 10},${y + 250}" stroke="#fff" stroke-width="2" fill="none" opacity=".8"/>
  <ellipse cx="${x + sw}" cy="${y}" rx="52" ry="64" fill="${c}" stroke="${OUT}" stroke-width="3"/>
  <ellipse cx="${x + sw - 18}" cy="${y - 22}" rx="10" ry="16" fill="#fff" opacity=".45"/>
  <path d="M${x + sw - 8},${y + 64} L${x + sw + 8},${y + 64} L${x + sw},${y + 74}Z" fill="${c}"/>`;
}
function heart(x, y, s, c = '#FF6B8B', op = 1) {
  return `<path transform="translate(${x},${y}) scale(${s})" d="M0,30 C-55,-8 -32,-54 0,-26 C32,-54 55,-8 0,30Z" fill="${c}" stroke="${OUT}" stroke-width="${3 / s}" opacity="${op}"/>`;
}
function sparkle(x, y, r, op = 1, c = '#FFE9A8') {
  return `<path transform="translate(${x},${y})" d="M0,${-r} Q${r * .15},${-r * .15} ${r},0 Q${r * .15},${r * .15} 0,${r} Q${-r * .15},${r * .15} ${-r},0 Q${-r * .15},${-r * .15} 0,${-r}Z" fill="${c}" opacity="${op}"/>`;
}
function candy(x, y, rot, c) {
  return `<g transform="translate(${x},${y}) rotate(${rot})"><path d="M-26,-10 L-14,0 L-26,10Z M26,-10 L14,0 L26,10Z" fill="${c}" stroke="${OUT}" stroke-width="2"/>
  <ellipse cx="0" cy="0" rx="16" ry="11" fill="${c}" stroke="${OUT}" stroke-width="2"/><path d="M-6,-8 L-2,8 M4,-8 L8,8" stroke="#fff" stroke-width="2" opacity=".6"/></g>`;
}

// full-body person. o: {x,y(head centre),s,outfit,arms,mood,hairStyle,hair,look,tear,rot,baby,t,flash,lean}
function person(o) {
  const O = OUTFITS[o.outfit || 'mom']; const t = o.t || 0;
  let b = `<ellipse cx="0" cy="830" rx="160" ry="26" fill="#000" opacity=".22"/>`;
  // legs / skirt
  if (O.dress) b += `<path d="M-125,430 Q0,410 125,430 L160,790 Q0,820 -160,790Z" fill="${O.legs}" stroke="${OUT}" stroke-width="3"/>`;
  else b += `<path d="M-110,440 L-100,800 L-14,800 L-6,520 L6,520 L14,800 L100,800 L110,440Z" fill="${O.legs}" stroke="${OUT}" stroke-width="3"/>`;
  b += `<ellipse cx="-60" cy="805" rx="52" ry="22" fill="${O.shoe}"/><ellipse cx="60" cy="805" rx="52" ry="22" fill="${O.shoe}"/>`;
  // neck + torso
  b += `<rect x="-26" y="80" width="52" height="80" fill="${SKD}" stroke="${OUT}" stroke-width="3"/>`;
  b += `<path d="M-118,160 Q0,120 118,160 Q140,300 132,470 Q0,492 -132,470 Q-140,300 -118,160Z" fill="${O.top}" stroke="${OUT}" stroke-width="3"/>`;
  if (O.stripes) b += `<path d="M-128,330 Q0,350 128,330 M-130,370 Q0,390 130,370" stroke="${O.trim}" stroke-width="14" fill="none"/>
     <path d="M-40,150 L0,210 L40,150" fill="#EDE6D8" stroke="${OUT}" stroke-width="3"/>`;
  else b += `<path d="M-118,160 Q-150,170 -146,240 L-138,472 Q-90,480 -50,474 L-36,168Z" fill="${O.card}" stroke="${OUT}" stroke-width="3"/>
     <path d="M118,160 Q150,170 146,240 L138,472 Q90,480 50,474 L36,168Z" fill="${O.card}" stroke="${OUT}" stroke-width="3"/>
     <path d="M-38,168 L-52,472 M38,168 L52,472" stroke="${O.trim}" stroke-width="12"/>`;
  // arms
  const arm = (d, hx, hy) => `<path d="${d}" stroke="${OUT}" stroke-width="62" fill="none" stroke-linecap="round"/><path d="${d}" stroke="${O.card}" stroke-width="54" fill="none" stroke-linecap="round"/>
     <circle cx="${hx}" cy="${hy}" r="26" fill="${SK}" stroke="${OUT}" stroke-width="3"/>`;
  let front = '';
  const a = o.arms || 'down';
  if (a === 'down') front += arm('M-116,190 Q-158,300 -146,420', -146, 436) + arm('M116,190 Q158,300 146,420', 146, 436);
  if (a === 'hold') { front += (o.baby !== false ? baby(30, 268, .95, -6 + (o.babyRot || 0)) : '') + arm('M-116,190 Q-176,330 -40,340', -30, 340) + arm('M116,190 Q170,310 70,320', 60, 318); }
  if (a === 'flowers') front += arm('M116,190 Q158,300 146,420', 146, 436) + bouquet(-70, 150, 1) + arm('M-116,190 Q-170,320 -70,270', -66, 262);
  if (a === 'phone') front += arm('M-116,190 Q-170,330 -34,300', -30, 300) + arm('M116,190 Q170,330 34,300', 30, 300) + phone(0, 250, 1, o.flash || 0) + `<circle cx="-34" cy="296" r="24" fill="${SK}" stroke="${OUT}" stroke-width="3"/><circle cx="34" cy="296" r="24" fill="${SK}" stroke="${OUT}" stroke-width="3"/>`;
  if (a === 'camera') front += arm('M116,190 Q158,300 146,420', 146, 436) + arm('M-116,190 Q-180,120 -110,40', -104, 30) + phone(-104, -20, 1, o.flash || 0);
  if (a === 'balloon') front += arm('M-116,190 Q-158,300 -146,420', -146, 436) + arm('M116,190 Q190,100 160,-40', 160, -52);
  if (a === 'reach') front += arm('M-116,190 Q-158,300 -146,420', -146, 436) + arm('M116,190 Q20,330 -120,250', -128, 246);
  if (a === 'none') front += '';
  const head = `<g transform="rotate(${o.lean || 0}, 0, 100)">${face(o)}</g>`;
  return `<g transform="translate(${o.x},${o.y}) rotate(${o.rot || 0},0,500) scale(${o.s || 1})" ${o.filter ? `filter="url(#${o.filter})"` : ''} opacity="${o.op ?? 1}">${b}${head}${front}</g>`;
}

export { lerp, clamp, ease, sm, rnd, face, baby, OUTFITS, bouquet, heart, sparkle, person };
