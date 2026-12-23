import sqlite3

import banco


def test_iniciar_migra_banco_existente_sem_perder_produtos(tmp_path, monkeypatch):
    database = tmp_path / "legacy.db"
    monkeypatch.setattr(banco, "ARQUIVO", database)
    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TABLE produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE COLLATE NOCASE,
                categoria TEXT NOT NULL,
                preco REAL NOT NULL,
                estoque INTEGER NOT NULL
            )
        """)
        connection.execute(
            "INSERT INTO produtos (nome, categoria, preco, estoque) VALUES (?, ?, ?, ?)",
            ("Produto legado", "Papelaria", 10, 5),
        )

    banco.iniciar()
    migrated = banco.obter(1)
    assert migrated["nome"] == "Produto legado"
    assert migrated["created_at"]
    assert migrated["updated_at"]
    assert len(banco.listar()) == 1

    new_id = banco.criar("Produto novo", "Papelaria", 5, 2)
    created = banco.obter(new_id)
    assert created["created_at"]
    assert created["updated_at"]
