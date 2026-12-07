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
# Coffee DTX reels (`out/coffee_reels.mp4`, 26 сек)
Тірі видеоны референс стилінде монтаждау: үстіңгі бейдж, «0/4 → 4/4» есептегіш, субтитр (кіші жол + үлкен Oswald сөз),
«−15 КГ» толық экран, видео карточкаға кішірейетін чек-лист, punch-in зум, фон музыка + whoosh/tick дыбыстары.
```
python3 coffee/render_coffee.py путь/к/видео.mov     # --preview 6 немесе --stills 3,10 тексеру үшін
python3 coffee/render_coffee.py видео.mov --music none           # музыкасыз (тренд әнді Reels/TikTok ішінде қосу үшін)
python3 coffee/render_coffee.py видео.mov --music трек.mp3       # өз трегіңіз: дауыс шыққанда өзі бәсеңдейді
```
Фон музыка (өзіміз синтездеген, авторлық құқықсыз, 112 BPM):
```
python3 coffee/make_music.py out/coffee_music.wav 26.6
python3 coffee/render_coffee.py видео.mov --music out/coffee_music.wav   # дауыс шыққанда музыка өзі бәсеңдейді
```
Дауыстағы артқы шу RNNoise (`assets/rnnoise/sh.rnnn`) + FFT шумоподавление арқылы тазаланады.
Мәтін мен уақыттар — `coffee/render_coffee.py` ішіндегі `CHUNKS`, `HABITS`, `TICK`.
