// «Көпшілік қайда — бәрі сонда» — 3D scene. window.draw(t) renders the frame at time t (seconds), deterministic.
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';

const W = 1080, H = 1920, TOTAL = 34.2;
window.TOTAL_DUR = TOTAL;

// ---------- helpers ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const lerp = (a, b, k) => a + (b - a) * k;
const easeOutBack = x => { const c = 1.6; x = clamp(x); return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

// ---------- renderer / scene ----------
const stage = document.getElementById('stage');
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.setClearColor(0x060607, 1);
stage.insertBefore(renderer.domElement, stage.firstChild);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x131315, 0.03);
{ // screen-space background gradient (soft grey glow at the top, like a studio spotlight)
  const c = document.createElement('canvas'); c.width = 270; c.height = 480; const g = c.getContext('2d');
  const gr = g.createRadialGradient(135, 0, 0, 135, 0, 330);
  gr.addColorStop(0, '#5c5e64'); gr.addColorStop(.35, '#2a2b2f'); gr.addColorStop(.6, '#18191c'); gr.addColorStop(1, '#131315');
  g.fillStyle = gr; g.fillRect(0, 0, 270, 480);
  scene.background = new THREE.CanvasTexture(c); scene.background.colorSpace = THREE.SRGBColorSpace;
}
const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 300);

// floor: mirror underneath + glossy dark layer on top
const mirror = new Reflector(new THREE.PlaneGeometry(400, 400), { textureWidth: 540, textureHeight: 960, color: 0x8a8a8a });
mirror.rotation.x = -Math.PI / 2; scene.add(mirror);
{ // render the reflection without the screen-space background (it would smear into rectangles)
  const orig = mirror.onBeforeRender.bind(mirror);
  mirror.onBeforeRender = (...a) => { const bg = scene.background; scene.background = null; orig(...a); scene.background = bg; };
}
const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400),
  new THREE.MeshStandardMaterial({ color: 0x0b0b0d, roughness: .38, metalness: .15, transparent: true, opacity: .8 }));
floor.rotation.x = -Math.PI / 2; floor.position.y = .003; floor.receiveShadow = true; scene.add(floor);

// lights
const hemi = new THREE.HemisphereLight(0xb8bec8, 0x070707, .55); scene.add(hemi);
const key = new THREE.SpotLight(0xf2f2f5, 900, 0, .62, 1, 2);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0004; key.shadow.camera.near = 4; key.shadow.camera.far = 160;
scene.add(key, key.target);
const rim = new THREE.DirectionalLight(0xc9d2e0, 1.3); scene.add(rim, rim.target);
const fill = new THREE.DirectionalLight(0xdde3ee, .9); scene.add(fill, fill.target);
const heroSpot = new THREE.SpotLight(0xffffff, 0, 0, .26, .9, 2); scene.add(heroSpot, heroSpot.target);
const goldSpot = new THREE.SpotLight(0xffc670, 0, 0, .35, .7, 2); scene.add(goldSpot, goldSpot.target);
const pathLight = new THREE.PointLight(0xffbf66, 0, 9, 2); scene.add(pathLight);
const cubeLight = new THREE.PointLight(0xff3020, 0, 6, 2); scene.add(cubeLight);

// glow sprite texture
function glowTex(inner = 'rgba(255,255,255,1)') {
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  gr.addColorStop(0, inner); gr.addColorStop(.25, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c);
}
const GLOW = glowTex();
const glow = (color, size) => {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
  s.scale.set(size, size, 1); scene.add(s); return s;
};

