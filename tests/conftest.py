"""Configuracao compartilhada dos testes.

Rodar na raiz do repositorio:

    pytest tests/ -v

Cada execucao cria um banco novo em pasta temporaria com o mesmo seed do banco real
(sqlite_populate.py): admin e dono das predictions 1 e 2; analista, das 3, 4 e 5.
O arquivo fastapi/database.db nao e lido nem alterado.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

FASTAPI_DIR = Path(__file__).resolve().parent.parent / "fastapi"
sys.path.insert(0, str(FASTAPI_DIR))

# O caminho do banco precisa estar definido antes de importar config/main.
_tmp_dir = tempfile.mkdtemp(prefix="tp3-tests-")
os.environ["DATABASE_PATH"] = str(Path(_tmp_dir) / "database.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from config import DATABASE_PATH  # noqa: E402
from sqlite_database import build_database  # noqa: E402

build_database(DATABASE_PATH)

from main import app  # noqa: E402
from security.rate_limit import limiter  # noqa: E402

ADMIN = ("admin", "Infnet@2025")
ANALISTA = ("analista", "Analista@2025")


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
    shutil.rmtree(_tmp_dir, ignore_errors=True)


@pytest.fixture(autouse=True)
def reset_rate_limit():
    """Zera os contadores do SlowAPI antes de cada teste. Sem isso, o limite de 10/min do /auth/token
    faria testes nao relacionados falharem com 429."""
    limiter.reset()
    yield


@pytest.fixture
def login(client):
    def _login(username: str, password: str):
        return client.post("/auth/token", data={"username": username, "password": password})

    return _login


@pytest.fixture
def admin_headers(login):
    return {"Authorization": f"Bearer {login(*ADMIN).json()['access_token']}"}


@pytest.fixture
def analista_headers(login):
    return {"Authorization": f"Bearer {login(*ANALISTA).json()['access_token']}"}
