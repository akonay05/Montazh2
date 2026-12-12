// «Телефонмен монтаж» — Telegram тіркелу боты (Cloudflare Worker + D1).
//
// Ортаның айнымалылары (Cloudflare → Worker → Settings → Variables and Secrets):
//   BOT_TOKEN      — @BotFather берген token (Secret). Кодта немесе GitHub-та сақталмайды.
//   WEBHOOK_SECRET — кез келген ұзын кездейсоқ жол (Secret). Telegram-нан келген сұрауды тексереді.
//   COURSE_LINK    — курсқа кіру сілтемесі (мысалы жабық Telegram-арнаның шақыру сілтемесі).
//   ADMIN_CHAT_ID  — (міндетті емес) жаңа тіркелу туралы хабар алатын сіздің чат ID-іңіз.
// Байланыс (Binding): DB — D1 дерекқоры, schema.sql бойынша жасалған.
//
// Маршруттар:
//   POST /telegram           — Telegram webhook (тек дұрыс secret_token-мен)
//   GET  /setup?key=SECRET   — webhook-ты және бот командаларын бір рет орнату
//   GET  /health             — баптаулардың бар-жоғын тексеру (құпияларды көрсетпейді)

const COURSE = 'Телефонмен монтаж';
const PHONE_BUTTON = '📱 Нөмірімді жіберу';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    try {
      if (url.pathname === '/telegram' && request.method === 'POST') return await webhook(request, env, ctx);
      if (url.pathname === '/setup' && request.method === 'GET') return await setup(url, env);
      if (url.pathname === '/health') {
        return json({ ok: true, bot_token: !!env.BOT_TOKEN, webhook_secret: !!env.WEBHOOK_SECRET, db: !!env.DB, course_link: !!env.COURSE_LINK });
      }
      if (url.pathname === '/') return new Response('Montazh bot is running', { headers: { 'content-type': 'text/plain; charset=utf-8' } });
      return new Response('Not found', { status: 404 });
    } catch (err) {
      console.error('fatal', err && err.stack || err);
      return new Response('Internal error', { status: 500 });
    }
  }
};

// ---------- webhook ----------

async function webhook(request, env, ctx) {
  if (!env.WEBHOOK_SECRET || request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== env.WEBHOOK_SECRET) {
    return new Response('Forbidden', { status: 403 });
  }
  let update;
  try { update = await request.json(); } catch { return new Response('Bad request', { status: 400 }); }
  try {
    if (update && update.message) await onMessage(update.message, env);
  } catch (err) {
    // 200 қайтарамыз: әйтпесе Telegram бір хабарды қайта-қайта жібере береді.
    console.error('update failed', update && update.update_id, err && err.stack || err);
  }
  return json({ ok: true });
}

async function onMessage(msg, env) {
  if (!msg.chat || msg.chat.type !== 'private' || !msg.from || msg.from.is_bot) return;
  const chatId = msg.chat.id;
  const from = msg.from;
  const text = typeof msg.text === 'string' ? msg.text.trim() : '';
  const command = text.startsWith('/') ? text.split(/\s+/)[0].split('@')[0].toLowerCase() : '';

  if (command === '/start') return onStart(env, msg, text);
  if (command === '/help') return send(env, chatId, helpText());
  if (command === '/myid') return send(env, chatId, `Сіздің чат ID: <code>${chatId}</code>`);
  if (command === '/stats' && isAdmin(env, chatId)) return sendStats(env, chatId);

  const user = await getStudent(env, chatId);
  if (!user) return send(env, chatId, 'Тіркелуді бастау үшін /start басыңыз.');

  if (user.step === 'ask_name') {
    const name = cleanName(text);
    if (!name || command) {
      return send(env, chatId, 'Аты-жөніңізді әріптермен жазыңыз (2–100 таңба).\nМысалы: <i>Айгерім Серікова</i>');
    }
    await env.DB.prepare(
      "UPDATE students SET full_name = ?1, step = 'ask_phone', updated_at = datetime('now') WHERE chat_id = ?2"
    ).bind(name, chatId).run();
    return askPhone(env, chatId, `Рахмет, <b>${esc(name)}</b>!\n\nЕнді төмендегі «${PHONE_BUTTON}» батырмасын басып, телефон нөміріңізді жіберіңіз.`);
  }

  if (user.step === 'ask_phone') {
    const contact = msg.contact;
    if (!contact) return askPhone(env, chatId, `Нөміріңізді жіберу үшін төмендегі «${PHONE_BUTTON}» батырмасын басыңыз.`);
    if (contact.user_id !== from.id) return askPhone(env, chatId, `Өз нөміріңізді жіберіңіз: төмендегі «${PHONE_BUTTON}» батырмасын басыңыз.`);
    const phone = normPhone(contact.phone_number);
    if (!phone) return askPhone(env, chatId, `Нөмірді оқи алмадым. «${PHONE_BUTTON}» батырмасын қайта басыңыз.`);
    await env.DB.prepare(
      "UPDATE students SET phone = ?1, step = 'done', registered_at = datetime('now'), updated_at = datetime('now') WHERE chat_id = ?2"
    ).bind(phone, chatId).run();
    await send(env, chatId,
      `✅ <b>Тіркелу сәтті аяқталды!</b>\n\nАты-жөні: ${esc(user.full_name)}\nТелефон: ${esc(phone)}\n\n«${COURSE}» курсына қош келдіңіз!`,
      { reply_markup: { remove_keyboard: true } });
    await sendCourseLink(env, chatId);
    await notifyAdmin(env, { ...user, phone });
    return;
  }

  // step === 'done'
  await send(env, chatId, 'Сіз курсқа тіркелгенсіз. 👇');
  return sendCourseLink(env, chatId);
}

