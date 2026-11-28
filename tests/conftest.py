import pytest
from fastapi.testclient import TestClient

from inventario import Inventario
from modelos import (
    Notebook, Servidor, Vulnerabilidade,
    Setor, Severidade, StatusVulnerabilidade,
)
from persistencia import PersistenciaJSON


@pytest.fixture
def inventario_vazio(tmp_path):
    p = PersistenciaJSON(str(tmp_path / "test.json"))
    return Inventario(p)


@pytest.fixture
def servidor_exemplo():
    return Servidor(100001, "srv-01", "maria", Setor.DATACENTER)


@pytest.fixture
def notebook_exemplo():
    return Notebook(100002, "nb-01", "joao", Setor.ESCRITORIO)


@pytest.fixture
def vuln_exemplo():
    return Vulnerabilidade(
        "senha fraca", "autenticacao",
        Severidade.ALTA, StatusVulnerabilidade.ABERTA, cvss=7.5,
    )


@pytest.fixture
def client(inventario_vazio, monkeypatch):
    monkeypatch.setattr("api.inventario", inventario_vazio)
    from api import app
    return TestClient(app)
