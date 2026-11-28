import numpy as np
import pytest

from modelos import (
    Notebook, Servidor, BancoDeDados,
    Vulnerabilidade, Setor, Severidade, StatusVulnerabilidade,
)
from risco import AnaliseRisco, RiscoSingular


def _vuln(cvss):
    return Vulnerabilidade("d", "c", Severidade.ALTA, StatusVulnerabilidade.ABERTA, cvss=cvss)


def _cenario_manual():
    srv = Servidor(1, "srv-01", "m", Setor.DATACENTER,
                   dependencias=[{"id": 2, "peso": 0.4}])
    srv.vulnerabilidades.extend([_vuln(8.0), _vuln(5.0)])

    db = BancoDeDados(2, "db-01", "j", Setor.SALA_SERVIDORES,
                      dependencias=[{"id": 3, "peso": 0.5}])
    db.vulnerabilidades.append(_vuln(5.0))

    nb = Notebook(3, "nb-01", "a", Setor.ESCRITORIO)

    return [srv, db, nb]


def test_risco_proprio_cenario_manual():
    ar = AnaliseRisco(_cenario_manual())
    b = ar.risco_proprio()
    assert b[0] == pytest.approx(19.5)
    assert b[1] == pytest.approx(9.0)
    assert b[2] == pytest.approx(0.0)


def test_matriz_incidencia_cenario_manual():
    ar = AnaliseRisco(_cenario_manual())
    M = ar.construir_M()
    assert M.shape == (3, 3)
    np.testing.assert_array_equal(M[0], [1, 1, 0])
    np.testing.assert_array_equal(M[1], [0, 0, 1])
    np.testing.assert_array_equal(M[2], [0, 0, 0])


def test_risco_efetivo_cenario_manual():
    ar = AnaliseRisco(_cenario_manual())
    resultado = ar.executar()

    eq = {e["id"]: e for e in resultado["equipamentos"]}
    assert eq[1]["risco_efetivo"] == pytest.approx(23.1)
    assert eq[2]["risco_efetivo"] == pytest.approx(9.0)
    assert eq[3]["risco_efetivo"] == pytest.approx(0.0)
    assert resultado["determinante"] == pytest.approx(1.0)


def test_verificar_invertibilidade_singular():
    ar = AnaliseRisco([Servidor(1, "x", "y", Setor.DATACENTER)])
    with pytest.raises(RiscoSingular, match="singular"):
        ar.verificar_invertibilidade(np.array([[0.0]]))


def test_verificar_invertibilidade_ok():
    ar = AnaliseRisco([Servidor(1, "x", "y", Setor.DATACENTER)])
    det, cond = ar.verificar_invertibilidade(np.eye(1))
    assert det == pytest.approx(1.0)
    assert cond == pytest.approx(1.0)
