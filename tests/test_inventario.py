import pytest

from inventario import Inventario
from modelos import Notebook, Servidor, Setor


def test_gerar_id_unico(inventario_vazio):
    for _ in range(20):
        novo = inventario_vazio.gerar_id()
        assert 100000 <= novo <= 999999
        inventario_vazio.adicionar(Servidor(novo, f"N{novo}", "y", Setor.DATACENTER))


def test_adicionar_e_obter(inventario_vazio, servidor_exemplo):
    inventario_vazio.adicionar(servidor_exemplo)
    assert inventario_vazio.obter(servidor_exemplo.id) is servidor_exemplo


def test_adicionar_nome_duplicado(inventario_vazio, servidor_exemplo):
    inventario_vazio.adicionar(servidor_exemplo)
    with pytest.raises(ValueError, match="existe"):
        inventario_vazio.adicionar(Notebook(999, "srv-01", "y", Setor.ESCRITORIO))


def test_remover(inventario_vazio, servidor_exemplo):
    inventario_vazio.adicionar(servidor_exemplo)
    assert inventario_vazio.remover(servidor_exemplo.id) is servidor_exemplo
    assert inventario_vazio.obter(servidor_exemplo.id) is None


def test_remover_inexistente(inventario_vazio):
    assert inventario_vazio.remover(999) is None


def test_buscar_por_nome(inventario_vazio):
    inventario_vazio.adicionar(Servidor(1, "srv-01", "y", Setor.DATACENTER))
    inventario_vazio.adicionar(Notebook(2, "nb-01", "y", Setor.ESCRITORIO))
    assert len(inventario_vazio.buscar_por_nome("srv")) == 1
    assert len(inventario_vazio.buscar_por_nome("01")) == 2
    assert len(inventario_vazio.buscar_por_nome("zzz")) == 0


def test_salvar_e_carregar(inventario_vazio):
    inventario_vazio.adicionar(Servidor(1, "srv-01", "y", Setor.DATACENTER))
    inventario_vazio.salvar()

    novo = Inventario(inventario_vazio.persistencia)
    novo.carregar()
    assert len(novo) == 1
    assert novo.obter(1).nome == "SRV-01"


def test_dependencia_valida(inventario_vazio):
    inventario_vazio.adicionar(Servidor(1, "a", "y", Setor.DATACENTER))
    ok, _ = inventario_vazio.dependencia_valida(1, 2)
    assert ok
    ok, msg = inventario_vazio.dependencia_valida(2, 1)
    assert not ok and "não existe" in msg
    ok, msg = inventario_vazio.dependencia_valida(1, 1)
    assert not ok and "si mesmo" in msg
