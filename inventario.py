import random

from modelos import Equipamento
from risco import AnaliseRisco


class Inventario:

    def __init__(self, persistencia):
        self.persistencia = persistencia
        self.ativos = {}

    def carregar(self):
        dados = self.persistencia.carregar()

        # Retrocompat: aceita formato antigo (dict) e novo (array)
        if isinstance(dados, dict):
            lista = list(dados.values())
        elif isinstance(dados, list):
            lista = dados
        else:
            lista = []

        self.ativos = {}
        for item in lista:
            try:
                ativo = Equipamento.from_dict(item)
                self.ativos[ativo.id] = ativo
            except Exception:
                continue

    def salvar(self):
        # Requisito 2: array de objetos JSON
        dados = [ativo.to_dict() for ativo in self.ativos.values()]
        self.persistencia.salvar(dados)

    def gerar_id(self):
        while True:
            novo = random.randint(100000, 999999)
            if novo not in self.ativos:
                return novo

    def nome_existe(self, nome, ignorar_id=None):
        if not nome or not nome.strip():
            return False
        nome_normalizado = nome.strip().upper()
        for ativo in self.ativos.values():
            if ignorar_id is not None and ativo.id == ignorar_id:
                continue
            if ativo.nome == nome_normalizado:
                return True
        return False

    def dependencia_valida(self, dep_id, origem_id):
        if dep_id not in self.ativos:
            return False, f"Equipamento {dep_id} não existe."
        if dep_id == origem_id:
            return False, "Um equipamento não pode depender de si mesmo."
        return True, ""

    def adicionar(self, ativo):
        if self.nome_existe(ativo.nome):
            raise ValueError(f"Já existe um equipamento com o nome '{ativo.nome}'.")
        for dep in ativo.dependencias:
            ok, msg = self.dependencia_valida(dep["id"], ativo.id)
            if not ok:
                raise ValueError(msg)
        self.ativos[ativo.id] = ativo

    def obter(self, id_):
        return self.ativos.get(id_)

    def remover(self, id_):
        return self.ativos.pop(id_, None)

    def todos(self):
        return list(self.ativos.values())

    def buscar_por_nome(self, termo):
        termo_lower = termo.lower()
        return [a for a in self.ativos.values() if termo_lower in a.nome.lower()]

    def analisar_risco(self):
        return AnaliseRisco(self.todos()).executar()

    def __len__(self):
        return len(self.ativos)