// ---------- character model ----------
const GEO = {
  torso: new THREE.CapsuleGeometry(.2, .34, 8, 20),
  head: new THREE.SphereGeometry(.175, 28, 20),
  leg: new THREE.CapsuleGeometry(.085, .42, 6, 12),
  arm: new THREE.CapsuleGeometry(.064, .38, 6, 12),
};
const PARTS = ['torso', 'head', 'legL', 'legR', 'armL', 'armR'];
const partGeo = p => GEO[p.startsWith('leg') ? 'leg' : p.startsWith('arm') ? 'arm' : p];
const _m = new THREE.Matrix4(), _r = new THREE.Matrix4(), _t = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler();
const _v = new THREE.Vector3(), _s = new THREE.Vector3();
// st: {x,y,z,rot,scale,phase,walk,carry,spread,headYaw}
function poseMatrices(st, out) {
  const root = new THREE.Matrix4().compose(_v.set(st.x, st.y || 0, st.z), _q.setFromEuler(_e.set(0, st.rot, 0)), _s.setScalar(st.scale));
  const sw = Math.sin(st.phase) * .55 * st.walk, bob = Math.abs(Math.cos(st.phase)) * .035 * st.walk;
  const lean = .06 * st.walk;
  const T = (x, y, z) => new THREE.Matrix4().makeTranslation(x, y, z);
  const R = (x, y, z) => new THREE.Matrix4().makeRotationFromEuler(_e.set(x, y, z));
  const body = root.clone().multiply(T(0, bob, 0)).multiply(T(0, .82, 0)).multiply(R(lean, 0, 0)).multiply(T(0, -.82, 0));
  out.torso.copy(body).multiply(T(0, 1.13, 0));
  out.head.copy(body).multiply(T(0, 1.56, 0)).multiply(R(0, st.headYaw || 0, 0));
  out.legL.copy(root).multiply(T(-.1, .8 + bob, 0)).multiply(R(sw, 0, 0)).multiply(T(0, -.27, 0));
  out.legR.copy(root).multiply(T(.1, .8 + bob, 0)).multiply(R(-sw, 0, 0)).multiply(T(0, -.27, 0));
  const ac = st.carry || 0, as = -Math.sin(st.phase) * .45 * st.walk * (1 - ac);
  const sp = st.spread || 0;
  out.armL.copy(body).multiply(T(-.25, 1.33, 0)).multiply(R(as + ac * 1.05, 0, -.12 - sp)).multiply(T(0, -.23, 0));
  out.armR.copy(body).multiply(T(.25, 1.33, 0)).multiply(R(-as + ac * 1.05, 0, .12 + sp)).multiply(T(0, -.23, 0));
  return body;
}
const newPose = () => Object.fromEntries(PARTS.map(p => [p, new THREE.Matrix4()]));

// ---------- timeline (seconds, voice already offset) ----------
const TL = {
  buy: 3.9, wave: 4.45, heroCube: 5.25,
  pillar: 6.95, rush: 6.9, shrink: 8.9, stop: 10.0,
  freeze: 11.02, resume: 12.35,
  drop: 17.55, turn: 18.6, restore: 18.6, path: 20.72, walk: 22.95,
  timeRush: 23.9, crane: 27.9, endText: 31.95,
};

// speeds (m/s) and integrals
const V = 1.25;
const crowdSpeed = t => {
  let v = V + (1.95 - V) * ss(TL.rush, TL.freeze - .3, t);
  v *= 1 - ss(TL.freeze - .05, TL.freeze + .15, t);
  if (t > TL.resume) v = lerp(0, 1.35, ss(TL.resume, TL.resume + 1.2, t)) + (2.35 - 1.35) * ss(TL.timeRush, TL.timeRush + 1, t);
  return v;
};
const heroSpeed = t => t < TL.walk ? V * (1 - ss(7.4, TL.stop, t)) : .62 * ss(TL.walk, TL.walk + 1, t);
const heroRot = t => -Math.PI / 2 * ss(TL.turn, TL.turn + .9, t);
const DT = 1 / 240, N = Math.ceil((TOTAL + 1) / DT);
const SC = new Float32Array(N), HX = new Float32Array(N), HZ = new Float32Array(N), SH = new Float32Array(N);
HX[0] = 2.6;
for (let i = 1; i < N; i++) {
  const t = i * DT;
  SC[i] = SC[i - 1] + crowdSpeed(t) * DT;
  const v = heroSpeed(t), r = heroRot(t);
  SH[i] = SH[i - 1] + v * DT;
  HX[i] = HX[i - 1] - Math.sin(r) * v * DT; HZ[i] = HZ[i - 1] - Math.cos(r) * v * DT;
}
const look = (arr, t) => { const f = clamp(t / DT, 0, N - 1.001), i = Math.floor(f); return lerp(arr[i], arr[i + 1], f - i); };

