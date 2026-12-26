CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cashiers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, photo TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS wallets(
  id INTEGER PRIMARY KEY, type TEXT NOT NULL CHECK(type IN('etisalat','vodafone','instapay')),
  number TEXT NOT NULL, owner TEXT NOT NULL,
  monthly INTEGER, daily INTEGER,            -- بالقروش
  opening_used INTEGER NOT NULL DEFAULT 0, opening_month TEXT,
  closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS operations(
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, created_at TEXT NOT NULL,
  cashier_id INTEGER NOT NULL REFERENCES cashiers(id),
  wallet_id INTEGER NOT NULL REFERENCES wallets(id),
  wallet_number TEXT NOT NULL,
  order_no TEXT NOT NULL, ref TEXT NOT NULL UNIQUE,
  amount INTEGER NOT NULL CHECK(amount > 0),
  proof BLOB, proof_type TEXT, proof_sha TEXT UNIQUE,
  archived INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ops_day ON operations(day);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, username TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL, role TEXT NOT NULL, cashier_id INTEGER, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, order_no TEXT NOT NULL,
  amount INTEGER NOT NULL, wallet_id INTEGER NOT NULL, cashier_id INTEGER NOT NULL, by_uid INTEGER NOT NULL,
  driver_id INTEGER, status TEXT NOT NULL DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS web_orders(id INTEGER PRIMARY KEY, token TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL,
  name TEXT NOT NULL, phone TEXT NOT NULL, kind TEXT NOT NULL, address TEXT, request TEXT NOT NULL,
  items TEXT, fee INTEGER NOT NULL DEFAULT 0, total INTEGER, wallet_id INTEGER, cashier_id INTEGER,
  driver_id INTEGER, sender TEXT, proof BLOB, proof_type TEXT, status TEXT NOT NULL DEFAULT 'new', op_id INTEGER);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, uid INTEGER, role TEXT, text TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ops_wallet ON operations(wallet_id, day);
CREATE INDEX IF NOT EXISTS ops_proof ON operations(proof_sha);
CREATE INDEX IF NOT EXISTS web_status ON web_orders(status, wallet_id);
CREATE INDEX IF NOT EXISTS notes_to ON notes(uid, role, id);
