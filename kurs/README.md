# Монтаж курсы — дайын материалдар

| Файл | Ішінде не бар |
|---|---|
| [01-shablondar.md](01-shablondar.md) | 7 дайын видео шаблоны (тайминг, сценарий үлгісі, монтаж ережесі), чек-лист |
| [02-subtitr-stilderi.md](02-subtitr-stilderi.md) | 9 субтитр стилі: CapCut баптаулары кестесі, 10 ереже, қолдану жолдары |
| [03-ii-promptar.md](03-ii-promptar.md) | ИИ промпттары: сценарий, хук, субтитр түзету, дауыс, сурет, видео, музыка, CapCut ИИ, толық пайплайн |
| `styles.ass` | 9 стильдің бәрі — Aegisub / Premiere / DaVinci-ге импорт |
| `subs.py` | SRT немесе Whisper JSON → стильді субтитрді видеоға «күйдіру» (line / highlight / karaoke / pop) |
| `fonts/` | Montserrat SemiBold/ExtraBold/Black, Bad Script (қазақ әріптері бар, тегін) |
| `preview/styles.png` | Барлық стильдің превьюі |

![Стильдер](preview/styles.png)

Жылдам бастау:
```bash
python3 kurs/subs.py --list
python3 kurs/subs.py --words data/timings.json --style Reels --mode highlight --video out/video.mp4 --out out/reels.mp4
```
Керек: Python 3, Pillow (тек превью үшін), ffmpeg (libass-пен).
