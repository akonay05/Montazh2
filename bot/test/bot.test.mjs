// Ботты толық сценариймен тексеру: нақты SQLite (D1 орнына) + Telegram API-ға жалған fetch.
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import worker, { cleanName, normPhone } from '../src/worker.js';

const schema = readFileSync(new URL('../schema.sql', import.meta.url), 'utf8');
const SECRET = 'test-secret';
const TOKEN = '111:TEST_TOKEN';
const ADMIN = 999;

// D1 API-ының шағын көшірмесі (prepare().bind().first()/run()/all())
function d1(db) {
  const conv = v => (typeof v === 'bigint' ? Number(v) : v);
  const row = r => r && Object.fromEntries(Object.entries(r).map(([k, v]) => [k, conv(v)]));
  return {
    prepare(sql) {
      const st = { args: [],
        bind(...a) { st.args = a; return st; },
        // ?1 ?2 стиліндегі параметрлерді node:sqlite үшін $p1 $p2 атауларына ауыстырамыз
        _s() { return db.prepare(sql.replace(/\?(\d+)/g, '$p$1')); },
        _a() { return Object.fromEntries(st.args.map((v, i) => ['p' + (i + 1), v])); },
        async first() { return row(st._s().get(st._a())) ?? null; },
        async run() { const r = st._s().run(st._a()); return { success: true, meta: { changes: Number(r.changes) } }; },
        async all() { return { results: st._s().all(st._a()).map(row) }; } };
      return st;
    }
  };
}

let db, env, calls;
beforeEach(() => {
  db = new DatabaseSync(':memory:');
  db.exec(schema);
  env = { DB: d1(db), BOT_TOKEN: TOKEN, WEBHOOK_SECRET: SECRET, COURSE_LINK: 'https://t.me/+course',
    ADMIN_CHAT_ID: String(ADMIN), KASPI_DETAILS: 'Kaspi Gold: +7 707 025 15 05 (Абсалим А.)' };
  calls = [];
  globalThis.fetch = async (url, init) => {
    const u = String(url);
    assert.ok(u.startsWith(`https://api.telegram.org/bot${TOKEN}/`), u);
    const method = u.split('/').pop();
    const body = JSON.parse(init.body);
    calls.push({ method, body });
    const result = method === 'getMe' ? { username: 'MontazhReelsKZBot' }
      : method === 'getWebhookInfo' ? { url: 'https://bot.example/telegram' }
      : method === 'copyMessage' ? { message_id: 500 } : true;
    return new Response(JSON.stringify({ ok: true, result }), { headers: { 'content-type': 'application/json' } });
  };
});

const USER = { id: 42, is_bot: false, first_name: 'Айгерім', username: 'aigerim' };
let uid = 1;
function msg(extra, from = USER) { return { message_id: uid++, from, chat: { id: from.id, type: 'private' }, date: 0, ...extra }; }
async function post(update, secret = SECRET) {
  const req = new Request('https://bot.example/telegram', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'X-Telegram-Bot-Api-Secret-Token': secret },
    body: JSON.stringify({ update_id: uid++, ...update })
  });
  return worker.fetch(req, env, {});
}
const hook = (message, secret) => post({ message }, secret);
const press = (data, fromId = ADMIN) => post({ callback_query: { id: 'cq' + uid, from: { id: fromId, is_bot: false, first_name: 'A' }, data,
  message: { message_id: 500, chat: { id: ADMIN, type: 'private' } } } });
const sent = () => calls.filter(c => c.method === 'sendMessage');
const to = id => sent().filter(c => String(c.body.chat_id) === String(id)).map(c => c.body);
const last = () => sent().at(-1).body;
const student = () => db.prepare('SELECT * FROM students WHERE chat_id = 42').get();
const PHOTO = { photo: [{ file_id: 'small', width: 90 }, { file_id: 'big', width: 1280 }] };

async function register() {
  await hook(msg({ text: '/start site' }));
  await hook(msg({ text: 'Айгерім Серікова' }));
  await hook(msg({ contact: { phone_number: '77070251505', first_name: 'Айгерім', user_id: 42 } }));
}
async function registerAndPay() { await register(); await hook(msg(PHOTO)); }

