// Scenes (one per story beat). Times come from timing.js (CARDS: subtitle cards with per-word times).
const NS = 9;
const SC = [];
for (let k = 1; k <= NS; k++) {
  const c = CARDS.find(c => c.s === k), n = CARDS.find(c => c.s === k + 1);
  SC.push({ k, start: k === 1 ? 0 : c.start - .2, end: n ? n.start - .2 : TOTAL });
}
const nrm = s => s.toLowerCase().replace(/[^\p{L}]/gu, '');
// time of the n-th word in scene s starting with `w`
function T(s, w, n = 0) {
  for (const c of CARDS) if (c.s === s) for (const x of c.words) if (nrm(x.w).startsWith(nrm(w)) && n-- === 0) return x.t;
  console.error('no word', s, w); return 0;
}
const pop = (t, t0, d = .45) => back((t - t0) / d);
const fin = (t, t0, d = .35) => ease((t - t0) / d);

// tree positions (scene 6)
const TR = { base: [540, 1120], b: [[250, 800], [540, 760], [830, 800]], dos: [540, 560], jie: [540, 360] };

const SCENE_FN = {
  1(t, u) { // HOOK: steppe at dusk, huge «АЛАТАУ!»
    let s = sky('s1', [[0, '#1E1640'], [.45, '#5B2F6B'], [.75, '#C8607A'], [1, '#F2A65A']]);
    s += stars(t, 40, 700) + glow(540, 1050, 520, '#FFC46B', .7);
    s += clouds(t, 520, '#F7B48A', .3);
    s += mountains(820, '#6C3F78', '#3a2350', true, 3) + hills(1150, '#3b2448', 50, 2);
    for (let i = 0; i < 7; i++) s += warrior(150 + i * 130 + (i % 2) * 20, 1190 + (i % 2) * 30, .55 + (i % 2) * .08, t, i, i % 3 === 1 ? '#C8283A' : i % 3 === 2 ? '#E3B54A' : '');
    s += hills(1250, '#2a1a35', 30, 5) + grass(1300, '#2a1a35', '#4a2f55', t, 80);
    // title
    const k = pop(t, .15, .55), shake = t < .9 ? Math.sin(t * 60) * (1 - t / .9) * 10 : 0;
    s += `<defs><linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF1B0"/><stop offset=".5" stop-color="#FFD34D"/><stop offset="1" stop-color="#E08A1E"/></linearGradient></defs>`;
    s += `<g transform="translate(${540 + shake},560) scale(${k}) rotate(-3)">` + glow(0, -60, 520, '#FFB347', .55) +
      `<text x="0" y="0" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="168" fill="#2a1208" stroke="#2a1208" stroke-width="34" stroke-linejoin="round" transform="translate(0,14)">АЛАТАУ!</text>
      <text x="0" y="0" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="168" fill="url(#gold)" stroke="#5a2a0c" stroke-width="10" stroke-linejoin="round" paint-order="stroke">АЛАТАУ!</text></g>`;
    s += pill(540, 330, 'ҚОҢЫРАТ ҰРАНЫ', { size: 40, sc: pop(t, .7), op: fin(t, .7) });
    s += pill(540, 760, 'ҚАЙ АТАДАН?', { size: 46, bg: '#B8283C', fg: '#fff', sc: pop(t, T(1, 'атадан')), op: fin(t, T(1, 'атадан')), rot: 2 });
    return s;
  },
  2(t, u, sc) { // Құлшығаш portrait + chain МЕЛДЕ БИ → КӨКТІҢҰЛЫ → ҚҰЛШЫҒАШ
    let s = sky('s2', [[0, '#8FB7D9'], [.5, '#C9DCE8'], [1, '#E9EEDD']]);
    s += `<g filter="url(#blur6)">` + clouds(t, 250, '#fff', .6) + mountains(700, '#8fa3bf', '#5f6f8a', true, 7) + hills(1000, '#7fa36a', 30, 1) + yurt(170, 1060, .55) + yurt(930, 1050, .45) + `</g>`;
    s += grass(1080, '#6c9a55', '#4f7d3d', t, 120);
    const t1 = T(2, 'Көктіңұлына'), t2 = T(2, 'туған'), t3 = T(2, 'Мелде'), t4 = T(2, 'емес');
    const look = t > t2 ? -.6 : 0, mood = t > t4 ? 'stern' : t > sc.start + .4 ? 'smile' : 'neutral';
    s += person({ x: 540, y: 1000 + 30 * (1 - ease(u * 4)), s: 1.45, t, hat: 'kalpak', robe: '#2F6E8E', mood, look, seed: 2 });
    // chain
    const yQ = 640, yK = 450, yM = 260;
    s += link(540, yK + 30, 540, yQ - 32, fin(t, t1, .5), GOLD, 7);
    s += link(540, yM + 30, 540, yK - 32, fin(t, t3, .5), GOLD, 7);
    if (t > t2) { // doubt: dashed red line on the side from Melde bi to Құлшығаш
      const k = fin(t, t2 + .3, .6);
      s += `<path d="M${640},${yM} Q${830},${(yM + yQ) / 2} ${640},${yQ}" fill="none" stroke="#C8283A" stroke-width="6" stroke-dasharray="14 12" opacity="${k * (t > t3 ? 1 : 0)}"/>`;
      if (t > t4) {
        const x = pop(t, t4, .4);
        s += `<g transform="translate(790,${(yM + yQ) / 2}) scale(${x}) rotate(-8)"><circle r="56" fill="#C8283A" stroke="#fff" stroke-width="6"/><path d="M-24,-24 L24,24 M24,-24 L-24,24" stroke="#fff" stroke-width="12" stroke-linecap="round"/></g>`;
        s += pill(790, (yM + yQ) / 2 + 100, 'ТУҒАН ӘКЕСІ ЕМЕС', { size: 28, bg: '#fff', fg: '#C8283A', sc: pop(t, t4 + .15), op: fin(t, t4 + .15) });
      }
    }
    s += pill(540, yM, 'МЕЛДЕ БИ', { size: 38, sc: pop(t, t3), op: fin(t, t3) });
    s += pill(540, yK, 'КӨКТІҢҰЛЫ', { size: 40, sc: pop(t, t1), op: fin(t, t1) });
    s += pill(540, yQ, 'ҚҰЛШЫҒАШ', { size: 58, bg: '#B8283C', fg: '#fff', sc: pop(t, sc.start + .15, .55), glowC: '#FFD34D' });
    return s;
  },
  3(t, u, sc) { // chart: ОРЫН БИ → МЕЛДЕ БИ / ЖЫҒАЛЫ → ҚҰЛШЫҒАШ, ҚОЖАХМЕТ
    let s = `<rect width="${W}" height="${H}" fill="#2B1A16"/>` + glow(540, 650, 700, '#5a3324', .8) + stars(t, 50, 1900, 11);
    const tO = sc.start + .1, tC = T(3, 'Мелде'), tJ = T(3, 'Жығалы', 1), tD = T(3, 'қайтыс'), tA = T(3, 'артында'), tQ = T(3, 'Құлшығаш'), tK = T(3, 'Қожахмет');
    const P = { o: [520, 330], m: [290, 560], j: [730, 560], q: [560, 820], k: [880, 820] };
    s += link(...P.o, ...P.m, fin(t, tC, .5)) + link(...P.o, ...P.j, fin(t, tC + .9, .5));
    const dead = fin(t, tD, .8);
    s += link(...P.j, ...P.q, fin(t, tA + .4, .5)) + link(...P.j, ...P.k, fin(t, tA + .6, .5));
    s += pill(...P.o, 'ОРЫН БИ', { size: 46, sc: pop(t, tO), op: fin(t, tO) });
    s += pill(...P.m, 'МЕЛДЕ БИ', { size: 40, sc: pop(t, tC), op: fin(t, tC) });
    const hl = t > tJ && t < tD + .3;
    s += pill(...P.j, 'ЖЫҒАЛЫ МЫРЗА', { size: 40, sc: pop(t, tC + .9), op: fin(t, tC + .9) * (1 - .45 * dead), bg: hl ? '#FFD34D' : dead > .5 ? '#8a7f78' : CREAM, glowC: hl ? '#FFB347' : '' });
    s += pill(P.j[0], P.j[1] - 78, 'ЖИДЕЛІ-БАЙСЫН', { size: 24, bg: '#3e2a22', fg: '#F6D9A0', stroke: '#F6D9A0', sc: pop(t, tJ + .4), op: fin(t, tJ + .4) * (1 - fin(t, tA)) });
    if (t > tD) s += pill(P.j[0] + 10, P.j[1] + 74, 'жас кезінде қайтыс болған', { size: 24, bg: '#5b4a45', fg: '#eee', stroke: '#2a1a16', op: fin(t, tD) * (1 - fin(t, tQ)) * .95, sc: pop(t, tD) });
    s += pill(...P.q, 'ҚҰЛШЫҒАШ', { size: 40, sc: pop(t, tQ), op: fin(t, tQ), bg: '#FFD34D', glowC: '#FFB347' });
    s += pill(...P.k, 'ҚОЖАХМЕТ', { size: 36, sc: pop(t, tK), op: fin(t, tK) });
    // two little boys appear under the nodes
    if (t > tA) {
      const k = fin(t, tA + .2, .6);
      s += person({ x: 410, y: 1120 + 60 * (1 - k), s: .62, t, hat: 'takiya', hatColor: '#C8283A', robe: '#2F7F6E', kid: true, mood: 'sad', seed: 4, op: k });
      s += person({ x: 690, y: 1150 + 60 * (1 - k), s: .56, t, hat: 'takiya', hatColor: '#2F6E8E', robe: '#B8762A', kid: true, mood: 'sad', seed: 5, op: k, look: -.5 });
    }
    return s;
  },
  4(t, u, sc) { // yurt interior: Жезбике + two boys; Мелде би (әмеңгерлік)
    let s = `<rect width="${W}" height="${H}" fill="#3a2016"/>`;
    s += glow(540, 160, 700, '#FFB55E', .9);
    for (let i = 0; i < 26; i++) { const a = Math.PI * (i / 25); s += `<path d="M540,140 L${540 + Math.cos(a) * 1500},${140 + Math.sin(a) * 1500}" stroke="#7a4a2c" stroke-width="16"/><path d="M540,140 L${540 + Math.cos(a) * 1500},${140 + Math.sin(a) * 1500}" stroke="#c98a52" stroke-width="5" opacity=".7"/>`; }
    s += `<circle cx="540" cy="140" r="120" fill="#FFE7A8" stroke="#7a4a2c" stroke-width="18"/><path d="M420,140 H660 M540,20 V260 M455,55 L625,225 M625,55 L455,225" stroke="#7a4a2c" stroke-width="10"/>`;
    s += `<g filter="url(#blur6)"><path d="M0,900 Q540,700 1080,900 L1080,1920 L0,1920Z" fill="#8b1f2c"/><path d="M0,980 Q540,780 1080,980" stroke="${GOLD}" stroke-width="10" fill="none" opacity=".6"/></g>`;
    const tZ = T(4, 'Жезбикені'), tM = T(4, 'Мелде'), tA = T(4, 'әмеңгерлікпен'), tB = T(4, 'балаларды');
    const mk = sm((t - tM + .1) / .9);
    s += person({ x: 860 + 300 * (1 - mk), y: 780, s: 1.15, t, hat: 'borik', hatColor: '#2F6E5E', robe: '#3f6b3a', beard: 'white', mood: t > tB ? 'smile' : 'neutral', look: -.7, seed: 8, op: mk });
    s += person({ x: lerp(540, 380, mk), y: 820, s: 1.15, t, hat: 'jaulyk', robe: '#8E2234', braids: true, mood: t > tB ? 'smile' : 'sad', look: mk > .5 ? .6 : 0, seed: 3 });
    s += person({ x: 260, y: 1260, s: .7, t, hat: 'takiya', hatColor: '#C8283A', robe: '#2F7F6E', kid: true, mood: t > tB ? 'smile' : 'neutral', seed: 4 });
    s += person({ x: 600, y: 1290, s: .64, t, hat: 'takiya', hatColor: '#2F6E8E', robe: '#B8762A', kid: true, mood: t > tB ? 'smile' : 'neutral', seed: 5, look: .4 });
    s += pill(380, 470, 'ЖЕЗБИКЕ', { size: 46, bg: '#B8283C', fg: '#fff', sc: pop(t, tZ), op: fin(t, tZ) });
    s += pill(860, 430, 'МЕЛДЕ БИ', { size: 38, sc: pop(t, tM + .3), op: fin(t, tM + .3) });
    s += pill(540, 330, 'ӘМЕҢГЕРЛІК', { size: 34, bg: '#FFD34D', sc: pop(t, tA), op: fin(t, tA) * (1 - fin(t, tB)), glowC: '#FFB347' });
    for (let i = 0; i < 6; i++) { const p = ((t - tB) * .45 + i / 6) % 1; if (t > tB) s += `<path transform="translate(${300 + rnd(i) * 500},${1050 - p * 500}) scale(${.8 + rnd(i + 2) * .5})" d="M0,10 C-30,-20 -14,-40 0,-22 C14,-40 30,-20 0,10Z" fill="#FF7A8C" opacity="${Math.sin(p * Math.PI) * fin(t, tB)}"/>`; }
    return s;
  },
  5(t, u, sc) { // «Көктің ұлы»: sky rays + cradle -> КӨКТІҢҰЛЫ + ҚҰЛШЫҒАШ
    const tT = T(5, 'Тәңірберді'), tK = T(5, 'Көктің'), tS = T(5, 'Сондықтан'), tQ = T(5, 'Құлшығашты'), tQ2 = T(5, 'қосқан');
    let s = sky('s5', [[0, '#0E1638'], [.55, '#263A7A'], [1, '#4B3A78']]) + stars(t, 70, 1900, 4);
    const ray = fin(t, tK - .2, .8);
    s += `<g opacity="${.25 + .6 * ray}">`; for (let i = 0; i < 18; i++) { const a = Math.PI * (.08 + .84 * i / 17) + Math.sin(t * .4) * .03; s += `<path d="M540,-80 L${540 + Math.cos(a) * 1900 - 30},${-80 + Math.sin(a) * 1900} L${540 + Math.cos(a) * 1900 + 30},${-80 + Math.sin(a) * 1900}Z" fill="#FFE29A" opacity=".13"/>`; } s += `</g>`;
    s += glow(540, -40, 600, '#FFE29A', .6 + .3 * ray);
    const out = fin(t, tS, .5);
    s += `<g opacity="${1 - out}">` + clouds(t, 1320, '#8d7fc0', .5, 3) + besik(540, 1080, 1.35 + .05 * u, t) + `</g>`;
    s += `<g opacity="${1 - out}">` + pill(540, 560, 'ТӘҢІРБЕРДІ', { size: 50, sc: pop(t, tT), op: fin(t, tT) }) +
      pill(540, 700, '«КӨКТІҢ ҰЛЫ»', { size: 62, bg: '#FFD34D', sc: pop(t, tK), op: fin(t, tK), glowC: '#FFE29A', rot: -2 }) +
      pill(540, 410, 'МЕЛДЕ БИ + ЖЕЗБИКЕ', { size: 30, bg: '#2b2350', fg: '#F6EBDD', stroke: '#F6EBDD', sc: pop(t, sc.start + .2), op: fin(t, sc.start + .2) }) + `</g>`;
    if (t > tS) {
      const k = fin(t, tQ, .6);
      s += pill(540, 520, 'КӨКТІҢҰЛЫ', { size: 60, bg: '#FFD34D', sc: pop(t, tS), op: out, glowC: '#FFE29A' });
      s += `<path d="M540,${580} V${lerp(580, 760, k)}" stroke="${GOLD}" stroke-width="8"/>`;
      s += pill(540, 840, 'ҚҰЛШЫҒАШ', { size: 52, bg: '#B8283C', fg: '#fff', sc: pop(t, tQ), op: k });
      s += pill(820, 690, 'ҚОСЫЛҒАН', { size: 28, bg: '#fff', fg: '#2F7F3E', stroke: '#2F7F3E', sc: pop(t, tQ2), op: fin(t, tQ2), rot: 6 });
      s += person({ x: 540, y: 1290 + 80 * (1 - k), s: 1.0, t, hat: 'kalpak', robe: '#2F6E8E', mood: 'smile', seed: 2, op: k });
    }
    return s;
  },
  6(t, u, sc) { // tree: ҚҰЛШЫҒАШ → ӨТЕУЛІ, ЖОРЫТПАС, САРЫ → ДОСАЙ → ЖИЕНӘЛІ
    let s = sky('s6', [[0, '#2a1a3e'], [.6, '#6b3a5e'], [1, '#c26a52']]) + stars(t, 40, 900, 21) + glow(540, 700, 700, '#ffb36b', .35);
    s += hills(1300, '#3b2440', 40, 4) + grass(1330, '#33203a', '#4b3052', t, 60);
    const tQ = sc.start + .1, tB = [T(6, 'Өтеулі'), T(6, 'Жорытпас'), T(6, 'Сары')], tJ = T(6, 'Жорытпастан'), tD = T(6, 'Досай'), tE = T(6, 'Жиенәлі');
    const [bx, by] = TR.base;
    // trunk
    const gk = fin(t, tQ, .8);
    s += `<path d="M${bx - 60},${by + 210} Q${bx - 26},${by + 40} ${bx - 18},${by - 200 * gk} L${bx + 18},${by - 200 * gk} Q${bx + 26},${by + 40} ${bx + 60},${by + 210}Z" fill="#6b4630" stroke="${OL}" stroke-width="4"/>`;
    const br = (i, k) => { const [x, y] = TR.b[i]; const sx = bx, sy = by - 200; return `<path d="M${sx},${sy} Q${lerp(sx, x, .3)},${lerp(sy, y, .9)} ${lerp(sx, x, k)},${lerp(sy, y, k)}" stroke="#6b4630" stroke-width="${30 - i % 2 * 4}" fill="none" stroke-linecap="round"/><path d="M${sx},${sy} Q${lerp(sx, x, .3)},${lerp(sy, y, .9)} ${lerp(sx, x, k)},${lerp(sy, y, k)}" stroke="${OL}" stroke-width="3" fill="none" opacity=".35"/>`; };
    for (let i = 0; i < 3; i++) s += br(i, fin(t, tB[i] - .5, .5));
    // leaves
    for (let i = 0; i < 40; i++) { const a = rnd(i) * Math.PI * 2, r = 120 + rnd(i + 4) * 330, x = 540 + Math.cos(a) * r * 1.2, y = 620 + Math.sin(a) * r * .55; const k = fin(t, tB[0] + rnd(i + 8) * 1.4, .4); s += `<ellipse cx="${x}" cy="${y + Math.sin(t + i) * 4}" rx="${34 * k}" ry="${20 * k}" fill="${i % 3 ? '#4f8a4a' : '#6fae5b'}" opacity=".55" transform="rotate(${rnd(i + 2) * 180},${x},${y})"/>`; }
    // Жорытпас line upward
    s += link(TR.b[1][0], TR.b[1][1] - 40, TR.dos[0], TR.dos[1] + 34, fin(t, tJ + .2, .5), '#FFD34D', 7);
    s += link(TR.dos[0], TR.dos[1] - 34, TR.jie[0], TR.jie[1] + 40, fin(t, tD + .5, .5), '#FFD34D', 7);
    s += pill(bx, by + 60, 'ҚҰЛШЫҒАШ', { size: 46, bg: '#B8283C', fg: '#fff', sc: pop(t, tQ) });
    ['ӨТЕУЛІ', 'ЖОРЫТПАС', 'САРЫ'].forEach((n, i) => {
      const hl = i === 1 && t > tJ;
      s += pill(TR.b[i][0], TR.b[i][1], n, { size: 38, sc: pop(t, tB[i]), op: fin(t, tB[i]), bg: hl ? '#FFD34D' : CREAM, glowC: hl ? '#FFB347' : '' });
    });
    s += pill(...TR.dos, 'ДОСАЙ', { size: 40, sc: pop(t, tD), op: fin(t, tD) });
    s += pill(...TR.jie, 'ЖИЕНӘЛІ', { size: 56, bg: '#FFD34D', sc: pop(t, tE), op: fin(t, tE), glowC: '#FFB347' });
    s += pill(540, 200, 'ҚҰЛШЫҒАШ ҰРПАҒЫ', { size: 30, bg: '#2a1a3e', fg: CREAM, stroke: CREAM, op: fin(t, tQ + .3) });
    return s;
  },
  7(t, u, sc) { // batyr with banner + army
    const tA = T(7, 'Алатау'), tN = T(7, 'Аңыз'), tB = T(7, 'бүкіл'), tU = T(7, 'ұранына');
    let s = sky('s7', [[0, '#2a1540'], [.45, '#7a2f5a'], [.75, '#E0704A'], [1, '#F6B25A']]);
    s += glow(540, 980, 560, '#FFD08A', .8) + clouds(t, 450, '#F59B7A', .35, 2);
    s += mountains(760, '#5a2f5e', '#2a1838', true, 12);
    const army = fin(t, tB - .3, 1.2);
    for (let i = 0; i < 12; i++) s += `<g opacity="${.5 + .5 * army}">` + warrior(40 + i * 92, 1080 + (i % 3) * 18, .5, t, i, i % 2 ? '#C8283A' : '#E3B54A') + `</g>`;
    s += hills(1120, '#2a1838', 30, 9);
    // big banner behind the hero
    const w = Math.sin(t * 3);
    s += `<path d="M820,1200 L840,260" stroke="#3b2219" stroke-width="12"/><path d="M836,280 Q960,${300 + w * 20} 1080,${290 + w * 10} L1080,${500 + w * 14} Q960,${520 + w * 20} 828,${480}Z" fill="#B8283C" stroke="${OL}" stroke-width="4"/>
      <path d="M900,360 L940,360 L940,440 M900,360 L900,440 M960,360 L1000,360 L1000,440 M960,360 L960,440" stroke="${GOLD}" stroke-width="9" fill="none" transform="translate(0,${w * 8})"/><circle cx="840" cy="250" r="16" fill="${GOLD}"/>`;
    s += person({ x: 500, y: 900, s: 1.35, t, hat: 'helmet', robe: '#8E2234', armor: true, beard: 'mustache', mood: t > tU ? 'open' : 'stern', seed: 9, talk: t > tU ? .5 + .5 * Math.sin(t * 9) : 0 });
    s += pill(500, 380, 'ЖИЕНӘЛІ', { size: 40, sc: pop(t, sc.start + .2), op: fin(t, sc.start + .2) * (1 - fin(t, tA)) });
    s += pill(500, 380, 'АЛАТАУ БАТЫР', { size: 60, bg: '#FFD34D', sc: pop(t, tA), op: fin(t, tA), glowC: '#FFB347', rot: -2 });
    s += pill(170, 230, 'АҢЫЗ', { size: 32, bg: '#2a1540', fg: CREAM, stroke: CREAM, sc: pop(t, tN), op: fin(t, tN) });
    if (t > tU) for (let i = 0; i < 5; i++) {
      const k = fin(t, tU + i * .12, .4), p = [[180, 560], [880, 640], [150, 800], [930, 860], [260, 300]][i];
      s += pill(p[0], p[1] - 30 * k, 'АЛАТАУ!', { size: 30 + (i % 2) * 6, bg: '#B8283C', fg: '#fff', sc: pop(t, tU + i * .12), op: k, rot: (i % 2 ? 6 : -6) });
    }
    return s;
  },
  8(t, u, sc) { // ұран + таңба cards
    const tU = T(8, 'Алатау'), tT = T(8, 'таңбасы'), tB = T(8, 'босаға');
    let s = `<rect width="${W}" height="${H}" fill="#6E1A26"/>`;
    // koshkar-muiz ornament pattern
    for (let r = 0; r < 9; r++) for (let c = 0; c < 5; c++) { const x = c * 240 + (r % 2) * 120, y = r * 230 - 40; s += `<path transform="translate(${x},${y})" d="M0,-40 Q-50,-40 -50,0 Q-50,30 -22,30 Q-6,30 -6,12 M0,-40 Q50,-40 50,0 Q50,30 22,30 Q6,30 6,12 M0,-40 V60" fill="none" stroke="#8E2A38" stroke-width="10" stroke-linecap="round"/>`; }
    s += glow(540, 800, 700, '#C8283A', .6);
    const card = (y, k, label, val, icon) => `<g transform="translate(540,${y}) scale(${k})" opacity="${clamp(k * 2)}" filter="url(#sticker)">
      <rect x="-400" y="-180" width="800" height="360" rx="44" fill="${CREAM}" stroke="${OL}" stroke-width="5"/>
      <text x="0" y="-90" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="44" fill="#8E2234">${label}</text>${icon}
      <text x="${icon ? 70 : 0}" y="60" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="104" fill="${OL}">${val}</text></g>`;
    s += pill(540, 260, 'ҚҰЛШЫҒАШ', { size: 52, bg: '#FFD34D', sc: pop(t, sc.start + .1) });
    s += card(560, pop(t, tU - .35, .55), 'ҰРАНЫ', '«АЛАТАУ!»', '');
    const tam = `<g transform="translate(-250,30)"><path d="M-60,70 L-60,-50 L60,-50 L60,70" fill="none" stroke="#B8283C" stroke-width="26" stroke-linejoin="miter"/></g>`;
    s += card(1000, pop(t, tT - .2, .55), 'ТАҢБАСЫ', 'БОСАҒА', tam);
    if (t > tB) s += glow(540, 1000, 500, '#FFD34D', .3 * fin(t, tB));
    return s;
  },
  9(t, u, sc) { // host looks at camera: «Сіз қай атадансыз?»
    const tK = T(9, 'Комментарийге');
    let s = sky('s9', [[0, '#0B1030'], [.6, '#18225A'], [1, '#2a2050']]) + streaks(t, .07) + stars(t, 80, 1700, 31);
    s += `<g filter="url(#blur6)">` + hills(1180, '#1a1638', 40, 3) + yurt(200, 1220, .5, '#cfc8e0') + yurt(880, 1230, .42, '#cfc8e0') + `</g>`;
    s += person({ x: 300, y: 1060, s: .75, t, hat: 'kimeshek', robe: '#5b2a6e', mood: 'smile', seed: 12, look: .4 });
    s += person({ x: 800, y: 1070, s: .72, t, hat: 'borik', hatColor: '#2F6E5E', robe: '#3f6b3a', beard: 'white', mood: 'smile', seed: 13, look: -.4 });
    s += person({ x: 540, y: 960, s: 1.25, t, hat: 'kalpak', robe: '#B8762A', beard: 'goatee', mood: t > tK + .6 ? 'wink' : 'smile', seed: 14, talk: 0 });
    s += pill(540, 330, 'СІЗ ҚАЙ АТАДАНСЫЗ?', { size: 46, bg: '#fff', sc: pop(t, sc.start + .2), op: fin(t, sc.start + .2) });
    const b = Math.abs(Math.sin(t * 5)) * 10;
    s += pill(540, 470 + b * (t > tK ? 1 : 0), 'КОММЕНТАРИЙГЕ ЖАЗ ↓', { size: 42, bg: '#FFD34D', sc: pop(t, tK), op: fin(t, tK), glowC: '#FFB347' });
    return s;
  },
};
