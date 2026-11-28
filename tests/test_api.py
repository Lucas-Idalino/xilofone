import pytest


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_criar_ativo(client):
    r = client.post("/ativos", json={
        "nome": "srv-01", "responsavel": "maria",
        "setor_codigo": 1, "tipo_codigo": 2, "dependencias": [],
    })
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["nome"] == "SRV-01"
    assert corpo["localizacao"] == "Datacenter"


def test_criar_ativo_setor_invalido(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 99, "tipo_codigo": 2, "dependencias": [],
    })
    assert r.status_code == 422


def test_criar_ativo_tipo_invalido(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 1, "tipo_codigo": 99, "dependencias": [],
    })
    assert r.status_code == 422


def test_criar_ativo_nome_duplicado(client):
    payload = {"nome": "x", "responsavel": "y",
               "setor_codigo": 1, "tipo_codigo": 2, "dependencias": []}
    client.post("/ativos", json=payload)
    r = client.post("/ativos", json=payload)
    assert r.status_code == 409


def test_obter_ativo_inexistente(client):
    assert client.get("/ativos/999999").status_code == 404


def test_atualizar_ativo(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 1, "tipo_codigo": 2, "dependencias": [],
    })
    id_ativo = r.json()["id"]
    r2 = client.put(f"/ativos/{id_ativo}", json={"responsavel": "joao"})
    assert r2.status_code == 200
    assert r2.json()["responsavel"] == "joao"


def test_remover_ativo(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 1, "tipo_codigo": 2, "dependencias": [],
    })
    id_ativo = r.json()["id"]
    assert client.delete(f"/ativos/{id_ativo}").status_code == 204
    assert client.get(f"/ativos/{id_ativo}").status_code == 404


def test_adicionar_vulnerabilidade(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 1, "tipo_codigo": 2, "dependencias": [],
    })
    id_ativo = r.json()["id"]
    r2 = client.post(f"/ativos/{id_ativo}/vulnerabilidades", json={
        "descricao": "d", "categoria": "c",
        "severidade_codigo": 3, "status_codigo": 1, "cvss": 7.5,
    })
    assert r2.status_code == 201
    assert r2.json()["status"] == "Aberta"
    assert r2.json()["cvss"] == 7.5


def test_adicionar_vuln_status_invalido(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 1, "tipo_codigo": 2, "dependencias": [],
    })
    id_ativo = r.json()["id"]
    r2 = client.post(f"/ativos/{id_ativo}/vulnerabilidades", json={
        "descricao": "d", "categoria": "c",
        "severidade_codigo": 3, "status_codigo": 99, "cvss": 7.5,
    })
    assert r2.status_code == 422


def test_risco_vazio(client):
    r = client.get("/risco")
    assert r.status_code == 200
    assert r.json()["n_equipamentos"] == 0


def test_risco_com_ativo(client):
    r = client.post("/ativos", json={
        "nome": "x", "responsavel": "y",
        "setor_codigo": 1, "tipo_codigo": 2, "dependencias": [],
    })
    id_ativo = r.json()["id"]
    client.post(f"/ativos/{id_ativo}/vulnerabilidades", json={
        "descricao": "d", "categoria": "c",
        "severidade_codigo": 3, "status_codigo": 1, "cvss": 7.5,
    })
    r = client.get("/risco")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["n_equipamentos"] == 1
    assert corpo["n_vulnerabilidades"] == 1
    assert corpo["equipamentos"][0]["risco_proprio"] == pytest.approx(7.5 * 1.5)
    assert corpo["equipamentos"][0]["risco_efetivo"] == pytest.approx(7.5 * 1.5)
