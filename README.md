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
# 3D рилс: «Көпшілік қайда — бәрі сонда…» (`out/crowd_video.mp4`, 1080×1920, ~34 сек)
Референс разборы: `docs/reference_breakdown.md` (стикмен-метафора стилі, монтажсыз бір кадр, дауыссыз музыка + SFX).
Дауыс: `assets/voice_crowd.mp3` · Мәтін: `data/text_crowd.txt` · Субтитр: `out/crowd_subtitles.srt`

**Сахна** (Three.js, кодпен 3D): жылтыр қара айна-еден, прожектор, сұр тобыр vs ақ кейіпкер.
| Уақыт | Мәтін | Көрініс |
|---|---|---|
| 0–2.6 | Көпшілік қайда — бәрі сонда… | шексіз сұр тобыр бір бағытқа жүріп барады, ақ кейіпкер ішінде |
| 3–6.8 | …сатып алса — біз де алғымыз келеді | біреудің қолында қызыл куб жанады → толқынмен бәрінде пайда болады (кейіпкерде де) |
| 6.8–10.5 | …жетістікке жетсе — артта қалғандай… | алда алтын жарықта бағана көтеріледі; тобыр асығады, кейіпкер кішірейіп артта қалады |
| 11–12.3 | Бірақ неге? | бәрі қатып қалады, жарық сөнеді, соққы (boom) |
| 12.5–18.5 | …өзгелерге қарап өмір сүріп жүрміз бе? | камера тұрып қалған кейіпкерді айналады, тобыр жанынан ағып өтеді; ол қызыл кубты тастайды |
| 18.5–23.5 | …жолы бірдей болуға міндетті емес | кейіпкер бұрылады, аяғынан бастап алтын жол жанады |
| 23.5–27.8 | Біреудің уақыты — бір бөлек… | тобыр асығады (жылдам тықыл), ол өз жолымен асықпай жүреді (баяу тықыл) |
| 28–34 | Көпшілік таңдаған жол… | камера жоғары көтеріледі: сұр-қызыл тобыр ағыны және бір ақ адамның алтын жолы → «Өз жолыңмен жүр.» |

**Шрифт**: Cormorant Garamond (тақырып, акцент сөздер — italic, шампан-алтын #e9c987) + Inter Tight (субтитр). Екеуі де қазақ әріптерін толық қолдайды.
**Дыбыс**: `crowd3d/music.py` — синтезделген пад + пиано, марш пульсі, куб «pop»-тары, бағана shimmer, riser → тыныштық → boom, тықылдар, соңғы аккорд; дауыс астында автоматты дакинг.

```
cd crowd3d && npm install && cd ..
python3 crowd3d/make_timing.py          # субтитр уақыттары (data/timings_crowd.json -> crowd3d/timing.js)
node crowd3d/render.js                  # кадрлар + музыка + дауыс -> out/crowd_video.mp4
node crowd3d/render.js --stills 1,11.5,30 /tmp   # жеке кадрларды тексеру
```
Уақыттар `crowd3d/scene.js` ішіндегі `TL`, камера — `camAt()`, мәтін стилі — `crowd3d/index.html`.
