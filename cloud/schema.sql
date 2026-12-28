CREATE TABLE IF NOT EXISTS purchases(
  device TEXT PRIMARY KEY, code INTEGER UNIQUE NOT NULL, campaign TEXT NOT NULL,
  created INTEGER NOT NULL, until_at INTEGER NOT NULL,
  amount INTEGER NOT NULL CHECK(amount>0), seats INTEGER NOT NULL, days INTEGER NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('creating','pending','paid','closed','review')),
  link TEXT UNIQUE, next_poll INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
  agreement TEXT NOT NULL, receipt TEXT, settled INTEGER, acknowledged INTEGER, reason TEXT
);
CREATE INDEX IF NOT EXISTS work_due ON purchases(state,next_poll);
CREATE INDEX IF NOT EXISTS by_campaign ON purchases(campaign,created);
CREATE TABLE IF NOT EXISTS transfer_refs(
  ref TEXT PRIMARY KEY, code INTEGER NOT NULL REFERENCES purchases(code)
);
CREATE TABLE IF NOT EXISTS limits(bucket TEXT PRIMARY KEY, used INTEGER NOT NULL, expires INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS limits_expiration ON limits(expires);
CREATE TABLE IF NOT EXISTS helpdesk(
 id INTEGER PRIMARY KEY, digest TEXT NOT NULL UNIQUE, created INTEGER NOT NULL,
 message TEXT NOT NULL, answer TEXT, answered INTEGER
);
CREATE INDEX IF NOT EXISTS help_time ON helpdesk(created);