// ---------- crowd ----------
const crowdMat = new THREE.MeshStandardMaterial({ color: 0x9c9da3, roughness: .55, metalness: .05 });
const cubeMat = new THREE.MeshStandardMaterial({ color: 0x400806, emissive: 0xe01a10, emissiveIntensity: 1.25, roughness: .3 });
const members = [];
const ZMIN = -62, ZMAX = 30;
members.push({ x: 1.45, z0: -2.3, k: 1, ph: 0, buyer: true });
for (let lx = -7.2; lx <= 1.7; lx += .98) for (let z = ZMIN; z < ZMAX; z += 1.55) {
  const m = { x: lx + (rnd() - .5) * .45, z0: z + (rnd() - .5) * .9, k: .93 + rnd() * .14, ph: rnd() * 6.28 };
  if (Math.abs(m.x - 1.45) < .8 && Math.abs(m.z0 + 2.3) < 1.4) continue;
  if (m.x > 1.75) m.x = 1.75;
  members.push(m);
}
const NC = members.length;
const inst = {};
for (const p of PARTS) {
  inst[p] = new THREE.InstancedMesh(partGeo(p), crowdMat, NC);
  inst[p].castShadow = true; inst[p].frustumCulled = false; scene.add(inst[p]);
}
const cubeGeo = new THREE.BoxGeometry(.22, .22, .22);
const cubes = new THREE.InstancedMesh(cubeGeo, cubeMat, NC); cubes.frustumCulled = false; cubes.castShadow = true; scene.add(cubes);
const wrapZ = (z, ref) => { const r = ZMAX - ZMIN; return ref + ZMIN + ((((z - ref - ZMIN) % r) + r) % r); };
// pop time of each member's cube: a wave spreading from the buyer
{
  const t = TL.wave, sc = look(SC, t), hz = look(HZ, t);
  const b = members[0], bz = wrapZ(b.z0 - b.k * sc, hz);
  for (const m of members) {
    if (m.buyer) { m.pop = TL.buy; continue; }
    const z = wrapZ(m.z0 - m.k * sc, hz);
    m.pop = TL.wave + Math.min(1.6, Math.hypot(m.x - b.x, z - bz) * .07) + rnd() * .12;
  }
}
const cubePos = new THREE.Vector3();
function cubeMatrix(body, scale, spin, out) {
  return out.copy(body).multiply(new THREE.Matrix4().makeTranslation(0, 1.06, -.34))
    .multiply(new THREE.Matrix4().makeRotationFromEuler(_e.set(spin * .7, spin, 0)))
    .multiply(new THREE.Matrix4().makeScale(scale, scale, scale));
}

// ---------- hero ----------
const heroMat = new THREE.MeshStandardMaterial({ color: 0xf6f6f6, roughness: .42, emissive: 0x2a2a2a });
const hero = {}; const heroPose = newPose();
for (const p of PARTS) { hero[p] = new THREE.Mesh(partGeo(p), heroMat); hero[p].castShadow = true; hero[p].matrixAutoUpdate = false; scene.add(hero[p]); }
const heroCube = new THREE.Mesh(cubeGeo, cubeMat.clone()); heroCube.castShadow = true; heroCube.matrixAutoUpdate = false; scene.add(heroCube);
const heroGlow = glow(0xffffff, 3.2);

// ---------- pillar (someone's success) ----------
const PILLAR = { x: .3, z: -V * TL.pillar - 19 };
const goldMat = new THREE.MeshStandardMaterial({ color: 0xd9b46a, emissive: 0x8a5a14, emissiveIntensity: .8, roughness: .25, metalness: .6 });
const pillar = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1, 1.6), new THREE.MeshStandardMaterial({ color: 0x3a3a3f, roughness: .3, metalness: .4 }));
pillar.castShadow = pillar.receiveShadow = true; scene.add(pillar);
const winner = {}; const winPose = newPose();
for (const p of PARTS) { winner[p] = new THREE.Mesh(partGeo(p), goldMat); winner[p].matrixAutoUpdate = false; scene.add(winner[p]); }
const pillarGlow = glow(0xffc670, 9);

