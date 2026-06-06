import sqlite3
from flask import g, current_app
from datetime import date


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE_PATH'],
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    from flask import current_app
    db = sqlite3.connect(current_app.config['DATABASE_PATH'])
    db.execute("PRAGMA foreign_keys = ON")
    _create_tables(db)
    db.close()


def _create_tables(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS lotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            data_abertura TEXT NOT NULL,
            data_fechamento TEXT,
            status TEXT DEFAULT 'ativo',
            objetivo_peso REAL,
            observacoes TEXT
        );

        CREATE TABLE IF NOT EXISTS animais (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brinco TEXT UNIQUE NOT NULL,
            nome TEXT,
            raca TEXT,
            sexo TEXT CHECK(sexo IN ('M','F')) DEFAULT 'M',
            peso_entrada REAL NOT NULL,
            peso_atual REAL,
            data_entrada TEXT NOT NULL,
            data_saida TEXT,
            lote_id INTEGER REFERENCES lotes(id),
            status TEXT DEFAULT 'ativo' CHECK(status IN ('ativo','vendido','morto')),
            preco_compra REAL,
            observacoes TEXT
        );

        CREATE TABLE IF NOT EXISTS pesagens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_id INTEGER NOT NULL REFERENCES animais(id),
            peso REAL NOT NULL,
            data TEXT NOT NULL,
            observacao TEXT
        );

        CREATE TABLE IF NOT EXISTS insumos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            unidade TEXT NOT NULL,
            quantidade_atual REAL DEFAULT 0,
            quantidade_minima REAL DEFAULT 0,
            preco_unitario REAL DEFAULT 0,
            fornecedor TEXT
        );

        CREATE TABLE IF NOT EXISTS movimentacoes_estoque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            insumo_id INTEGER NOT NULL REFERENCES insumos(id),
            tipo TEXT NOT NULL CHECK(tipo IN ('entrada','saida','ajuste')),
            quantidade REAL NOT NULL,
            custo_unitario REAL,
            data TEXT NOT NULL,
            lote_id INTEGER REFERENCES lotes(id),
            observacao TEXT
        );

        CREATE TABLE IF NOT EXISTS financeiro (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL CHECK(tipo IN ('receita','despesa')),
            categoria TEXT NOT NULL,
            descricao TEXT NOT NULL,
            valor REAL NOT NULL,
            data TEXT NOT NULL,
            animal_id INTEGER REFERENCES animais(id),
            lote_id INTEGER REFERENCES lotes(id),
            observacao TEXT
        );
    """)
    db.commit()


def get_farm_context() -> dict:
    db = sqlite3.connect(current_app.config['DATABASE_PATH'])
    db.row_factory = sqlite3.Row

    animais_ativos = db.execute(
        "SELECT COUNT(*) as total, AVG(peso_atual) as peso_medio FROM animais WHERE status='ativo'"
    ).fetchone()

    lotes_ativos = db.execute(
        "SELECT COUNT(*) as total FROM lotes WHERE status='ativo'"
    ).fetchone()

    financeiro_mes = db.execute("""
        SELECT
            SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END) as receitas,
            SUM(CASE WHEN tipo='despesa' THEN valor ELSE 0 END) as despesas
        FROM financeiro
        WHERE strftime('%Y-%m', data) = strftime('%Y-%m', 'now')
    """).fetchone()

    estoque_baixo = db.execute(
        "SELECT COUNT(*) as total FROM insumos WHERE quantidade_atual <= quantidade_minima AND quantidade_minima > 0"
    ).fetchone()

    financeiro_total = db.execute("""
        SELECT
            SUM(CASE WHEN tipo='receita' THEN valor ELSE 0 END) as receitas_total,
            SUM(CASE WHEN tipo='despesa' THEN valor ELSE 0 END) as despesas_total
        FROM financeiro
    """).fetchone()

    animais_recentes = db.execute(
        "SELECT brinco, raca, peso_atual, status FROM animais ORDER BY id DESC LIMIT 5"
    ).fetchall()

    insumos_criticos = db.execute(
        "SELECT nome, categoria, quantidade_atual, quantidade_minima, unidade FROM insumos WHERE quantidade_atual <= quantidade_minima AND quantidade_minima > 0"
    ).fetchall()

    db.close()

    receitas_total = financeiro_total['receitas_total'] or 0
    despesas_total = financeiro_total['despesas_total'] or 0

    return {
        'animais_ativos': animais_ativos['total'] or 0,
        'peso_medio': round(animais_ativos['peso_medio'] or 0, 1),
        'lotes_ativos': lotes_ativos['total'] or 0,
        'receitas_mes': round(financeiro_mes['receitas'] or 0, 2),
        'despesas_mes': round(financeiro_mes['despesas'] or 0, 2),
        'lucro_mes': round((financeiro_mes['receitas'] or 0) - (financeiro_mes['despesas'] or 0), 2),
        'receitas_total': round(receitas_total, 2),
        'despesas_total': round(despesas_total, 2),
        'lucro_total': round(receitas_total - despesas_total, 2),
        'estoque_alertas': estoque_baixo['total'] or 0,
        'animais_recentes': [dict(a) for a in animais_recentes],
        'insumos_criticos': [dict(i) for i in insumos_criticos],
        'data_hoje': str(date.today()),
    }