async function onStart(env, msg, text) {
  const chatId = msg.chat.id;
  const from = msg.from;
  const payload = (text.split(/\s+/)[1] || '').replace(/[^\w-]/g, '').slice(0, 64) || null;
  const existing = await getStudent(env, chatId);

  if (existing && existing.step === 'done') {
    await send(env, chatId, `Сәлеметсіз бе, <b>${esc(existing.full_name)}</b>! Сіз «${COURSE}» курсына тіркелгенсіз.`,
      { reply_markup: { remove_keyboard: true } });
    return sendCourseLink(env, chatId);
  }

  await env.DB.prepare(
    `INSERT INTO students (chat_id, tg_user_id, tg_username, tg_first_name, source, step)
     VALUES (?1, ?2, ?3, ?4, ?5, 'ask_name')
     ON CONFLICT(chat_id) DO UPDATE SET
       tg_user_id = excluded.tg_user_id, tg_username = excluded.tg_username,
       tg_first_name = excluded.tg_first_name, source = COALESCE(excluded.source, students.source),
       step = 'ask_name', updated_at = datetime('now')`
  ).bind(chatId, from.id, from.username || null, from.first_name || null, payload).run();

  const hi = from.first_name ? `, ${esc(from.first_name)}` : '';
  return send(env, chatId,
    `Сәлеметсіз бе${hi}! 👋\n\n«<b>${COURSE}</b>» курсына қош келдіңіз. Мұнда телефонмен рилс монтаждауды қазақша үйренесіз.\n\nТіркелу 1 минут алады.\n\n<b>1-қадам.</b> Аты-жөніңізді жазыңыз.\nМысалы: <i>Айгерім Серікова</i>`,
    { reply_markup: { remove_keyboard: true } });
}

function askPhone(env, chatId, text) {
  return send(env, chatId, text, {
    reply_markup: {
      keyboard: [[{ text: PHONE_BUTTON, request_contact: true }]],
      resize_keyboard: true,
      one_time_keyboard: true,
      input_field_placeholder: 'Төмендегі батырманы басыңыз'
    }
  });
}

function sendCourseLink(env, chatId) {
  const link = (env.COURSE_LINK || '').trim();
  if (!/^https:\/\//.test(link)) {
    return send(env, chatId, 'Курсқа кіру сілтемесі жақын арада осы ботқа жіберіледі.');
  }
  return send(env, chatId, `🎓 <b>Курсқа кіру сілтемесі</b>\n\nТөмендегі батырманы басып, сабақтар жиналған арнаға кіріңіз.`, {
    reply_markup: { inline_keyboard: [[{ text: 'Курсқа кіру', url: link }]] }
  });
}

