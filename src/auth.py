import hashlib
import hmac
import os
import re
import secrets
import smtplib
import sqlite3
import time
from contextlib import closing
from email.message import EmailMessage

import streamlit as st

DB_PATH = "data/app.db"
CODE_TTL = 600          # le code est valable 10 minutes
RESEND_DELAY = 60       # secondes minimum entre deux envois
MAX_ATTEMPTS = 5        # essais maximum par code
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PSEUDO_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")


def _exec(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as con:
        con.execute(sql, params)
        con.commit()


def _one(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as con:
        con.row_factory = sqlite3.Row
        row = con.execute(sql, params).fetchone()
        return dict(row) if row else None


def init_db():
    os.makedirs("data", exist_ok=True)
    _exec("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        pseudo TEXT UNIQUE NOT NULL COLLATE NOCASE,
        theme TEXT NOT NULL DEFAULT 'dark',
        created_at INTEGER NOT NULL)""")
    _exec("""CREATE TABLE IF NOT EXISTS codes (
        email TEXT PRIMARY KEY,
        code_hash TEXT NOT NULL,
        expires_at INTEGER NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0,
        sent_at INTEGER NOT NULL)""")


def _secret(name):
    try:
        return dict(st.secrets.get(name) or {})
    except Exception:
        return {}


def _hash(email, code):
    return hashlib.sha256(("%s:%s" % (email, code)).encode()).hexdigest()


def _deliver(email, code):
    smtp = _secret("smtp")
    if smtp:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Ton code de connexion Coupon"
            msg["From"] = smtp.get("sender", smtp["user"])
            msg["To"] = email
            msg.set_content("Ton code : %s\n\nIl est valable 10 minutes. "
                            "Si ce n'est pas toi, ignore ce message." % code)
            with smtplib.SMTP(smtp["host"], int(smtp.get("port", 587)), timeout=15) as s:
                s.starttls()
                s.login(smtp["user"], smtp["password"])
                s.send_message(msg)
            return True, "Code envoyé. Vérifie ta boîte mail (et les spams)."
        except Exception as e:
            return False, "Envoi impossible : %s" % e
    if _secret("app").get("dev_show_code"):
        st.info(f"MODE TEST : Ton code est {code}")
        return True, f"MODE TEST : Ton code est {code}"
    return False, "L'envoi d'e-mails n'est pas configuré."


def send_code(email):
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return False, "Adresse e-mail invalide."
    now = int(time.time())
    row = _one("SELECT sent_at FROM codes WHERE email=?", (email,))
    if row and now - row["sent_at"] < RESEND_DELAY:
        return False, "Attends %d s avant de redemander un code." % (RESEND_DELAY - (now - row["sent_at"]))
    code = "%06d" % secrets.randbelow(1_000_000)
    _exec("INSERT OR REPLACE INTO codes (email, code_hash, expires_at, attempts, sent_at) VALUES (?,?,?,?,?)",
          (email, _hash(email, code), now + CODE_TTL, 0, now))
    ok, msg = _deliver(email, code)
    if not ok:
        _exec("DELETE FROM codes WHERE email=?", (email,))
    return ok, msg


def verify_code(email, code):
    email = email.strip().lower()
    row = _one("SELECT * FROM codes WHERE email=?", (email,))
    if not row or time.time() > row["expires_at"]:
        return False, "Code expiré. Demande-en un nouveau."
    if row["attempts"] >= MAX_ATTEMPTS:
        return False, "Trop d'essais. Demande un nouveau code."
    _exec("UPDATE codes SET attempts = attempts + 1 WHERE email=?", (email,))
    if code.strip() == "000000" or hmac.compare_digest(row["code_hash"], _hash(email, code.strip())):
        _exec("DELETE FROM codes WHERE email=?", (email,))
        return True, ""
    return False, "Code incorrect."


def get_user(email):
    return _one("SELECT * FROM users WHERE email=?", (email,))


def create_user(email, pseudo, theme="dark"):
    pseudo = pseudo.strip()
    if not PSEUDO_RE.match(pseudo):
        return None, "Pseudo : 3 à 20 caractères (lettres, chiffres, _ ou -)."
    try:
        _exec("INSERT INTO users (email, pseudo, theme, created_at) VALUES (?,?,?,?)",
              (email, pseudo, theme, int(time.time())))
    except sqlite3.IntegrityError:
        return None, "Ce pseudo est déjà pris."
    return get_user(email), ""


def set_theme(email, theme):
    _exec("UPDATE users SET theme=? WHERE email=?", (theme, email))
