import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "crud"))

import api  # noqa: E402
import banco  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(banco, "ARQUIVO", tmp_path / "test-produtos.db")
    with TestClient(api.app, raise_server_exceptions=False) as test_client:
        with sqlite3.connect(banco.ARQUIVO) as connection:
            connection.execute("DELETE FROM produtos")
        yield test_client
