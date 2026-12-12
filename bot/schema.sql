-- «Телефонмен монтаж» боты: оқушылар кестесі (Cloudflare D1 / SQLite)
CREATE TABLE IF NOT EXISTS students (
  chat_id       INTEGER PRIMARY KEY,           -- Telegram чат ID
  tg_user_id    INTEGER NOT NULL,              -- Telegram қолданушы ID
  tg_username   TEXT,                          -- @username (болса)
  tg_first_name TEXT,                          -- Telegram-дағы аты
  full_name     TEXT,                          -- оқушы жазған аты-жөні
  phone         TEXT,                          -- Contact батырмасы арқылы алынған нөмір
  step          TEXT NOT NULL DEFAULT 'ask_name', -- ask_name | ask_phone | done
  source        TEXT,                          -- қайдан келді (мысалы: site)
  created_at    TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at    TEXT NOT NULL DEFAULT (datetime('now')),
  registered_at TEXT                           -- тіркелу аяқталған уақыт (UTC)
);
CREATE INDEX IF NOT EXISTS idx_students_step ON students(step);
