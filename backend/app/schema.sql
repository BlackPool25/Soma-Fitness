PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS profiles (
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL DEFAULT '',
  sex TEXT NOT NULL DEFAULT 'male',
  age INTEGER NOT NULL DEFAULT 25,
  height_cm REAL NOT NULL DEFAULT 175.0,
  start_weight_kg REAL,
  goal_weight_kg REAL DEFAULT 75,
  goal_rate_kg_wk REAL DEFAULT 0.5,
  activity_level TEXT NOT NULL DEFAULT 'moderate',
  target_calories REAL DEFAULT 2300,
  protein_target_g REAL DEFAULT 160,
  fat_target_g REAL DEFAULT 65,
  carb_target_g REAL DEFAULT 235,
  fiber_target_g REAL DEFAULT 30,
  water_target_ml REAL DEFAULT 3000,
  steps_target INTEGER DEFAULT 9000,
  sleep_target_h REAL DEFAULT 7.5,
  bedtime TEXT DEFAULT '22:45',
  wake_time TEXT DEFAULT '06:00',
  training_days TEXT NOT NULL DEFAULT '[0,1,3,4,5]',
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  onboarding_done INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS foods (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  brand TEXT,
  category TEXT DEFAULT 'general',
  serving_name TEXT DEFAULT '100 g',
  serving_g REAL DEFAULT 100,
  kcal REAL NOT NULL DEFAULT 0,
  protein REAL NOT NULL DEFAULT 0,
  carbs REAL NOT NULL DEFAULT 0,
  fat REAL NOT NULL DEFAULT 0,
  fiber REAL DEFAULT 0,
  sugar REAL DEFAULT 0,
  sodium REAL DEFAULT 0,
  source TEXT NOT NULL DEFAULT 'seed',
  barcode TEXT UNIQUE,
  is_favorite INTEGER NOT NULL DEFAULT 0,
  user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_foods_name ON foods(name);

CREATE TABLE IF NOT EXISTS food_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  meal TEXT NOT NULL DEFAULT 'snack',
  food_id INTEGER REFERENCES foods(id) ON DELETE SET NULL,
  recipe_id INTEGER REFERENCES recipes(id) ON DELETE SET NULL,
  name TEXT NOT NULL,
  quantity_g REAL NOT NULL DEFAULT 0,
  serving_label TEXT,
  kcal REAL NOT NULL DEFAULT 0,
  protein REAL NOT NULL DEFAULT 0,
  carbs REAL NOT NULL DEFAULT 0,
  fat REAL NOT NULL DEFAULT 0,
  fiber REAL DEFAULT 0,
  sugar REAL DEFAULT 0,
  sodium REAL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_food_logs_user_date ON food_logs(user_id, date);

CREATE TABLE IF NOT EXISTS recipes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  servings REAL NOT NULL DEFAULT 1,
  serving_name TEXT NOT NULL DEFAULT '1 serving',
  items TEXT NOT NULL DEFAULT '[]',
  kcal REAL NOT NULL DEFAULT 0,
  protein REAL NOT NULL DEFAULT 0,
  carbs REAL NOT NULL DEFAULT 0,
  fat REAL NOT NULL DEFAULT 0,
  fiber REAL NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS body_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  weight_kg REAL,
  waist_cm REAL,
  neck_cm REAL,
  chest_cm REAL,
  arm_cm REAL,
  forearm_cm REAL,
  thigh_cm REAL,
  calf_cm REAL,
  hip_cm REAL,
  notes TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(user_id, date)
);

CREATE TABLE IF NOT EXISTS daily_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  steps INTEGER,
  water_ml REAL,
  sleep_hours REAL,
  sleep_quality INTEGER,
  soreness INTEGER,
  energy INTEGER,
  mood INTEGER,
  stress INTEGER,
  creatine INTEGER NOT NULL DEFAULT 0,
  notes TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(user_id, date)
);

CREATE TABLE IF NOT EXISTS cardio_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  type TEXT NOT NULL DEFAULT 'incline_walk',
  duration_min REAL NOT NULL DEFAULT 0,
  distance_km REAL,
  incline_pct REAL,
  speed_kmh REAL,
  calories REAL,
  avg_hr REAL,
  notes TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_cardio_user_date ON cardio_logs(user_id, date);

