# «Ал сен ше?» — декреттегі ана туралы видео

Дауыс: `assets/voice.mp3` · Мәтін: `data/text.txt` · Дайын видео: `out/video.mp4` (1080×1920, 107 сек)

## Не жасалды
- **Хук** (0–7 сек, жоғарыда, қолжазба шрифт): «Бәрі сәбиге қуанды...» (ақ) / «ал ана ше?» (сары)
- **Субтитр** сөзбе-сөз дауыспен синхрон шығады (Montserrat SemiBold, ақ).
- **Мән беретін сөздер** қолжазба шрифтпен (Bad Script), үлкенірек, жарқыраумен:
  сары — жылы/маңызды сөздер (шашу, гүл, жүректі, мейірім, мықтысың, жалғыз емессің, жылулық, тыныш...),
  қызғылт — ауыр сөздер (өлім, көлеңкеде, жараңды, ұйқысыз, арманға, ұмытып, қорғансыз, жетіспеді).
- «Ал сен ше?..» — экран ортасында бөлек, үлкен кадр.
- Соңы: «Анаға қамқор бол!» (референстегі «Әйеліңе жақсы бол!» сияқты).
- Фон: референстің түстері (қою көк + жылы қызғылт-сары жарық), боке, түйіршік. Мазмұнға қарай реңк ауысады:
  қуаныш — жылы, «көлеңкеде қалу» — суық көк, соңы — қайта жылы.
- `out/subtitles.srt` — CapCut-қа импорттауға болады.

## Өз 3D-сахналарыңызбен (референстегідей)
Сахналарды (Kling / Veo / Hailuo т.б.) генерациялап, бір `.mp4`-ке біріктіріп:
```
python3 render.py --bg scenes.mp4
```
Субтитр, хук, соңғы кадр сол күйі үстіне түседі (субтитр астына жұмсақ күңгірт жолақ қосылады).

### Сахна промпттары (стиль: knitted wool & clay 3D, cozy, warm lamp light, deep navy background, 9:16)
| Уақыт | Сахна |
|---|---|
| 0–8 | Maternity hospital doorway, family with flowers and balloons, everyone smiling at the newborn, tired young mother in the background, knitted clay 3D style |
| 8–16 | Relatives leaning over the baby, one kissing its cheek, one peeking curiously; mother standing aside, unnoticed |
| 16–19 | Close-up of the mother's sad face, warm side light, deep navy background |
| 19–32 | Mother holding her pregnant belly (flashback), then slowly fading into shadow while the crowd surrounds the baby |
| 32–43 | Night, mother awake with swollen tired eyes, rocking the baby, dim blue light |
| 43–60 | Relatives on phone asking about the baby; mother alone in kitchen, hand on forehead |
| 60–72 | Husband on the couch with phone; mother cooking with baby on one arm, toys on floor |
| 72–80 | Mother and newborn both curled up asleep, fragile, soft blue light |
| 80–96 | Husband hugs the mother from behind, warm lamp light, she smiles with relief; baby sleeping peacefully |
| 96–107 | Mother looking into a mirror, soft smile, warm-cool lighting, slow push-in |

## Қайта жасау
```
python3 align.py   # мәтінді дауыс уақытымен сәйкестендіру (data/whisper_words.json -> data/timings.json)
python3 render.py  # видео + SRT
```
Мән беретін сөздер тізімі, хук және соңғы мәтін — `render.py` басындағы `HOOK`, `EMPH`, `END_TEXT`.

---
# Мульт нұсқа (`out/cartoon_video.mp4`, 57 сек)
2D мультфильм стилі: кейіпкерлер мен сахналар кодпен салынған (`cartoon/lib.js`, `cartoon/scenes.js`).
Дауыс: `assets/voice_short.mp3` (+ жұмсақ синтезделген пианино әуені фонда).
```
python3 cartoon/align_voice.py   # мәтін ↔ дауыс синхроны -> cartoon/timing.js
node cartoon/render.js           # видео -> out/cartoon_video.mp4
```

---
# COFFEE DTX — кинематографиялық монтаж (`coffee_dtx/out/coffee_dtx_final.mp4`, 1080×1920, 35.8 сек)
Түпнұсқа: тік видео (Google Drive). Дауыс пен бет-әлпет өзгертілмеген.

| Уақыт | Сахна | Визуал |
|---|---|---|
| 0–3.4 | Хук, толық кадр | Zoom-out → «ТОП-3» punch-in, 3D карточка «ТОП-3 ҚАТЕЛІК», ✕ белгілері |
| 3.4–5.9 | Бөлінген экран (мен оңда) | ҚАТЕ №1: 3D бос тәрелке, «аштамаңыз» сәтінде қызыл ✕ мөрі |
| 5.9–8.6 | Толық экран анимация | AI-талдау интерфейсі, 3D май тамшысы, «ЕМЕС» мөрі |
| 8.6–11.6 | Бөлінген экран (мен солда) | Тамақ мөлшері графигі: аштану ↓, «АРТЫҚ ↑» секірісі |
| 11.6–13.2 | Толық кадр | «Бүгін жеп алайын» ой-көпіршігі (пончик, бургер) |
| 13.2–15.2 | Толық экран анимация | 3D күнтізбе: ЕРТЕҢ ✕ → БҮГІН ✓, «Бастау» батырмасы |
| 15.2–16.7 | Толық кадр, punch-in | «ҚАТЕ №2 · Кейінге қалдыру» |
| 16.7–21.4 | Бөлінген экран | ҚАТЕ №3: ӨНІМ ✓ + ӘДЕТ ✕ = ? |
| 21.4–24.8 | Бөлінген экран | «ШАМАДАН ТЫС» өлшегіш (180%), тамақ пен тәттілер құлайды |
| 24.8–27.4 | Бөлінген экран | «ОҢАЙ / ТЕЗ» ⚡ жебе |
| 27.4–30.8 | Толық экран анимация | Арықтау жолы 44%-да тоқтайды ✕ |
| 30.8–35.8 | Толық кадр | Прогресс 100% ✓, төмен жебелер, пікірге «+» |

Субтитр: сөзбе-сөз синхрон, маңызды сөздер түсті «маркермен» (сары / қызыл / жасыл / күлгін).
Дыбыс: дауыс тазаланды (шу, EQ, компрессор, −14 LUFS), синтезделген фон музыкасы дауыс кезінде автоматты басылады, SFX (whoosh, pop, мөр, ding).
Түпнұсқадағы CapCut белгісі мен CapCut ауысу кадрлары (3.47–3.7 жарқыл, 11.4–11.7 бұлыңғыр) тазаланды.

## Қайта жасау
```
python3 coffee_dtx/align.py                        # data/text.txt ↔ Whisper уақыттары -> timing.js
python3 coffee_dtx/prep.py FRAMES MATTES PREP      # кадрлар + адам ойығы (BiRefNet-portrait маскалары)
node coffee_dtx/render.js PREP silent.mp4          # видео + silent_sfx.json
python3 coffee_dtx/audio.py SOURCE.mov silent_sfx.json AUD   # дауыс + музыка + SFX -> mix.wav
```
Мәтінді түзету: `coffee_dtx/data/text.txt` → `align.py` → қайта рендер.
