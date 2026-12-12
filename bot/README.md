# Telegram тіркелу боты: @MontazhReelsKZBot

Бот сайттағы «Telegram арқылы тіркелу» батырмасынан келген оқушыны тіркейді:

1. Оқушы **Start** басады, бот сәлемдесіп, аты-жөнін сұрайды.
2. Оқушы аты-жөнін жазады, бот оның әріптерден тұрғанын тексереді.
3. Бот **«📱 Нөмірімді жіберу»** (Contact) батырмасын көрсетеді. Тек оқушының өз нөмірі қабылданады.
4. Деректер **Cloudflare D1** дерекқорына (`students` кестесі) сақталады.
5. Оқушыға «Тіркелу сәтті аяқталды» деген хабар және **«Курсқа кіру»** сілтемесі жіберіледі.
6. Қаласаңыз, әр жаңа тіркелу туралы сізге (админге) хабар келеді.

Сервер — **Cloudflare Worker**. Ол тегін, сайтыңыз да Cloudflare-де тұр, сондықтан бөлек сервер жалдаудың қажеті жоқ.

## Құпия мәндер (Environment Variables)

Олар **тек** Cloudflare панелінде сақталады. Кодта да, GitHub-та да жоқ.

| Атауы | Түрі | Не үшін |
|---|---|---|
| `BOT_TOKEN` | **Secret** | @BotFather берген token |
| `WEBHOOK_SECRET` | **Secret** | Өзіңіз ойлап табатын ұзын кездейсоқ жол (30+ таңба). Сұрау шынымен Telegram-нан келгенін тексереді |
| `COURSE_LINK` | Text | Курсқа кіру сілтемесі, мысалы жабық арнаның `https://t.me/+xxxx` шақыру сілтемесі |
| `ADMIN_CHAT_ID` | Text (міндетті емес) | Сіздің чат ID-іңіз: жаңа тіркелу туралы хабар осыған келеді. Ботқа `/myid` деп жазсаңыз, бот оны көрсетеді |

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
   - `ADMIN_CHAT_ID`: түрі Text (кейін қосуға болады)

   Соңында *Deploy* басыңыз.
6. **Webhook-ты қосу (бір рет).** Браузерде мына мекенжайды ашыңыз:
   `https://montazh-bot.<сіздің-subdomain>.workers.dev/setup?key=<WEBHOOK_SECRET>`

   Жауапта `"ok": true` және `"bot": "MontazhReelsKZBot"` шығуы керек.
7. **Тексеру.** Telegram-да ботқа `/start` деп жазып, тіркелуден өтіңіз.

Баптауларды тексеру: `https://montazh-bot.<subdomain>.workers.dev/health`. Құпия мәндердің өзі көрсетілмейді, тек олардың бар-жоғы көрінеді.

## Тіркелгендерді көру

- **D1 → montazh-bot → Console:**
  `SELECT full_name, phone, tg_username, registered_at FROM students WHERE step = 'done' ORDER BY registered_at DESC;`
- Excel-ге шығару үшін сұраудың нәтижесін Console-дан көшіріп алуға болады.
- Ботта `/stats` командасы бар. Ол тек `ADMIN_CHAT_ID`-ге жауап береді: тіркелгендер санын және соңғы 10 оқушыны көрсетеді.

## Орнату: командалық жол арқылы (wrangler)

```bash
cd bot
npx wrangler login
npx wrangler d1 create montazh-bot        # берілген database_id-ді wrangler.toml-ға қойыңыз
npm run db:init                           # кестені жасайды
npx wrangler secret put BOT_TOKEN
npx wrangler secret put WEBHOOK_SECRET
npx wrangler secret put ADMIN_CHAT_ID     # міндетті емес
# COURSE_LINK-ті wrangler.toml-дағы [vars] бөлімінде немесе панельде орнатыңыз
npm run deploy
# содан кейін браузерде /setup?key=... ашыңыз (6-қадам)
```

## Тексеру

```bash
cd bot && npm test     # Node 22+, 13 сценарий: толық тіркелу, қате енгізу, қауіпсіздік, /setup
```

Жергілікті іске қосу: `.dev.vars.example` файлын `.dev.vars` деп көшіріп, мәндерді толтырыңыз. Содан кейін `npx wrangler dev` іске қосыңыз. `.dev.vars` файлы GitHub-қа жүктелмейді.
