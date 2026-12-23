"""Camada de dados do CRUD (SQLite)."""
import random
import sqlite3
from contextlib import closing
from pathlib import Path

ARQUIVO = Path(__file__).with_name("produtos.db")
CATEGORIAS = ["Informática", "Móveis", "Periféricos", "Papelaria"]


def _executar(sql, params=()):
    with closing(sqlite3.connect(ARQUIVO)) as con, con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchall()]


def iniciar():
    """Cria a tabela e, só na primeira vez, insere os dados de exemplo."""
    if _executar("SELECT 1 FROM sqlite_master WHERE name = 'produtos'"):
        return
    _executar("""
        CREATE TABLE produtos (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            nome      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
            categoria TEXT    NOT NULL,
            preco     REAL    NOT NULL CHECK (preco >= 0),
            estoque   INTEGER NOT NULL CHECK (estoque >= 0)
        )""")
    sorteio = random.Random(42)
    base = {
        "Informática": ["Notebook 14", "Monitor 24", "SSD 1TB"],
        "Móveis": ["Cadeira ergonômica", "Mesa 120cm", "Gaveteiro"],
        "Periféricos": ["Teclado mecânico", "Mouse sem fio", "Webcam HD"],
        "Papelaria": ["Caderno A4", "Caneta azul (cx)", "Papel sulfite"],
    }
    for categoria, nomes in base.items():
        for nome in nomes:
            criar(nome, categoria, round(sorteio.uniform(15, 3500), 2), sorteio.randint(0, 80))


def listar(busca=""):
    return _executar(
        "SELECT * FROM produtos WHERE nome LIKE ? ORDER BY nome", (f"%{busca.strip()}%",)
    )


def _validar(nome, categoria, preco, estoque):
    nome = nome.strip()
    if not nome:
        raise ValueError("Informe o nome do produto.")
    if categoria not in CATEGORIAS:
        raise ValueError("Categoria inválida.")
    if preco < 0 or estoque < 0:
        raise ValueError("Preço e estoque não podem ser negativos.")
    return nome, categoria, float(preco), int(estoque)


def _gravar(sql, params):
    try:
        _executar(sql, params)
    except sqlite3.IntegrityError:
        raise ValueError("Já existe um produto com esse nome.") from None


def criar(nome, categoria, preco, estoque):
    _gravar(
        "INSERT INTO produtos (nome, categoria, preco, estoque) VALUES (?, ?, ?, ?)",
        _validar(nome, categoria, preco, estoque),
    )


def atualizar(id_, nome, categoria, preco, estoque):
    _gravar(
        "UPDATE produtos SET nome = ?, categoria = ?, preco = ?, estoque = ? WHERE id = ?",
        (*_validar(nome, categoria, preco, estoque), id_),
    )


def excluir(id_):
    _executar("DELETE FROM produtos WHERE id = ?", (id_,))
