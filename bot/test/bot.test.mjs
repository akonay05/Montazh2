// Ботты толық сценариймен тексеру: нақты SQLite (D1 орнына) + Telegram API-ға жалған fetch.
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import worker, { cleanName, normPhone } from '../src/worker.js';

const schema = readFileSync(new URL('../schema.sql', import.meta.url), 'utf8');
const SECRET = 'test-secret';
const TOKEN = '111:TEST_TOKEN';

// D1 API-ының шағын көшірмесі (prepare().bind().first()/run()/all())
function d1(db) {
  const conv = v => (typeof v === 'bigint' ? Number(v) : v);
  const row = r => r && Object.fromEntries(Object.entries(r).map(([k, v]) => [k, conv(v)]));
  return {
    prepare(sql) {
      const st = { args: [],
        bind(...a) { st.args = a; return st; },
        // ?1 ?2 стиліндегі параметрлерді node:sqlite үшін $1 $2 атауларына ауыстырамыз
        _s() { return db.prepare(sql.replace(/\?(\d+)/g, '$p$1')); },
        _a() { return Object.fromEntries(st.args.map((v, i) => ['p' + (i + 1), v])); },
        async first() { return row(st._s().get(st._a())) ?? null; },
        async run() { st._s().run(st._a()); return { success: true }; },
        async all() { return { results: st._s().all(st._a()).map(row) }; } };
      return st;
    }
  };
}

let db, env, calls;
beforeEach(() => {
  db = new DatabaseSync(':memory:');
  db.exec(schema);
  env = { DB: d1(db), BOT_TOKEN: TOKEN, WEBHOOK_SECRET: SECRET, COURSE_LINK: 'https://t.me/+course', ADMIN_CHAT_ID: '999' };
  calls = [];
  globalThis.fetch = async (url, init) => {
    const u = String(url);
    assert.ok(u.startsWith(`https://api.telegram.org/bot${TOKEN}/`), u);
    const method = u.split('/').pop();
    const body = JSON.parse(init.body);
    calls.push({ method, body });
    const result = method === 'getMe' ? { username: 'MontazhReelsKZBot' }
      : method === 'getWebhookInfo' ? { url: 'https://bot.example/telegram' } : true;
    return new Response(JSON.stringify({ ok: true, result }), { headers: { 'content-type': 'application/json' } });
  };
});

const USER = { id: 42, is_bot: false, first_name: 'Айгерім', username: 'aigerim' };
let uid = 1;
function msg(extra) { return { message_id: uid++, from: USER, chat: { id: 42, type: 'private' }, date: 0, ...extra }; }
async function hook(message, secret = SECRET) {
  const req = new Request('https://bot.example/telegram', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'X-Telegram-Bot-Api-Secret-Token': secret },
    body: JSON.stringify({ update_id: uid++, message })
  });
  return worker.fetch(req, env, {});
}
const sent = () => calls.filter(c => c.method === 'sendMessage');
const last = () => sent().at(-1).body;
const student = () => db.prepare('SELECT * FROM students WHERE chat_id = 42').get();

test('толық тіркелу: /start → аты-жөн → контакт → сәтті хабар + сілтеме + админге хабар', async () => {
  let r = await hook(msg({ text: '/start site' }));
  assert.equal(r.status, 200);
  assert.match(last().text, /Сәлеметсіз бе, Айгерім/);
  assert.match(last().text, /Аты-жөніңізді жазыңыз/);
  assert.equal(student().step, 'ask_name');
  assert.equal(student().source, 'site');

  await hook(msg({ text: 'Айгерім Серікова' }));
  assert.equal(student().full_name, 'Айгерім Серікова');
  assert.equal(student().step, 'ask_phone');
  const kb = last().reply_markup.keyboard[0][0];
  assert.equal(kb.request_contact, true);

  calls = [];
  await hook(msg({ contact: { phone_number: '77070251505', first_name: 'Айгерім', user_id: 42 } }));
  const s = student();
  assert.equal(s.phone, '+77070251505');
  assert.equal(s.step, 'done');
  assert.ok(s.registered_at);
  const m = sent();
  assert.equal(m.length, 3);
  assert.match(m[0].body.text, /Тіркелу сәтті аяқталды/);
  assert.deepEqual(m[0].body.reply_markup, { remove_keyboard: true });
  assert.equal(m[1].body.reply_markup.inline_keyboard[0][0].url, 'https://t.me/+course');
  assert.equal(m[2].body.chat_id, '999');
  assert.match(m[2].body.text, /Жаңа тіркелу[\s\S]*Айгерім Серікова[\s\S]*\+77070251505[\s\S]*@aigerim[\s\S]*site/);
});

test('webhook құпия кілтсіз немесе қате кілтпен қабылданбайды', async () => {
  const r = await hook(msg({ text: '/start' }), 'wrong');
  assert.equal(r.status, 403);
  assert.equal(calls.length, 0);
  assert.equal(student(), undefined);
});

test('аты-жөн тексеріледі: сандар, бір әріп, команда өтпейді', async () => {
  await hook(msg({ text: '/start' }));
  for (const bad of ['1234', 'А', '/foo', 'http://spam.kz']) {
    await hook(msg({ text: bad }));
    assert.equal(student().step, 'ask_name', bad);
    assert.match(last().text, /әріптермен жазыңыз/);
  }
  await hook(msg({ sticker: {} }));
  assert.equal(student().step, 'ask_name');
});