async function notifyAdmin(env, s) {
  if (!env.ADMIN_CHAT_ID) return;
  const user = s.tg_username ? '@' + esc(s.tg_username) : '—';
  try {
    await send(env, env.ADMIN_CHAT_ID,
      `🆕 <b>Жаңа тіркелу</b>\nАты-жөні: ${esc(s.full_name)}\nТелефон: ${esc(s.phone)}\nTelegram: ${user}\nДереккөз: ${esc(s.source || '—')}`);
  } catch (err) { console.error('admin notify failed', err); }
}

async function sendStats(env, chatId) {
  const total = await env.DB.prepare("SELECT COUNT(*) AS n FROM students WHERE step = 'done'").first();
  const started = await env.DB.prepare("SELECT COUNT(*) AS n FROM students WHERE step <> 'done'").first();
  const { results } = await env.DB.prepare(
    "SELECT full_name, phone, registered_at FROM students WHERE step = 'done' ORDER BY registered_at DESC LIMIT 10"
  ).all();
  const rows = (results || []).map((r, i) => `${i + 1}. ${esc(r.full_name)} · ${esc(r.phone)} · ${esc(r.registered_at)}`).join('\n');
  return send(env, chatId,
    `📊 Тіркелгендер: <b>${total.n}</b>\nТіркелуді аяқтамағандар: ${started.n}\n\nСоңғы 10:\n${rows || '—'}`);
}

function helpText() {
  return 'Бұл бот арқылы «' + COURSE + '» курсына тіркелесіз.\n\n/start — тіркелуді бастау\n/help — көмек';
}

function isAdmin(env, chatId) {
  return !!env.ADMIN_CHAT_ID && String(env.ADMIN_CHAT_ID).trim() === String(chatId);
}

async function getStudent(env, chatId) {
  return env.DB.prepare('SELECT * FROM students WHERE chat_id = ?1').bind(chatId).first();
}

// ---------- setup ----------

async function setup(url, env) {
  if (!env.WEBHOOK_SECRET || url.searchParams.get('key') !== env.WEBHOOK_SECRET) {
    return json({ ok: false, error: 'key қате немесе WEBHOOK_SECRET орнатылмаған' }, 403);
  }
  const missing = ['BOT_TOKEN', 'DB'].filter(k => !env[k]);
  if (missing.length) return json({ ok: false, error: 'Жетіспейді: ' + missing.join(', ') }, 500);

  const me = await tg(env, 'getMe', {});
  const hook = await tg(env, 'setWebhook', {
    url: `${url.origin}/telegram`,
    secret_token: env.WEBHOOK_SECRET,
    allowed_updates: ['message'],
    drop_pending_updates: true
  });
  await tg(env, 'setMyCommands', { commands: [
    { command: 'start', description: 'Курсқа тіркелу' },
    { command: 'help', description: 'Көмек' }
  ] });
  const info = await tg(env, 'getWebhookInfo', {});
  await env.DB.prepare('SELECT COUNT(*) AS n FROM students').first(); // кесте бар екенін тексеру
  return json({ ok: hook.ok, bot: me.result && me.result.username, webhook: info.result && info.result.url,
    course_link_set: /^https:\/\//.test(env.COURSE_LINK || ''), admin_set: !!env.ADMIN_CHAT_ID });
}

// ---------- helpers ----------

async function tg(env, method, body) {
  const api = env.TELEGRAM_API || 'https://api.telegram.org'; // тек тест үшін өзгертіледі
  const res = await fetch(`${api}/bot${env.BOT_TOKEN}/${method}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body)
  });
  const data = await res.json().catch(() => ({ ok: false, description: 'bad json' }));
  if (!data.ok) throw new Error(`Telegram ${method} failed: ${data.error_code || res.status} ${data.description || ''}`);
  return data;
}

function send(env, chatId, text, extra = {}) {
  return tg(env, 'sendMessage', { chat_id: chatId, text, parse_mode: 'HTML', disable_web_page_preview: true, ...extra });
}

export function cleanName(text) {
  const s = String(text || '').replace(/\s+/g, ' ').trim();
  if (s.length < 2 || s.length > 100) return null;
  if (!/^\p{L}[\p{L}\p{M}' .-]*$/u.test(s)) return null;
  return s;
}

export function normPhone(raw) {
  const d = String(raw || '').replace(/\D/g, '');
  if (d.length < 7 || d.length > 15) return null;
  return '+' + d;
}

function esc(s) {
  return String(s ?? '').replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
}

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj, null, 2), { status, headers: { 'content-type': 'application/json; charset=utf-8' } });
}
