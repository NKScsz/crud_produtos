"""Camada de dados SQLite do cadastro de produtos."""

import math
import os
import random
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_database_path = Path(os.getenv("DATABASE_PATH") or "crud/produtos.db")
ARQUIVO = _database_path if _database_path.is_absolute() else _PROJECT_ROOT / _database_path
CATEGORIAS = ["Informática", "Móveis", "Periféricos", "Papelaria"]


class NomeDuplicadoError(ValueError):
    """Indica que já existe produto ativo com o mesmo nome."""


def _conectar():
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ARQUIVO)
    con.row_factory = sqlite3.Row
    return con


def _executar(sql, params=()):
    with closing(_conectar()) as con, con:
        return [dict(row) for row in con.execute(sql, params).fetchall()]


def iniciar():
    """Cria o esquema, migra bancos antigos e inclui exemplos só na primeira criação."""
    criou_tabela = False
    with closing(_conectar()) as con, con:
        exists = con.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'produtos'"
        ).fetchone()
        if not exists:
            con.execute("""
                CREATE TABLE produtos (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome       TEXT    NOT NULL UNIQUE COLLATE NOCASE,
                    categoria  TEXT    NOT NULL,
                    preco      REAL    NOT NULL CHECK (preco >= 0),
                    estoque    INTEGER NOT NULL CHECK (estoque >= 0),
                    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            criou_tabela = True
        else:
            columns = {
                row["name"] for row in con.execute("PRAGMA table_info(produtos)")
            }
            if "created_at" not in columns:
                con.execute(
                    "ALTER TABLE produtos ADD COLUMN created_at TEXT NOT NULL DEFAULT ''"
                )
            if "updated_at" not in columns:
                con.execute(
                    "ALTER TABLE produtos ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''"
                )
            con.execute("""
                UPDATE produtos
                SET created_at = COALESCE(NULLIF(created_at, ''), CURRENT_TIMESTAMP),
                    updated_at = COALESCE(NULLIF(updated_at, ''), CURRENT_TIMESTAMP)
            """)

        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_produtos_categoria ON produtos(categoria)"
        )
        con.execute(
            "CREATE INDEX IF NOT EXISTS idx_produtos_created_at ON produtos(created_at)"
        )

    if criou_tabela:
        sorteio = random.Random(42)
        base = {
            "Informática": ["Notebook 14", "Monitor 24", "SSD 1TB"],
            "Móveis": ["Cadeira ergonômica", "Mesa 120cm", "Gaveteiro"],
            "Periféricos": ["Teclado mecânico", "Mouse sem fio", "Webcam HD"],
            "Papelaria": ["Caderno A4", "Caneta azul (cx)", "Papel sulfite"],
        }
        for categoria, nomes in base.items():
            for nome in nomes:
                criar(
                    nome,
                    categoria,
                    round(sorteio.uniform(15, 3500), 2),
                    sorteio.randint(0, 80),
                )


def _filtros(busca="", categoria=None, min_preco=None, max_preco=None,
             min_estoque=None, max_estoque=None):
    clauses = []
    params = []
    if busca:
        literal = busca.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        clauses.append("nome LIKE ? ESCAPE '\\'")
        params.append(f"%{literal}%")
    if categoria is not None:
        clauses.append("categoria = ?")
        params.append(categoria)
    if min_preco is not None:
        clauses.append("preco >= ?")
        params.append(min_preco)
    if max_preco is not None:
        clauses.append("preco <= ?")
        params.append(max_preco)
    if min_estoque is not None:
        clauses.append("estoque >= ?")
        params.append(min_estoque)
    if max_estoque is not None:
        clauses.append("estoque <= ?")
        params.append(max_estoque)
    return (" WHERE " + " AND ".join(clauses) if clauses else "", params)


def listar(busca=""):
    """Lista todos os produtos; mantido para a interface Streamlit."""
    where, params = _filtros(busca=busca)
    return _executar(
        f"SELECT * FROM produtos{where} ORDER BY nome COLLATE NOCASE, id",
        params,
    )


def listar_paginado(
    *,
    busca="",
    categoria=None,
    min_preco=None,
    max_preco=None,
    min_estoque=None,
    max_estoque=None,
    ordenar_por="nome",
    ordem="asc",
    limite=20,
    deslocamento=0,
):
    """Lista produtos com filtros parametrizados, ordenação permitida e paginação."""
    colunas = {
        "nome": "nome COLLATE NOCASE",
        "categoria": "categoria COLLATE NOCASE",
        "preco": "preco",
        "estoque": "estoque",
        "createdAt": "created_at",
        "updatedAt": "updated_at",
    }
    if ordenar_por not in colunas or ordem not in {"asc", "desc"}:
        raise ValueError("Ordenação inválida.")

    where, params = _filtros(
        busca,
        categoria,
        min_preco,
        max_preco,
        min_estoque,
        max_estoque,
    )
    direction = ordem.upper()
    with closing(_conectar()) as con, con:
        total = con.execute(
            f"SELECT COUNT(*) FROM produtos{where}", params
        ).fetchone()[0]
        items = [
            dict(row)
            for row in con.execute(
                f"""
                SELECT * FROM produtos{where}
                ORDER BY {colunas[ordenar_por]} {direction}, id ASC
                LIMIT ? OFFSET ?
                """,
                (*params, limite, deslocamento),
            ).fetchall()
        ]
    return items, total


def obter(produto_id):
    rows = _executar("SELECT * FROM produtos WHERE id = ?", (produto_id,))
    return rows[0] if rows else None


def resumo():
    rows = _executar("""
        SELECT COUNT(*) AS produtos,
               COALESCE(SUM(estoque), 0) AS unidades,
               COALESCE(SUM(preco * estoque), 0) AS valor_estoque,
               COALESCE(SUM(CASE WHEN estoque <= 5 THEN 1 ELSE 0 END), 0) AS estoque_baixo
        FROM produtos
    """)
    return rows[0]


def _validar(nome, categoria, preco, estoque):
    if not isinstance(nome, str):
        raise ValueError("Informe um nome válido para o produto.")
    nome = nome.strip()
    if not nome:
        raise ValueError("Informe o nome do produto.")
    if len(nome) > 200:
        raise ValueError("O nome deve ter no máximo 200 caracteres.")
    if categoria not in CATEGORIAS:
        raise ValueError("Categoria inválida.")
    try:
        preco = float(preco)
    except (TypeError, ValueError):
        raise ValueError("Informe um preço válido.") from None
    if not math.isfinite(preco) or preco < 0:
        raise ValueError("O preço deve ser um valor finito não negativo.")
    if isinstance(estoque, bool) or not isinstance(estoque, int) or estoque < 0:
        raise ValueError("O estoque deve ser um número inteiro não negativo.")
    return nome, categoria, preco, estoque


def _gravar(sql, params):
    try:
        with closing(_conectar()) as con, con:
            cursor = con.execute(sql, params)
            return cursor.lastrowid, cursor.rowcount
    except sqlite3.IntegrityError as erro:
        if "produtos.nome" in str(erro).lower() or "unique constraint" in str(erro).lower():
            raise NomeDuplicadoError("Já existe um produto com esse nome.") from None
        raise


def criar(nome, categoria, preco, estoque):
    params = _validar(nome, categoria, preco, estoque)
    produto_id, _ = _gravar(
        """
        INSERT INTO produtos (nome, categoria, preco, estoque, created_at, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """,
        params,
    )
    return produto_id


def atualizar(produto_id, nome, categoria, preco, estoque):
    params = _validar(nome, categoria, preco, estoque)
    _, rowcount = _gravar(
        """
        UPDATE produtos
        SET nome = ?, categoria = ?, preco = ?, estoque = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (*params, produto_id),
    )
    return rowcount > 0


def excluir(produto_id):
    _, rowcount = _gravar("DELETE FROM produtos WHERE id = ?", (produto_id,))
    return rowcount > 0