// ---------- golden path (own way) ----------
const TILES = 46, tiles = [];
const tileMat = i => new THREE.MeshStandardMaterial({ color: 0x2a1d08, emissive: 0xffb04a, emissiveIntensity: 0, roughness: .35 });
const P0 = { x: look(HX, TL.walk) , z: look(HZ, TL.walk) };
for (let i = 0; i < TILES; i++) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(.78, .035, .5), tileMat(i));
  m.position.set(P0.x + .55 + i * 1.0, .02, P0.z); m.receiveShadow = true; scene.add(m); tiles.push(m);
}
const destGlow = glow(0xffc56a, 26);
destGlow.position.set(P0.x + TILES + 4, 3, P0.z);

// ---------- camera ----------
// offsets relative to hero position; blended over time
const camKeys = [
  [0.0, [-.5, 3.6, 6.4], [-.5, .4, -5]],
  [5.8, [-.4, 3.2, 6.0], [-.5, .7, -6]],
  [7.6, [-.3, 2.4, 5.4], [-1.4, 2.6, -16]],
  [9.2, [-.3, 2.4, 5.4], [-1.4, 2.6, -16]],
  [10.4, [-.3, 2.0, 3.8], [-.2, 1.0, -3]],
  [11.0, [-.3, 2.0, 3.8], [-.2, 1.0, -3]],
  [12.3, [0, 1.7, 2.7], [0, 1.1, -1]],
];
function camAt(t) {
  const hx = look(HX, t), hz = look(HZ, t);
  let pos, tgt;
  const keyed = tt => {
    let i = 0; while (i < camKeys.length - 1 && camKeys[i + 1][0] <= tt) i++;
    const a = camKeys[i], b = camKeys[Math.min(i + 1, camKeys.length - 1)];
    const k = b === a ? 0 : ss(a[0], b[0], tt);
    return [a[1].map((v, j) => lerp(v, b[1][j], k)), a[2].map((v, j) => lerp(v, b[2][j], k))];
  };
  // orbit around the still hero while the crowd streams past
  const orbit = tt => {
    const k = ss(12.3, 18.4, tt), a = lerp(0, 2.0, k), r = lerp(2.7, 4.6, k);
    return [[Math.sin(a) * r, lerp(1.7, 2.1, k), Math.cos(a) * r], [0, 1.05, 0]];
  };
  const own = [[6.5, 2.3, .9], [-.3, 1.0, 0]];       // hero turns, path lights up
  const follow = [[5.6, 1.9, .7], [-.6, 1.05, 0]];   // walking his own way
  const crane = tt => { const k = ss(TL.crane, TL.crane + 4.6, tt);
    return [[lerp(5.6, 7, k), lerp(1.9, 23, k), lerp(.7, 1.5, k)], [lerp(-.6, -3.2, k), lerp(1.05, 0, k), lerp(0, 0, k)]]; };
  const mix = (A, B, k) => [A[0].map((v, j) => lerp(v, B[0][j], k)), A[1].map((v, j) => lerp(v, B[1][j], k))];
  let c;
  if (t < 12.3) c = keyed(t);
  else if (t < 18.4) c = orbit(t);
  else if (t < 23.4) c = mix(orbit(18.4), own, ss(18.4, 20.2, t));
  else if (t < TL.crane) c = mix(own, follow, ss(23.4, 24.8, t));
  else c = crane(t);
  // gentle handheld drift
  const d = [Math.sin(t * .7) * .05, Math.sin(t * .53 + 1) * .04, 0];
  camera.position.set(hx + c[0][0] + d[0], c[0][1] + d[1], hz + c[0][2]);
  camera.lookAt(hx + c[1][0], c[1][1], hz + c[1][2]);
}

