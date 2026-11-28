import pytest

from modelos import (
    Notebook, Servidor, Roteador, BancoDeDados,
    Vulnerabilidade, TipoAtivo, Severidade, Setor,
    StatusVulnerabilidade, Equipamento, classe_por_tipo_codigo,
)


class TestEnums:
    def test_tipo_ativo_por_codigo(self):
        assert TipoAtivo.por_codigo(2) is TipoAtivo.SERVIDOR
        assert TipoAtivo.por_codigo(99) is None

    def test_tipo_ativo_por_rotulo(self):
        assert TipoAtivo.por_rotulo("Servidor") is TipoAtivo.SERVIDOR

    def test_severidade(self):
        assert Severidade.por_codigo(4) is Severidade.CRITICA
        assert Severidade.por_rotulo("Média") is Severidade.MEDIA

    def test_setor(self):
        assert Setor.por_codigo(1) is Setor.DATACENTER
        assert Setor.por_rotulo("Escritório") is Setor.ESCRITORIO

    def test_status(self):
        assert StatusVulnerabilidade.por_codigo(1) is StatusVulnerabilidade.ABERTA
        assert StatusVulnerabilidade.por_rotulo("Corrigida") is StatusVulnerabilidade.CORRIGIDA


class TestVulnerabilidade:
    def test_criacao_valida(self):
        v = Vulnerabilidade("desc", "cat", Severidade.ALTA, StatusVulnerabilidade.ABERTA, cvss=7.5)
        assert v.cvss == 7.5
        assert v.status is StatusVulnerabilidade.ABERTA

    def test_descricao_vazia(self):
        with pytest.raises(ValueError, match="Descrição"):
            Vulnerabilidade("", "cat", Severidade.ALTA, StatusVulnerabilidade.ABERTA)

    @pytest.mark.parametrize("cvss", [-0.1, 10.1, "abc", None])
    def test_cvss_invalido(self, cvss):
        with pytest.raises(ValueError, match="CVSS"):
            Vulnerabilidade("d", "c", Severidade.ALTA, StatusVulnerabilidade.ABERTA, cvss=cvss)

    def test_status_string_invalida(self):
        with pytest.raises(ValueError, match="Status"):
            Vulnerabilidade("d", "c", Severidade.ALTA, "status random")

    def test_roundtrip(self):
        orig = Vulnerabilidade("d", "c", Severidade.ALTA, StatusVulnerabilidade.CORRIGIDA, cvss=8.0)
        novo = Vulnerabilidade.from_dict(orig.to_dict())
        assert novo.status is StatusVulnerabilidade.CORRIGIDA
        assert novo.cvss == pytest.approx(8.0)


class TestEquipamento:
    def test_nome_uppercase(self):
        assert Servidor(1, "srv-db", "m", Setor.DATACENTER).nome == "SRV-DB"

    def test_id_invalido(self):
        with pytest.raises(ValueError, match="ID"):
            Servidor(0, "x", "y", Setor.DATACENTER)

    def test_setor_enum(self):
        assert Servidor(1, "x", "y", Setor.DATACENTER).localizacao is Setor.DATACENTER

    def test_setor_invalido(self):
        with pytest.raises(ValueError, match="Setor"):
            Servidor(1, "x", "y", "Setor Inexistente")

    def test_dependencia_de_si_mesmo(self):
        with pytest.raises(ValueError, match="si mesmo"):
            Servidor(1, "x", "y", Setor.DATACENTER, dependencias=[{"id": 1, "peso": 0.3}])

    def test_soma_pesos_maior_igual_1(self):
        with pytest.raises(ValueError, match="menor que 1"):
            Servidor(1, "x", "y", Setor.DATACENTER,
                     dependencias=[{"id": 2, "peso": 0.6}, {"id": 3, "peso": 0.5}])

    def test_roundtrip_preserva_subclasse(self):
        eq = BancoDeDados(1, "db", "m", Setor.SALA_SERVIDORES,
                          dependencias=[{"id": 2, "peso": 0.3}])
        eq.vulnerabilidades.append(
            Vulnerabilidade("d", "c", Severidade.ALTA, StatusVulnerabilidade.ABERTA, cvss=9.0)
        )
        restaurado = Equipamento.from_dict(eq.to_dict())
        assert isinstance(restaurado, BancoDeDados)
        assert restaurado.localizacao is Setor.SALA_SERVIDORES


class TestSubclasses:
    @pytest.mark.parametrize("codigo,classe,fator", [
        (1, Notebook, 0.8),
        (2, Servidor, 1.5),
        (3, Roteador, 1.3),
        (6, BancoDeDados, 1.8),
    ])
    def test_fator_exposicao(self, codigo, classe, fator):
        assert classe_por_tipo_codigo(codigo) is classe
        assert classe(1, "x", "y", Setor.DATACENTER).fator_exposicao == pytest.approx(fator)
