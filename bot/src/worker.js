// «Телефонмен монтаж» — Telegram тіркелу және төлем боты (Cloudflare Worker + D1).
//
// Ортаның айнымалылары (Cloudflare → Worker → Settings → Variables and Secrets):
//   BOT_TOKEN      — @BotFather берген token (Secret). Кодта немесе GitHub-та сақталмайды.
//   WEBHOOK_SECRET — кез келген ұзын кездейсоқ жол (Secret). Telegram-нан келген сұрауды тексереді.
//   ADMIN_CHAT_ID  — сіздің чат ID (ботқа /myid деп жазсаңыз көрсетеді). Чектер осыған келеді.
//   KASPI_DETAILS  — (міндетті емес) төлем деректемелері; берілмесе DEFAULT_KASPI қолданылады.
//   COURSE_LINK    — курсқа кіру сілтемесі (жабық Telegram-арнаның шақыру сілтемесі).
//   PRICE          — (міндетті емес) баға мәтіні, әдепкі «1 990 ₸».
// Байланыс (Binding): DB — D1 дерекқоры, schema.sql бойынша жасалған.
//
// Маршруттар:
//   POST /telegram           — Telegram webhook (тек дұрыс secret_token-мен)
//   GET  /setup?key=SECRET   — webhook-ты және бот командаларын бір рет орнату
//   GET  /health             — баптаулардың бар-жоғын тексеру (құпияларды көрсетпейді)

