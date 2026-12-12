-- «Телефонмен монтаж» боты: оқушылар кестесі (Cloudflare D1 / SQLite)
CREATE TABLE IF NOT EXISTS students (
  chat_id         INTEGER PRIMARY KEY,             -- Telegram чат ID
  tg_user_id      INTEGER NOT NULL,                -- Telegram қолданушы ID
  tg_username     TEXT,                            -- @username (болса)
  tg_first_name   TEXT,                            -- Telegram-дағы аты
  full_name       TEXT,                            -- оқушы жазған аты-жөні
  phone           TEXT,                            -- Contact батырмасы арқылы алынған нөмір
  step            TEXT NOT NULL DEFAULT 'ask_name',
                  -- ask_name → ask_phone → await_payment → pending_review → paid
  source          TEXT,                            -- қайдан келді (мысалы: site)
  receipt_file_id TEXT,                            -- Kaspi чегінің Telegram file_id
  receipt_msg_id  INTEGER,                         -- чек хабарының ID (оқушы чатында)
  receipt_at      TEXT,                            -- чек жіберілген уақыт (UTC)
  paid_at         TEXT,                            -- төлем расталған уақыт (UTC)
  created_at      TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
  registered_at   TEXT                             -- аты-жөн мен нөмір алынған уақыт (UTC)
);
CREATE INDEX IF NOT EXISTS idx_students_step ON students(step);
