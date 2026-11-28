from persistencia import PersistenciaJSON


def test_arquivo_inexistente_retorna_lista_vazia(tmp_path):
    p = PersistenciaJSON(str(tmp_path / "nao_existe.json"))
    assert p.carregar() == []


def test_salvar_e_carregar(tmp_path):
    p = PersistenciaJSON(str(tmp_path / "dados.json"))
    p.salvar([{"id": 1}, {"id": 2}])
    assert p.carregar() == [{"id": 1}, {"id": 2}]


def test_arquivo_corrompido_retorna_lista_vazia(tmp_path):
    caminho = tmp_path / "corrompido.json"
    caminho.write_text("{json invalido", encoding="utf-8")
    assert PersistenciaJSON(str(caminho)).carregar() == []


def test_salvar_cria_diretorio(tmp_path):
    caminho = tmp_path / "a" / "b" / "c.json"
    PersistenciaJSON(str(caminho)).salvar([{"id": 1}])
    assert caminho.exists()