const COURSE = 'Телефонмен монтаж';
const PHONE_BUTTON = '📱 Нөмірімді жіберу';
// Әдепкі Kaspi деректемелері (құпия емес, оқушыға көрсетіледі). KASPI_DETAILS айнымалысы берілсе, соны қолданады.
const DEFAULT_KASPI = 'Kaspi: +7 707 025 15 05 (алушы: Абсалим А.)';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    try {
      if (url.pathname === '/telegram' && request.method === 'POST') return await webhook(request, env);
      if (url.pathname === '/setup' && request.method === 'GET') return await setup(url, env);
      if (url.pathname === '/health') {
        return json({ ok: true, bot_token: !!env.BOT_TOKEN, webhook_secret: !!env.WEBHOOK_SECRET, db: !!env.DB,
          admin_chat_id: !!env.ADMIN_CHAT_ID, kaspi_details: kaspi(env), course_link: !!env.COURSE_LINK });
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

async function webhook(request, env) {
  if (!env.WEBHOOK_SECRET || request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== env.WEBHOOK_SECRET) {
    return new Response('Forbidden', { status: 403 });
  }
  let update;
  try { update = await request.json(); } catch { return new Response('Bad request', { status: 400 }); }
  try {
    if (update && update.message) await onMessage(update.message, env);
    else if (update && update.callback_query) await onCallback(update.callback_query, env);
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
  if (isAdmin(env, chatId)) {
    if (command === '/stats') return sendStats(env, chatId);
    if (command === '/pending') return sendPending(env, chatId);
  }

  const user = await getStudent(env, chatId);
  if (!user) return send(env, chatId, 'Тіркелуді бастау үшін /start басыңыз.');

  switch (user.step) {
    case 'ask_name': {
      const name = cleanName(text);
      if (!name || command) {
        return send(env, chatId, 'Аты-жөніңізді әріптермен жазыңыз (2–100 таңба).\nМысалы: <i>Айгерім Серікова</i>');
      }
      await env.DB.prepare(
        "UPDATE students SET full_name = ?1, step = 'ask_phone', updated_at = datetime('now') WHERE chat_id = ?2"
      ).bind(name, chatId).run();
      return askPhone(env, chatId, `Рахмет, <b>${esc(name)}</b>!\n\n<b>2-қадам.</b> Төмендегі «${PHONE_BUTTON}» батырмасын басып, телефон нөміріңізді жіберіңіз.`);
    }

    case 'ask_phone': {
      const contact = msg.contact;
      if (!contact) return askPhone(env, chatId, `Нөміріңізді жіберу үшін төмендегі «${PHONE_BUTTON}» батырмасын басыңыз.`);
      if (contact.user_id !== from.id) return askPhone(env, chatId, `Өз нөміріңізді жіберіңіз: төмендегі «${PHONE_BUTTON}» батырмасын басыңыз.`);
      const phone = normPhone(contact.phone_number);
      if (!phone) return askPhone(env, chatId, `Нөмірді оқи алмадым. «${PHONE_BUTTON}» батырмасын қайта басыңыз.`);
      await env.DB.prepare(
        "UPDATE students SET phone = ?1, step = 'await_payment', registered_at = datetime('now'), updated_at = datetime('now') WHERE chat_id = ?2"
      ).bind(phone, chatId).run();
      await send(env, chatId,
        `✅ <b>Тіркелу сәтті аяқталды!</b>\n\nАты-жөні: ${esc(user.full_name)}\nТелефон: ${esc(phone)}`,
        { reply_markup: { remove_keyboard: true } });
      return sendPaymentInfo(env, chatId);
    }

    case 'await_payment':
    case 'pending_review': {
      const receipt = receiptOf(msg);
      if (!receipt) {
        if (user.step === 'pending_review') {
          return send(env, chatId, '⏳ Чегіңіз тексерілуде. Төлем расталған бойда курсқа кіру сілтемесі осы чатқа келеді.\n\nҚате чек жібердіңіз бе? Дұрысын қайта жіберіңіз.');
        }
        return sendPaymentInfo(env, chatId, true);
      }
      await env.DB.prepare(
        "UPDATE students SET receipt_file_id = ?1, receipt_msg_id = ?2, receipt_at = datetime('now'), step = 'pending_review', updated_at = datetime('now') WHERE chat_id = ?3"
      ).bind(receipt, msg.message_id, chatId).run();
      await send(env, chatId, '📨 <b>Чек қабылданды!</b>\n\nТөлем тексерілуде. Расталған бойда курсқа кіру сілтемесі осы чатқа келеді (әдетте бірнеше сағат ішінде, ең көбі 24 сағат).');
      return forwardReceipt(env, { ...user, chat_id: chatId }, msg.message_id);
    }

    case 'paid':
      await send(env, chatId, 'Сіздің төлеміңіз расталған. 👇');
      return sendCourseLink(env, chatId);
  }
}

async function onStart(env, msg, text) {
  const chatId = msg.chat.id;
  const from = msg.from;
  const payload = (text.split(/\s+/)[1] || '').replace(/[^\w-]/g, '').slice(0, 64) || null;
  const existing = await getStudent(env, chatId);

  if (existing && existing.step === 'paid') {
    await send(env, chatId, `Сәлеметсіз бе, <b>${esc(existing.full_name)}</b>! Сіз «${COURSE}» курсының оқушысысыз.`,
      { reply_markup: { remove_keyboard: true } });
    return sendCourseLink(env, chatId);
  }
  if (existing && existing.step === 'pending_review') {
    return send(env, chatId, `Сәлеметсіз бе, <b>${esc(existing.full_name)}</b>! ⏳ Чегіңіз тексерілуде. Расталған бойда курс сілтемесі осы чатқа келеді.`,
      { reply_markup: { remove_keyboard: true } });
  }
  if (existing && existing.step === 'await_payment') {
    await send(env, chatId, `Сәлеметсіз бе, <b>${esc(existing.full_name)}</b>! Сіз тіркелгенсіз, тек төлем қалды.`,
      { reply_markup: { remove_keyboard: true } });
    return sendPaymentInfo(env, chatId);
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

// ---------- төлем ----------

function price(env) { return (env.PRICE || '1 990 ₸').trim(); }
function kaspi(env) { return (env.KASPI_DETAILS || '').trim() || DEFAULT_KASPI; }

function sendPaymentInfo(env, chatId, reminder = false) {
  const pay = esc(kaspi(env));
  const head = reminder ? 'Курсқа кіру үшін төлем жасап, чекті осы чатқа жіберіңіз.' : '<b>3-қадам. Төлем</b>';
  return send(env, chatId,
    `${head}\n\n💳 Курс бағасы: <b>${esc(price(env))}</b>\nKaspi арқылы аударыңыз:\n<b>${pay}</b>\n\nТөлегеннен кейін <b>Kaspi чегін</b> (скриншот немесе PDF) осы чатқа жіберіңіз. Чек расталған соң курсқа кіру сілтемесі келеді.`);
}

function receiptOf(msg) {
  if (Array.isArray(msg.photo) && msg.photo.length) return msg.photo[msg.photo.length - 1].file_id;
  if (msg.document) {
    const mt = msg.document.mime_type || '';
    if (mt === 'application/pdf' || mt.startsWith('image/')) return msg.document.file_id;
  }
  return null;
}

async function forwardReceipt(env, s, messageId) {
  if (!env.ADMIN_CHAT_ID) { console.error('ADMIN_CHAT_ID is not set: receipt cannot be reviewed', s.chat_id); return; }
  const user = s.tg_username ? '@' + esc(s.tg_username) : '—';
  try {
    await tg(env, 'copyMessage', {
      chat_id: env.ADMIN_CHAT_ID, from_chat_id: s.chat_id, message_id: messageId, parse_mode: 'HTML',
      caption: `🧾 <b>Жаңа Kaspi чегі</b>\nАты-жөні: ${esc(s.full_name)}\nТелефон: ${esc(s.phone)}\nTelegram: ${user}\nБаға: ${esc(price(env))}\nЧат ID: <code>${s.chat_id}</code>\n\nСомасы мен алушыны Kaspi-де тексеріп, батырманы басыңыз.`,
      reply_markup: reviewButtons(s.chat_id)
    });
  } catch (err) { console.error('receipt forward failed', err); }
}

function reviewButtons(chatId) {
  return { inline_keyboard: [[
    { text: '✅ Растау', callback_data: `pay:ok:${chatId}` },
    { text: '❌ Қабылдамау', callback_data: `pay:no:${chatId}` }
  ]] };
}

async function onCallback(cq, env) {
  const m = /^pay:(ok|no):(-?\d+)$/.exec(cq.data || '');
  if (!m) return tg(env, 'answerCallbackQuery', { callback_query_id: cq.id });
  if (!cq.from || !isAdmin(env, cq.from.id)) {
    return tg(env, 'answerCallbackQuery', { callback_query_id: cq.id, text: 'Бұл батырма тек админге арналған.', show_alert: true });
  }
  const studentId = Number(m[2]);
  const approve = m[1] === 'ok';
  const s = await getStudent(env, studentId);
  let note;

  if (!s) note = 'Оқушы табылмады';
  else if (s.step === 'paid') note = 'Бұл төлем бұрын расталған';
  else if (s.step !== 'pending_review') note = 'Бұл оқушыда тексерілетін чек жоқ';
  else if (approve) {
    const r = await env.DB.prepare(
      "UPDATE students SET step = 'paid', paid_at = datetime('now'), updated_at = datetime('now') WHERE chat_id = ?1 AND step = 'pending_review'"
    ).bind(studentId).run();
    if (changes(r) === 0) note = 'Бұл төлем бұрын өңделген';
    else {
      await send(env, studentId, `🎉 <b>Төлеміңіз расталды!</b>\n\n«${COURSE}» курсына қош келдіңіз, ${esc(s.full_name)}!`);
      await sendCourseLink(env, studentId);
      note = `✅ Расталды: ${s.full_name}`;
    }
  } else {
    const r = await env.DB.prepare(
      "UPDATE students SET step = 'await_payment', receipt_file_id = NULL, receipt_msg_id = NULL, updated_at = datetime('now') WHERE chat_id = ?1 AND step = 'pending_review'"
    ).bind(studentId).run();
    if (changes(r) === 0) note = 'Бұл төлем бұрын өңделген';
    else {
      await send(env, studentId, '❌ <b>Чек расталмады.</b>\n\nТөлем табылмады немесе сомасы сәйкес келмеді. Деректемелерді тексеріп, дұрыс чекті осы чатқа қайта жіберіңіз.');
      await sendPaymentInfo(env, studentId, true);
      note = `❌ Қабылданбады: ${s.full_name}`;
    }
  }

  await tg(env, 'answerCallbackQuery', { callback_query_id: cq.id, text: note });
  if (cq.message) {
    // Батырмаларды алып тастаймыз, екінші рет басылмас үшін.
    try {
      await tg(env, 'editMessageReplyMarkup', { chat_id: cq.message.chat.id, message_id: cq.message.message_id, reply_markup: { inline_keyboard: [] } });
    } catch (err) { console.error('edit markup failed', err); }
    await send(env, cq.message.chat.id, esc(note), { reply_to_message_id: cq.message.message_id });
  }
}

function changes(r) { return (r && r.meta && typeof r.meta.changes === 'number') ? r.meta.changes : 1; }

// ---------- хабарлар ----------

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
    return send(env, chatId, 'Курсқа кіру сілтемесі жақын арада осы чатқа жіберіледі.');
  }
  return send(env, chatId, `🎓 <b>Курсқа кіру сілтемесі</b>\n\nТөмендегі батырманы басып, сабақтар жиналған арнаға кіріңіз. Сілтемені басқаларға бермеңіз.`, {
    reply_markup: { inline_keyboard: [[{ text: 'Курсқа кіру', url: link }]] }
  });
}

async function sendStats(env, chatId) {
  const { results: counts } = await env.DB.prepare('SELECT step, COUNT(*) AS n FROM students GROUP BY step').all();
  const c = Object.fromEntries((counts || []).map(r => [r.step, r.n]));
  const { results } = await env.DB.prepare(
    "SELECT full_name, phone, paid_at FROM students WHERE step = 'paid' ORDER BY paid_at DESC LIMIT 10"
  ).all();
  const rows = (results || []).map((r, i) => `${i + 1}. ${esc(r.full_name)} · ${esc(r.phone)} · ${esc(r.paid_at)}`).join('\n');
  return send(env, chatId,
    `📊 <b>Статистика</b>\n✅ Төлегендер: <b>${c.paid || 0}</b>\n⏳ Чегі тексерілуде: ${c.pending_review || 0}\n💳 Тіркелді, төлемеді: ${c.await_payment || 0}\n✏️ Тіркелуді аяқтамады: ${(c.ask_name || 0) + (c.ask_phone || 0)}\n\nСоңғы 10 төлеуші:\n${rows || '—'}\n\nТексерілмеген чектер: /pending`);
}

async function sendPending(env, chatId) {
  const { results } = await env.DB.prepare(
    "SELECT * FROM students WHERE step = 'pending_review' ORDER BY receipt_at LIMIT 10"
  ).all();
  if (!results || !results.length) return send(env, chatId, 'Тексерілмеген чек жоқ. ✅');
  for (const s of results) await forwardReceipt(env, s, s.receipt_msg_id);
}

function helpText() {
  return 'Бұл бот арқылы «' + COURSE + '» курсына тіркелесіз.\n\n/start — тіркелуді бастау\n/help — көмек';
}

function isAdmin(env, id) {
  return !!env.ADMIN_CHAT_ID && String(env.ADMIN_CHAT_ID).trim() === String(id);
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
    allowed_updates: ['message', 'callback_query'],
    drop_pending_updates: true
  });
  await tg(env, 'setMyCommands', { commands: [
    { command: 'start', description: 'Курсқа тіркелу' },
    { command: 'help', description: 'Көмек' }
  ] });
  const info = await tg(env, 'getWebhookInfo', {});
  await env.DB.prepare('SELECT receipt_file_id FROM students LIMIT 1').first(); // кесте жаңа схемамен бар ма
  const warnings = [];
  if (!env.ADMIN_CHAT_ID) warnings.push('ADMIN_CHAT_ID орнатылмаған: чектер ешкімге келмейді. Ботқа /myid деп жазып, ID-ді қосыңыз.');
  if (!/^https:\/\//.test(env.COURSE_LINK || '')) warnings.push('COURSE_LINK орнатылмаған: төлемнен кейін сілтеме берілмейді.');
  return json({ ok: hook.ok, bot: me.result && me.result.username, webhook: info.result && info.result.url, kaspi: kaspi(env), warnings });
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
