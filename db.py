# -*- coding: utf-8 -*-
import os
from datetime import datetime
from sqlalchemy import create_engine, text

DB_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "finance.db")
engine = create_engine(f"sqlite:///{DB_PATH}", future=True)

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    company_name TEXT DEFAULT 'Minha Empresa',
    show_card_fees INTEGER DEFAULT 0,
    fee_debito REAL DEFAULT 0.0,
    fee_credito_vista REAL DEFAULT 0.0,
    fee_credito_parc REAL DEFAULT 0.0,
    fee_pix REAL DEFAULT 0.0,
    fee_transf REAL DEFAULT 0.0,
    fee_dinheiro REAL DEFAULT 0.0
);

INSERT OR IGNORE INTO settings (id) VALUES (1);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('Receita','Despesa'))
);

CREATE TABLE IF NOT EXISTS subcategories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    UNIQUE(category_id, name),
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('Receita','Despesa')),
    category_id INTEGER NOT NULL,
    subcategory_id INTEGER,
    amount REAL NOT NULL,
    payment_method TEXT,
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (category_id) REFERENCES categories(id),
    FOREIGN KEY (subcategory_id) REFERENCES subcategories(id)
);
"""

def init_db():
    with engine.begin() as conn:
        for stmt in SCHEMA_SQL.split(";"):
            s = stmt.strip()
            if s:
                conn.execute(text(s))

def execute(query, params=None):
    with engine.begin() as conn:
        return conn.execute(text(query), params or {})

def fetchall(query, params=None):
    with engine.begin() as conn:
        res = conn.execute(text(query), params or {})
        rows = [dict(r._mapping) for r in res.fetchall()]
    return rows

def fetchone(query, params=None):
    with engine.begin() as conn:
        res = conn.execute(text(query), params or {})
        row = res.fetchone()
        return dict(row._mapping) if row else None