// ---------- text overlay ----------
const $ = id => document.getElementById(id);
const chunks = window.CHUNKS;
const lineStart = li => chunks.find(c => c.line === li).words[0].s;
function wordSpans(ws, cls) {
  return ws.map(w => `<span class="w${w.a ? ' a' : ''}${cls ? ' ' + cls : ''}" data-s="${w.s}">${w.w}</span>`).join('');
}
// title (line 0)
{
  const ws = chunks.filter(c => c.line === 0).flatMap(c => c.words);
  $('title').innerHTML = `<span class="kick">ОЙЛАН</span>` + wordSpans(ws.slice(0, 2)) + '<br>' + wordSpans(ws.slice(2), 'l2');
}
{
  const ws = chunks.filter(c => c.line === 3).flatMap(c => c.words);
  $('center').innerHTML = wordSpans(ws.slice(0, 1)) + '<br>' + wordSpans(ws.slice(1), 'g');
}
const subChunks = chunks.filter(c => c.line !== 0 && c.line !== 3);
subChunks.forEach((c, i) => {
  c.start = c.words[0].s - .12;
  const next = subChunks[i + 1];
  c.end = Math.min(c.words[c.words.length - 1].e + .55, next ? next.words[0].s - .12 : 99);
  c.html = wordSpans(c.words);
});
let curChunk = null;
function styleWords(root, t, rise = 14) {
  for (const el of root.querySelectorAll('.w')) {
    const s = +el.dataset.s, k = ss(s - .06, s + .2, t);
    el.style.opacity = (.22 + .78 * k).toFixed(3);
    el.style.transform = `translateY(${((1 - k) * rise).toFixed(1)}px)`;
    el.style.filter = `blur(${((1 - k) * 3).toFixed(2)}px)`;
  }
}
function drawText(t) {
  // title
  const tEnd = lineStart(1) - .25;
  const ti = $('title'); ti.style.opacity = (ss(0, .25, t) * (1 - ss(tEnd - .35, tEnd, t))).toFixed(3);
  ti.style.transform = `translateY(${(-ss(tEnd - .4, tEnd, t) * 20).toFixed(1)}px)`;
  styleWords(ti, t, 22);
  ti.querySelector('.kick').style.opacity = ss(0, .6, t);
  // center question
  const c0 = lineStart(3) - .15, c1 = lineStart(4) - .2;
  const ce = $('center'); ce.style.opacity = (ss(c0, c0 + .2, t) * (1 - ss(c1 - .3, c1, t))).toFixed(3);
  ce.style.transform = `scale(${(1 + .03 * ss(c0, c1, t)).toFixed(4)})`;
  styleWords(ce, t, 26);
  // subtitles
  const c = subChunks.find(c => t >= c.start && t < c.end);
  const sub = $('sub');
  if (c !== curChunk) { sub.innerHTML = c ? c.html : ''; curChunk = c; }
  if (c) {
    sub.style.opacity = (ss(c.start, c.start + .14, t) * (1 - ss(c.end - .14, c.end, t))).toFixed(3);
    styleWords(sub, t);
  }
  // end card
  const e = $('end'), k = ss(TL.endText, TL.endText + .7, t);
  e.style.opacity = k.toFixed(3); e.style.transform = `translateY(${((1 - k) * 18).toFixed(1)}px)`;
  e.querySelector('.rule').style.width = (ss(TL.endText + .3, TL.endText + 1.3, t) * 420).toFixed(0) + 'px';
  e.querySelector('.small').style.opacity = ss(TL.endText + .7, TL.endText + 1.4, t).toFixed(3);
  $('fade').style.opacity = (Math.max(1 - ss(0, .5, t), ss(TOTAL - .6, TOTAL, t))).toFixed(3);
}
// film grain
const gctx = $('grain').getContext('2d'), gimg = gctx.createImageData(540, 960);
function drawGrain(f) {
  let s = (f * 9301 + 49297) % 233280 || 1;
  for (let i = 0; i < gimg.data.length; i += 4) {
    s = (s * 16807) % 2147483647; const v = s & 255;
    gimg.data[i] = gimg.data[i + 1] = gimg.data[i + 2] = v; gimg.data[i + 3] = 255;
  }
  gctx.putImageData(gimg, 0, 0);
}

