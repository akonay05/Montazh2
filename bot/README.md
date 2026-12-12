# Telegram тіркелу және төлем боты: @MontazhReelsKZBot

Бот сайттағы «Telegram арқылы тіркелу» батырмасынан келген оқушыны тіркейді. Курс сілтемесі **тек төлем расталғаннан кейін** беріледі:

1. Оқушы **Start** басады, бот сәлемдесіп, аты-жөнін сұрайды.
2. Оқушы аты-жөнін жазады, бот оның әріптерден тұрғанын тексереді.
3. Бот **«📱 Нөмірімді жіберу»** (Contact) батырмасын көрсетеді. Тек оқушының өз нөмірі қабылданады.
4. Деректер **Cloudflare D1** дерекқорына (`students` кестесі) сақталады. Оқушыға «Тіркелу сәтті аяқталды» деген хабар келеді.
5. Бот **Kaspi деректемелерін** және бағаны жібереді. Оқушы төлеп, **Kaspi чегін** (скриншот немесе PDF) ботқа жібереді.
6. Чек **сізге (админге)** **✅ Растау** / **❌ Қабылдамау** батырмаларымен келеді. Kaspi-де төлемнің түскенін тексеріп, батырманы басасыз.
7. Растасаңыз, оқушыға «Төлеміңіз расталды» деген хабар және **«Курсқа кіру»** сілтемесі кетеді. Қабылдамасаңыз, оқушыдан дұрыс чекті қайта жіберу сұралады.

Батырманы екі рет басу сілтемені қайта жібермейді. Бөгде адам батырманы баса алмайды: тек `ADMIN_CHAT_ID` баса алады.

Кезеңдер (`step` бағаны): `ask_name` → `ask_phone` → `await_payment` → `pending_review` → `paid`.

Сервер — **Cloudflare Worker**. Ол тегін, сайтыңыз да Cloudflare-де тұр, сондықтан бөлек сервер жалдаудың қажеті жоқ.

## Құпия мәндер (Environment Variables)

Олар **тек** Cloudflare панелінде сақталады. Кодта да, GitHub-та да жоқ.

| Атауы | Түрі | Не үшін |
|---|---|---|
| `BOT_TOKEN` | **Secret** | @BotFather берген token |
| `WEBHOOK_SECRET` | **Secret** | Өзіңіз ойлап табатын ұзын кездейсоқ жол (30+ таңба). Сұрау шынымен Telegram-нан келгенін тексереді |
| `ADMIN_CHAT_ID` | Text, **міндетті** | Сіздің чат ID-іңіз. Чектер осыған келеді. Ботқа `/myid` деп жазсаңыз, бот оны көрсетеді |
| `KASPI_DETAILS` | Text (міндетті емес) | Оқушыға көрсетілетін деректемелер. Кодта әдепкі мән бар: `Kaspi: +7 707 025 15 05 (алушы: Абсалим А.)`. Тек өзгерткіңіз келсе қосыңыз |
| `COURSE_LINK` | Text | Курсқа кіру сілтемесі, мысалы жабық арнаның `https://t.me/+xxxx` шақыру сілтемесі. Тек төлемнен кейін беріледі |
| `PRICE` | Text (міндетті емес) | Баға мәтіні, әдепкі мәні `1 990 ₸` |

Байланыс (Binding): **D1 database**, айнымалы атауы **`DB`**.

## Орнату: браузер арқылы, Cloudflare панелінде

1. **Token алу.** Telegram-да @BotFather → `/mybots` → @MontazhReelsKZBot → *API Token*. Token-ді ешкімге көрсетпеңіз.
2. **Дерекқор жасау.** Cloudflare → *Storage & Databases* → **D1** → *Create database*, атауы `montazh-bot`. Ашылған соң **Console** қойындысына `schema.sql` файлының мәтінін қойып, *Execute* басыңыз.
3. **Worker жасау.** *Workers & Pages* → *Create* → **Worker** (Hello World) → атауы `montazh-bot` → *Deploy*. Содан кейін *Edit code* басып, ішіндегі кодты өшіріп, орнына `src/worker.js` файлының мәтінін түгел қойып, *Deploy* басыңыз.
4. **Дерекқорды қосу.** Worker → *Settings* → *Bindings* → *Add* → **D1 database** → Variable name: `DB`, Database: `montazh-bot` → *Deploy*.
5. **Құпия мәндерді қосу.** Worker → *Settings* → *Variables and Secrets* → *Add*:
   - `BOT_TOKEN`: түрі **Secret**
   - `WEBHOOK_SECRET`: түрі **Secret**
   - `COURSE_LINK`: түрі Text
   - `ADMIN_CHAT_ID`: түрі Text. Алдымен 6-қадамды жасап, ботқа `/myid` деп жазыңыз, ID-ді осында қосып, қайта *Deploy* басыңыз

   Соңында *Deploy* басыңыз.
6. **Webhook-ты қосу (бір рет).** Браузерде мына мекенжайды ашыңыз:
   `https://montazh-bot.<сіздің-subdomain>.workers.dev/setup?key=<WEBHOOK_SECRET>`

   Жауапта `"ok": true` және `"bot": "MontazhReelsKZBot"` шығуы керек. `warnings` ішінде не жетіспейтіні жазылады.
7. **Тексеру.** Telegram-да басқа аккаунттан (немесе досыңыздан сұрап) ботқа `/start` деп жазыңыз. Тіркеліп, кез келген скриншотты чек ретінде жіберіңіз. Чек сізге батырмалармен келеді: **Растау** басқанда сілтеме келуі керек.

Баптауларды тексеру: `https://montazh-bot.<subdomain>.workers.dev/health`. Құпия мәндердің өзі көрсетілмейді, тек олардың бар-жоғы көрінеді.

## Тіркелгендерді көру

- **D1 → montazh-bot → Console:**
  `SELECT full_name, phone, tg_username, step, paid_at FROM students ORDER BY created_at DESC;`
- Excel-ге шығару үшін сұраудың нәтижесін Console-дан көшіріп алуға болады.
- Ботта тек `ADMIN_CHAT_ID`-ге жауап беретін екі команда бар:
  - `/stats`: төлегендер, тексерілудегі чектер және төлемегендер саны, соңғы 10 төлеуші;
  - `/pending`: тексерілмеген чектерді батырмаларымен қайта жібереді (хабарды өткізіп алсаңыз).

## Орнату: командалық жол арқылы (wrangler)

```bash
cd bot
npx wrangler login
npx wrangler d1 create montazh-bot        # берілген database_id-ді wrangler.toml-ға қойыңыз
npm run db:init                           # кестені жасайды
npx wrangler secret put BOT_TOKEN
npx wrangler secret put WEBHOOK_SECRET
npx wrangler secret put ADMIN_CHAT_ID
# COURSE_LINK, KASPI_DETAILS мәндерін wrangler.toml-дағы [vars] бөлімінде немесе панельде орнатыңыз
npm run deploy
# содан кейін браузерде /setup?key=... ашыңыз (6-қадам)
```

## Тексеру

```bash
cd bot && npm test     # Node 22+, 14 сценарий: тіркелу, Kaspi чегі, растау/қабылдамау, қауіпсіздік, /setup
```

Жергілікті іске қосу: `.dev.vars.example` файлын `.dev.vars` деп көшіріп, мәндерді толтырыңыз. Содан кейін `npx wrangler dev` іске қосыңыз. `.dev.vars` файлы GitHub-қа жүктелмейді.