test('толық сценарий: тіркелу → Kaspi деректемелері → чек → админ растайды → сілтеме', async () => {
  await hook(msg({ text: '/start site' }));
  assert.match(last().text, /Сәлеметсіз бе, Айгерім/);
  assert.equal(student().step, 'ask_name');
  assert.equal(student().source, 'site');

  await hook(msg({ text: 'Айгерім Серікова' }));
  assert.equal(student().step, 'ask_phone');
  assert.equal(last().reply_markup.keyboard[0][0].request_contact, true);

  calls = [];
  await hook(msg({ contact: { phone_number: '77070251505', first_name: 'Айгерім', user_id: 42 } }));
  assert.equal(student().phone, '+77070251505');
  assert.equal(student().step, 'await_payment');
  assert.ok(student().registered_at);
  const m = to(42);
  assert.match(m[0].text, /Тіркелу сәтті аяқталды/);
  assert.deepEqual(m[0].reply_markup, { remove_keyboard: true });
  assert.match(m[1].text, /1 990 ₸[\s\S]*Kaspi Gold: \+7 707 025 15 05[\s\S]*чегін/);
  assert.ok(!JSON.stringify(calls).includes('t.me/+course'), 'төлемге дейін сілтеме берілмеуі керек');

  calls = [];
  await hook(msg(PHOTO));
  assert.equal(student().step, 'pending_review');
  assert.equal(student().receipt_file_id, 'big');
  assert.match(to(42)[0].text, /Чек қабылданды/);
  const copy = calls.find(c => c.method === 'copyMessage').body;
  assert.equal(copy.chat_id, String(ADMIN));
  assert.equal(copy.from_chat_id, 42);
  assert.match(copy.caption, /Айгерім Серікова[\s\S]*\+77070251505[\s\S]*@aigerim/);
  assert.equal(copy.reply_markup.inline_keyboard[0][0].callback_data, 'pay:ok:42');
  assert.ok(!JSON.stringify(calls).includes('t.me/+course'));

  calls = [];
  await press('pay:ok:42');
  assert.equal(student().step, 'paid');
  assert.ok(student().paid_at);
  const s = to(42);
  assert.match(s[0].text, /Төлеміңіз расталды/);
  assert.equal(s[1].reply_markup.inline_keyboard[0][0].url, 'https://t.me/+course');
  assert.ok(calls.some(c => c.method === 'answerCallbackQuery'));
  assert.ok(calls.some(c => c.method === 'editMessageReplyMarkup'));
  assert.match(to(ADMIN).at(-1).text, /Расталды: Айгерім Серікова/);
});

test('админ қабылдамаса: оқушыға хабар, қайта чек жібере алады, сілтеме берілмейді', async () => {
  await registerAndPay();
  calls = [];
  await press('pay:no:42');
  assert.equal(student().step, 'await_payment');
  assert.equal(student().receipt_file_id, null);
  assert.match(to(42)[0].text, /Чек расталмады/);
  assert.ok(!JSON.stringify(calls).includes('t.me/+course'));
  await hook(msg({ document: { file_id: 'pdf1', mime_type: 'application/pdf' } }));
  assert.equal(student().step, 'pending_review');
  assert.equal(student().receipt_file_id, 'pdf1');
});

test('батырманы екі рет басу немесе бөгде адам басуы сілтемені қайта жібермейді', async () => {
  await registerAndPay();
  calls = [];
  await press('pay:ok:42', 42);
  assert.equal(student().step, 'pending_review');
  assert.equal(calls.find(c => c.method === 'answerCallbackQuery').body.show_alert, true);
  await press('pay:ok:42');
  calls = [];
  await press('pay:ok:42');
  await press('pay:no:42');
  assert.equal(student().step, 'paid');
  assert.equal(to(42).length, 0);
  assert.match(calls.find(c => c.method === 'answerCallbackQuery').body.text, /бұрын расталған/);
});

test('KASPI_DETAILS берілмесе — әдепкі деректемелер көрсетіледі', async () => {
  delete env.KASPI_DETAILS;
  await register();
  assert.match(last().text, /Kaspi: \+7 707 025 15 05 \(алушы: Абсалим А\.\)/);
});

test('төлем кезеңінде мәтін немесе жарамсыз файл жіберсе — деректемелерді қайта көрсетеді', async () => {
  await register();
  calls = [];
  await hook(msg({ text: 'төледім' }));
  await hook(msg({ document: { file_id: 'zip', mime_type: 'application/zip' } }));
  await hook(msg({ sticker: { file_id: 's' } }));
  assert.equal(student().step, 'await_payment');
  assert.equal(to(42).length, 3);
  for (const m of to(42)) assert.match(m.text, /Kaspi Gold/);
  assert.equal(calls.filter(c => c.method === 'copyMessage').length, 0);
});

test('тексеру кезінде мәтін жазса — күтуін сұрайды; жаңа чек жіберсе — ауыстырылады', async () => {
  await registerAndPay();
  await hook(msg({ text: 'қашан?' }));
  assert.match(last().text, /тексерілуде/);
  calls = [];
  await hook(msg({ photo: [{ file_id: 'second' }] }));
  assert.equal(student().receipt_file_id, 'second');
  assert.equal(calls.filter(c => c.method === 'copyMessage').length, 1);
});