// ---------- frame ----------
const tmpPose = newPose(), tmpM = new THREE.Matrix4();
window.draw = function (t) {
  const sc = look(SC, t), cs = crowdSpeed(t);
  const hx = look(HX, t), hz = look(HZ, t), hs = heroSpeed(t);
  const freezeDim = ss(TL.freeze - .05, TL.freeze + .1, t) * (1 - ss(TL.resume - .2, TL.resume + .6, t));

  // crowd
  const walkC = clamp(cs / V);
  for (let i = 0; i < NC; i++) {
    const m = members[i];
    const z = wrapZ(m.z0 - m.k * sc, hz);
    const st = { x: m.x, z, rot: 0, scale: 1, phase: m.ph + m.k * sc * 3.1, walk: walkC, carry: ss(m.pop, m.pop + .25, t), headYaw: 0 };
    if (Math.abs(m.x - PILLAR.x) < 1.15 && Math.abs(z - PILLAR.z) < 1.15 && t > TL.pillar) st.scale = 1e-4;
    const body = poseMatrices(st, tmpPose);
    for (const p of PARTS) inst[p].setMatrixAt(i, tmpPose[p]);
    const cs_ = easeOutBack((t - m.pop) / .35) * (t > m.pop ? 1 : 0);
    cubes.setMatrixAt(i, cubeMatrix(body, Math.max(cs_, 0.0001), t * 1.3 + i, tmpM));
    if (m.buyer) { cubePos.setFromMatrixPosition(tmpM); }
  }
  for (const p of PARTS) inst[p].instanceMatrix.needsUpdate = true;
  cubes.instanceMatrix.needsUpdate = true;
  cubeLight.position.copy(cubePos).add(_v.set(0, .3, 0));
  cubeLight.intensity = 6 * ss(TL.buy, TL.buy + .3, t) * (1 - ss(TL.wave + 1.5, TL.wave + 2.5, t));

  // hero
  const scale = lerp(1, .74, ss(TL.shrink, TL.shrink + 1.1, t)) + (1 - .74) * ss(TL.restore, TL.restore + 1.2, t);
  const headYaw = (t > TL.freeze && t < TL.resume + 1) ? .55 * Math.sin((t - TL.freeze) * 2.4) * ss(TL.freeze, TL.freeze + .3, t)
    : (t >= TL.resume + 1 && t < TL.turn) ? .45 * ss(TL.resume + 1, TL.resume + 2, t) * (1 - ss(TL.drop - .5, TL.drop, t)) : 0;
  const carry = ss(TL.heroCube - .1, TL.heroCube + .25, t) * (1 - ss(TL.drop, TL.drop + .35, t));
  const hst = { x: hx, z: hz, rot: heroRot(t), scale, phase: look(SH, t) * 3.1 / scale, walk: clamp(hs / .7), carry, headYaw,
    spread: .35 * ss(TL.path, TL.path + .6, t) * (1 - ss(TL.walk - .4, TL.walk, t)) };
  const hbody = poseMatrices(hst, heroPose);
  for (const p of PARTS) hero[p].matrix.copy(heroPose[p]);
  // hero cube: in hands, then dropped
  if (t < TL.drop) {
    const k = easeOutBack((t - TL.heroCube) / .35) * (t > TL.heroCube ? 1 : 0);
    cubeMatrix(hbody, Math.max(k, .0001), t * 1.3, heroCube.matrix);
  } else {
    const dt = t - TL.drop;
    const start = new THREE.Vector3().setFromMatrixPosition(cubeMatrix(hbody, 1, TL.drop * 1.3, tmpM));
    const y0 = start.y, g = 9.8; let y, tt = dt, vy = 0, yy = y0, bounce = 0;
    // fall + two bounces
    const t1 = Math.sqrt(2 * (y0 - .11) / g);
    if (tt < t1) y = y0 - .5 * g * tt * tt;
    else { tt -= t1; const v1 = g * t1 * .32, t2 = 2 * v1 / g; if (tt < t2) y = .11 + v1 * tt - .5 * g * tt * tt; else y = .11; bounce = 1; }
    const roll = Math.min(dt, .9) * 2.2;
    heroCube.matrix.compose(_v.set(start.x - Math.min(dt, .9) * 1.1, y, start.z - Math.min(dt, .9) * .15), _q.setFromEuler(_e.set(roll, roll * .6, 0)), _s.setScalar(1));
  }
  heroCube.material.emissiveIntensity = 1.25 * (1 - ss(TL.drop + .3, TL.drop + 1.6, t));
  heroGlow.position.set(hx, 1.0 * scale, hz); heroGlow.material.opacity = .10 + .12 * freezeDim + .1 * ss(TL.path, TL.path + 1, t);

  // pillar + winner
  const ph = 4.2 * easeOutBack((t - TL.pillar) / 1.1) * (t > TL.pillar ? 1 : 0) + .001;
  pillar.scale.y = ph; pillar.position.set(PILLAR.x, ph / 2, PILLAR.z);
  const wst = { x: PILLAR.x, y: ph, z: PILLAR.z, rot: Math.PI, scale: 1.15, phase: 0, walk: 0, spread: 2.5 * ss(TL.pillar + .9, TL.pillar + 1.4, t) };
  poseMatrices(wst, winPose); for (const p of PARTS) winner[p].matrix.copy(winPose[p]);
  const pv = ss(TL.pillar, TL.pillar + .8, t);
  for (const p of PARTS) winner[p].visible = t > TL.pillar;
  pillarGlow.position.set(PILLAR.x, ph + 1.1, PILLAR.z - .5); pillarGlow.material.opacity = .85 * pv * (1 - .55 * ss(TL.path, TL.path + 2, t));
  goldSpot.position.set(PILLAR.x, ph + 9, PILLAR.z + 2); goldSpot.target.position.set(PILLAR.x, ph, PILLAR.z);
  goldSpot.intensity = 900 * pv * (1 - .6 * freezeDim);

  // golden path
  for (let i = 0; i < TILES; i++) {
    const ti = TL.path + i * .055, k = ss(ti, ti + .25, t);
    tiles[i].material.emissiveIntensity = .75 * k * (1 + .25 * Math.sin(t * 2 + i * .4));
    tiles[i].scale.set(1, .2 + .8 * k, lerp(.3, 1, easeOutBack((t - ti) / .4)));
    tiles[i].visible = t > ti - .01;
  }
  const pk = ss(TL.path, TL.path + .8, t);
  pathLight.position.set(hx + 1.2, .5, hz); pathLight.intensity = 5 * pk;
  destGlow.material.opacity = .9 * ss(TL.path + 1.5, TL.path + 3.5, t);

  // lights follow the hero
  const kx = hx, kz = hz;
  key.position.set(kx - 4, 15, kz + 5); key.target.position.set(kx - 1.5, 0, kz - 5);
  key.intensity = 900 * (1 - .65 * freezeDim) * (1 - .35 * ss(TL.path, TL.path + 2, t));
  rim.position.set(kx - 2, 7, kz - 30); rim.target.position.set(kx, 0, kz);
  fill.position.set(kx + 3, 20, kz + 10); fill.target.position.set(kx - 2, 0, kz - 4);
  fill.intensity = .9 * (1 - .7 * freezeDim);
  heroSpot.position.set(hx + .5, 9, hz + 1.2); heroSpot.target.position.set(hx, .5, hz);
  heroSpot.intensity = 260 * freezeDim + 40 * ss(TL.resume, TL.resume + 1, t) * (1 - ss(TL.walk, TL.walk + 1, t));
  hemi.intensity = .55 * (1 - .5 * freezeDim);
  scene.fog.density = .032 - .012 * ss(TL.crane, TL.crane + 3, t);

  camAt(t);
  renderer.render(scene, camera);
  drawText(t);
  drawGrain(Math.round(t * 30));
};
window.draw(0);
window.READY = true;