CREATE TABLE IF NOT EXISTS photos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  angle TEXT NOT NULL DEFAULT 'front',
  filename TEXT NOT NULL,
  notes TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS exercises (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE,
  muscle_group TEXT NOT NULL,
  secondary TEXT DEFAULT '',
  equipment TEXT DEFAULT '',
  load_type TEXT NOT NULL DEFAULT 'machine',
  increment_kg REAL NOT NULL DEFAULT 2.5,
  is_compound INTEGER NOT NULL DEFAULT 0,
  cue TEXT DEFAULT '',
  machine_setup TEXT DEFAULT '',
  user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS plan_days (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  weekday INTEGER NOT NULL,
  name TEXT NOT NULL,
  focus TEXT DEFAULT '',
  sort INTEGER NOT NULL DEFAULT 0,
  rest INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_plan_days_user ON plan_days(user_id, weekday);

CREATE TABLE IF NOT EXISTS plan_exercises (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_day_id INTEGER NOT NULL REFERENCES plan_days(id) ON DELETE CASCADE,
  exercise_id INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
  order_index INTEGER NOT NULL DEFAULT 0,
  sets INTEGER NOT NULL DEFAULT 3,
  rep_min INTEGER NOT NULL DEFAULT 8,
  rep_max INTEGER NOT NULL DEFAULT 12,
  target_rir REAL NOT NULL DEFAULT 2,
  rest_sec INTEGER NOT NULL DEFAULT 90,
  notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS lift_baselines (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  exercise_id INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
  weight_kg REAL NOT NULL,
  reps INTEGER NOT NULL DEFAULT 8,
  rir REAL NOT NULL DEFAULT 2,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(user_id, exercise_id)
);

CREATE TABLE IF NOT EXISTS workout_sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date TEXT NOT NULL,
  plan_day_id INTEGER REFERENCES plan_days(id) ON DELETE SET NULL,
  name TEXT NOT NULL DEFAULT 'Workout',
  status TEXT NOT NULL DEFAULT 'active',
  started_at TEXT NOT NULL DEFAULT (datetime('now')),
  finished_at TEXT,
  duration_min REAL,
  session_rpe REAL,
  notes TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_date ON workout_sessions(user_id, date);

CREATE TABLE IF NOT EXISTS workout_sets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL REFERENCES workout_sessions(id) ON DELETE CASCADE,
  exercise_id INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
  set_number INTEGER NOT NULL DEFAULT 1,
  weight_kg REAL NOT NULL DEFAULT 0,
  reps INTEGER NOT NULL DEFAULT 0,
  rir REAL,
  is_warmup INTEGER NOT NULL DEFAULT 0,
  target_weight REAL,
  target_reps INTEGER,
  notes TEXT DEFAULT '',
  client_id TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_sets_session ON workout_sets(session_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_workout_sets_client_id ON workout_sets(client_id) WHERE client_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS reminders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  key TEXT NOT NULL,
  label TEXT NOT NULL,
  time_hhmm TEXT NOT NULL,
  days_mask INTEGER NOT NULL DEFAULT 127,
  enabled INTEGER NOT NULL DEFAULT 1,
  message TEXT DEFAULT '',
  UNIQUE(user_id, key)
);

CREATE TABLE IF NOT EXISTS push_subscriptions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  endpoint TEXT NOT NULL UNIQUE,
  p256dh TEXT NOT NULL,
  auth TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS programs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL DEFAULT '12-Week Recomp Block',
  start_date TEXT NOT NULL,
  block_weeks INTEGER NOT NULL DEFAULT 12,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ai_cache (
  cache_key TEXT PRIMARY KEY,
  payload TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);


CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS food_favorites (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  food_id INTEGER NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
  PRIMARY KEY (user_id, food_id)
);

CREATE TABLE IF NOT EXISTS station_cards (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  exercise_id INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
  gym TEXT NOT NULL DEFAULT 'Main gym',
  machine_series TEXT DEFAULT '',
  base_kg REAL DEFAULT 0,
  increment_kg REAL,
  seat_setting TEXT DEFAULT '',
  pad_setting TEXT DEFAULT '',
  notes TEXT DEFAULT '',
  pain_flag INTEGER NOT NULL DEFAULT 0,
  pain_note TEXT DEFAULT '',
  swap_exercise_id INTEGER REFERENCES exercises(id) ON DELETE SET NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(user_id, exercise_id)
);

CREATE TABLE IF NOT EXISTS life_modes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  mode TEXT NOT NULL DEFAULT 'normal',
  start_date TEXT NOT NULL,
  end_date TEXT,
  note TEXT DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS weekly_reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  week_start TEXT NOT NULL,
  wins TEXT NOT NULL DEFAULT '[]',
  change_text TEXT DEFAULT '',
  applied_action TEXT DEFAULT '',
  note TEXT DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(user_id, week_start)
);