test('/start әр кезеңде: қайта тіркемейді, дұрыс хабар береді', async () => {
  await register();
  calls = [];
  await hook(msg({ text: '/start' }));
  assert.equal(student().step, 'await_payment');
  assert.match(to(42)[1].text, /Kaspi Gold/);
  await hook(msg(PHOTO));
  calls = [];
  await hook(msg({ text: '/start' }));
  assert.equal(student().step, 'pending_review');
  assert.match(to(42)[0].text, /тексерілуде/);
  await press('pay:ok:42');
  calls = [];
  await hook(msg({ text: '/start' }));
  assert.equal(to(42)[1].reply_markup.inline_keyboard[0][0].url, 'https://t.me/+course');
  calls = [];
  await hook(msg({ text: 'сәлем' }));
  assert.equal(to(42)[1].reply_markup.inline_keyboard[0][0].url, 'https://t.me/+course');
  assert.equal(db.prepare('SELECT COUNT(*) n FROM students').get().n, 1);
});

test('webhook құпия кілтсіз немесе қате кілтпен қабылданбайды', async () => {
  const r = await hook(msg({ text: '/start' }), 'wrong');
  assert.equal(r.status, 403);
  assert.equal(calls.length, 0);
  assert.equal(student(), undefined);
});

test('аты-жөн тексеріледі; телефон кезеңінде біреудің контактісі қабылданбайды', async () => {
  await hook(msg({ text: '/start' }));
  for (const bad of ['1234', 'А', '/foo', 'http://spam.kz']) {
    await hook(msg({ text: bad }));
    assert.equal(student().step, 'ask_name', bad);
  }
  await hook(msg({ text: 'Ернар Ахметов' }));
  await hook(msg({ text: '87070251505' }));
  assert.equal(student().step, 'ask_phone');
  await hook(msg({ contact: { phone_number: '+77011112233', user_id: 7 } }));
  assert.equal(student().step, 'ask_phone');
  assert.match(last().text, /Өз нөміріңізді/);
});

test('/stats және /pending тек админге', async () => {
  await registerAndPay();
  calls = [];
  await hook(msg({ text: '/stats' }));
  await hook(msg({ text: '/pending' }));
  assert.ok(to(42).every(m => !/Статистика/.test(m.text)));
  assert.equal(calls.filter(c => c.method === 'copyMessage').length, 0);
  const A = { id: ADMIN, is_bot: false, first_name: 'Абсалим' };
  calls = [];
  await hook(msg({ text: '/stats' }, A));
  assert.match(to(ADMIN)[0].text, /Чегі тексерілуде: 1/);
  await hook(msg({ text: '/pending' }, A));
  assert.equal(calls.filter(c => c.method === 'copyMessage').length, 1);
  await press('pay:ok:42');
  calls = [];
  await hook(msg({ text: '/pending' }, A));
  assert.match(to(ADMIN)[0].text, /Тексерілмеген чек жоқ/);
  await hook(msg({ text: '/stats' }, A));
  assert.match(to(ADMIN)[1].text, /Төлегендер: <b>1<\/b>[\s\S]*Айгерім Серікова/);
});

test('HTML инъекциясы экрандалады', async () => {
  await hook(msg({ text: '/start' }));
  await hook(msg({ text: 'Ернар Ахметов' }));
  db.prepare("UPDATE students SET full_name = '<b>x</b>' WHERE chat_id = 42").run();
  calls = [];
  await hook(msg({ contact: { phone_number: '77070000000', user_id: 42 } }));
  assert.ok(to(42)[0].text.includes('&lt;b&gt;x&lt;/b&gt;'));
});

test('/setup: кілтсіз 403; кілтпен webhook (callback_query қоса) орнатады, ескертулер береді', async () => {
  let r = await worker.fetch(new Request('https://bot.example/setup?key=nope'), env, {});
  assert.equal(r.status, 403);
  delete env.KASPI_DETAILS;
  env.COURSE_LINK = '';
  r = await worker.fetch(new Request(`https://bot.example/setup?key=${SECRET}`), env, {});
  const body = await r.json();
  assert.equal(body.ok, true);
  assert.equal(body.bot, 'MontazhReelsKZBot');
  assert.equal(body.warnings.length, 1);
  assert.equal(body.kaspi, 'Kaspi: +7 707 025 15 05 (алушы: Абсалим А.)');
  const wh = calls.find(c => c.method === 'setWebhook').body;
  assert.equal(wh.url, 'https://bot.example/telegram');
  assert.equal(wh.secret_token, SECRET);
  assert.deepEqual(wh.allowed_updates, ['message', 'callback_query']);
  assert.ok(!JSON.stringify(body).includes(TOKEN));
});

test('/health құпияларды ашпайды', async () => {
  const t = await (await worker.fetch(new Request('https://bot.example/health'), env, {})).text();
  assert.ok(!t.includes(TOKEN) && !t.includes(SECRET));
  assert.equal(JSON.parse(t).admin_chat_id, true);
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
