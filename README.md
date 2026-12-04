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
# «Алатау» — Құлшығаш шежіресі (`out/alatau_video.mp4`, ~65 сек, 1080×1920)
Референс видеоның стилінде: жалпақ 2D кейіпкерлер (қалпақ, тақия, бөрік, кимешек, дулыға, шапан, бұрым),
стикер-контур, жоғарыда «пилюля» атаулар, шежіре сызбалары, жұлдызды/шапақ фондар, түйіршік пен виньетка.

- **Хук (0–4 сек):** алтын «АЛАТАУ!» жазуы дірілмен шығады + «ҚОҢЫРАТ ҰРАНЫ», «ҚАЙ АТАДАН?» белгілері, төмен «бум» дыбысы.
- **Субтитр:** әр жол — бір кадр (`alatau/script.json`, `|` — кадр бөлгіш). Айтылып жатқан сөз сарыға боялады.
- **Мән беретін сөздер:** `*сөз*` — сары маркер-плашка, `~сөз~` — қызыл плашка (қайтыс, емес...), сөз айтылғанда «сызылып» шығады.
- Сол жақ жоғарыда тұрақты «шежіре бойынша» белгісі.
- Сахналар: 1 дала+сарбаздар · 2 Құлшығаш + тізбек (Мелде би ✕) · 3 Орын би сызбасы · 4 киіз үй (шаңырақ), Жезбике, әмеңгерлік ·
  5 бесік, «Көктің ұлы» · 6 үш бұтақты ағаш → Досай → Жиенәлі · 7 Алатау батыр, ту, қол · 8 ұран/таңба (босаға) · 9 жүргізуші, «Комментарийге жаз ↓».

## Дауыс
`assets/voice_alatau.wav` — қазақша TTS (facebook/mms-tts-kaz), референстегі ер адам дауысының **биіктігі, интонация
ауқымы және тембр спектріне** жақындатылған (WORLD вокодер + спектр EQ). Референстен тек статистика сақталады: `alatau/voice_profile.json`.
Нақты дауыс клондау жасалған жоқ — қажет болса, өз дауысыңызды/рұқсаты бар дикторды жазып, `assets/voice_alatau.wav`-ты ауыстырыңыз
да, `transcribe.py` → `align.py` → `render.js` іске қосыңыз.

## Қайта жасау
```
pip install torch transformers pyworld librosa soundfile scipy faster-whisper demucs
python -m demucs --two-stems vocals ref.wav            # референстен дауысты бөлу
python alatau/profile.py separated/.../vocals.wav       # -> voice_profile.json
python alatau/voice.py                                  # -> assets/voice_alatau.wav, sentences.json
python alatau/transcribe.py && python3 alatau/align.py  # -> alatau/timing.js
node alatau/render.js                                   # -> out/alatau_video.mp4 (музыка: alatau/music.py)
python3 alatau/srt.py                                   # -> out/alatau_subtitles.srt (CapCut үшін)
```