test('телефон кезеңінде мәтін жазса немесе біреудің контактісін жіберсе — қайта сұрайды', async () => {
  await hook(msg({ text: '/start' }));
  await hook(msg({ text: 'Ернар Ахметов' }));
  await hook(msg({ text: '87070251505' }));
  assert.equal(student().step, 'ask_phone');
  assert.equal(last().reply_markup.keyboard[0][0].request_contact, true);
  await hook(msg({ contact: { phone_number: '+77011112233', first_name: 'Басқа', user_id: 7 } }));
  assert.equal(student().step, 'ask_phone');
  assert.match(last().text, /Өз нөміріңізді/);
  assert.equal(student().phone, null);
});

test('тіркелген оқушы /start немесе мәтін жазса — қайта тіркелмейді, сілтеме қайта беріледі', async () => {
  await hook(msg({ text: '/start' }));
  await hook(msg({ text: 'Ернар Ахметов' }));
  await hook(msg({ contact: { phone_number: '77070000000', user_id: 42, first_name: 'E' } }));
  calls = [];
  await hook(msg({ text: '/start' }));
  assert.equal(student().step, 'done');
  assert.match(sent()[0].body.text, /тіркелгенсіз/);
  assert.equal(sent()[1].body.reply_markup.inline_keyboard[0][0].url, 'https://t.me/+course');
  calls = [];
  await hook(msg({ text: 'сәлем' }));
  assert.equal(sent()[1].body.reply_markup.inline_keyboard[0][0].url, 'https://t.me/+course');
  assert.equal(db.prepare('SELECT COUNT(*) n FROM students').get().n, 1);
});

test('COURSE_LINK бос болса — сілтеме жақында жіберілетіні айтылады', async () => {
  env.COURSE_LINK = '';
  env.ADMIN_CHAT_ID = '';
  await hook(msg({ text: '/start' }));
  await hook(msg({ text: 'Ернар Ахметов' }));
  calls = [];
  await hook(msg({ contact: { phone_number: '77070000000', user_id: 42 } }));
  assert.equal(sent().length, 2);
  assert.match(sent()[1].body.text, /жақын арада/);
});

test('/start-қа дейін жазса — /start басуды сұрайды; топтағы хабарлар елеусіз', async () => {
  await hook(msg({ text: 'сәлем' }));
  assert.match(last().text, /\/start/);
  calls = [];
  await hook({ ...msg({ text: '/start' }), chat: { id: -100, type: 'supergroup' } });
  assert.equal(calls.length, 0);
});

test('HTML инъекциясы экрандалады', async () => {
  await hook(msg({ text: '/start' }));
  await hook(msg({ text: "O'Brien Smith" }));
  assert.match(last().text, /O'Brien Smith/);
  calls = [];
  db.prepare("UPDATE students SET full_name = '<b>x</b>' WHERE chat_id = 42").run();
  await hook(msg({ contact: { phone_number: '7707', user_id: 42 } }));
  await hook(msg({ contact: { phone_number: '77070000000', user_id: 42 } }));
  assert.ok(sent().some(c => c.body.text.includes('&lt;b&gt;x&lt;/b&gt;')));
});

test('/stats тек админге; /myid чат ID береді', async () => {
  await hook(msg({ text: '/stats' }));
  assert.doesNotMatch(last().text, /Тіркелгендер/);
  await hook(msg({ text: '/myid' }));
  assert.match(last().text, /42/);
  env.ADMIN_CHAT_ID = '42';
  await hook(msg({ text: '/stats' }));
  assert.match(last().text, /Тіркелгендер: <b>0<\/b>/);
});

test('/setup: кілтсіз 403, кілтпен webhook пен командаларды орнатады', async () => {
  let r = await worker.fetch(new Request('https://bot.example/setup?key=nope'), env, {});
  assert.equal(r.status, 403);
  r = await worker.fetch(new Request(`https://bot.example/setup?key=${SECRET}`), env, {});
  const body = await r.json();
  assert.equal(r.status, 200);
  assert.equal(body.ok, true);
  assert.equal(body.bot, 'MontazhReelsKZBot');
  const wh = calls.find(c => c.method === 'setWebhook').body;
  assert.equal(wh.url, 'https://bot.example/telegram');
  assert.equal(wh.secret_token, SECRET);
  assert.ok(calls.some(c => c.method === 'setMyCommands'));
  assert.ok(!JSON.stringify(body).includes(TOKEN), 'token жауапта көрінбеуі керек');
});

test('/health құпияларды ашпайды', async () => {
  const r = await worker.fetch(new Request('https://bot.example/health'), env, {});
  const t = await r.text();
  assert.ok(!t.includes(TOKEN) && !t.includes(SECRET));
  assert.equal(JSON.parse(t).db, true);
});

test('Telegram API қатесі болса да webhook 200 қайтарады', async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({ ok: false, error_code: 403, description: 'blocked' }));
  const orig = console.error; console.error = () => {};
  const r = await hook(msg({ text: '/start' }));
  console.error = orig;
  assert.equal(r.status, 200);
});

test('көмекші функциялар', () => {
  assert.equal(cleanName('  Абсалим   Акканат '), 'Абсалим Акканат');
  assert.equal(cleanName('Әсел-Гүл'), 'Әсел-Гүл');
  assert.equal(cleanName('123'), null);
  assert.equal(normPhone('+7 (707) 025-15-05'), '+77070251505');
  assert.equal(normPhone('12'), null);
});
