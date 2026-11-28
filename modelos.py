from abc import ABC
from enum import Enum


class _EnumCodigo(Enum):
    def __init__(self, codigo, rotulo):
        self.codigo = codigo
        self.rotulo = rotulo

    @classmethod
    def por_codigo(cls, codigo):
        for item in cls:
            if item.codigo == codigo:
                return item
        return None

    @classmethod
    def por_rotulo(cls, rotulo):
        for item in cls:
            if item.rotulo == rotulo:
                return item
            if item.name.replace("_", " ").title() == rotulo:
                return item
        return None


class TipoAtivo(_EnumCodigo):
    NOTEBOOK = 1, "Notebook"
    SERVIDOR = 2, "Servidor"
    ROTEADOR = 3, "Roteador"
    SOFTWARE_LICENCIADO = 4, "Software Licenciado"
    APLICACAO_WEB = 5, "Aplicação Web"
    BANCO_DE_DADOS = 6, "Banco de Dados"
    IMPRESSORA_DE_REDE = 7, "Impressora de Rede"
    ESTACAO_TRABALHO = 8, "Estação de Trabalho"


class Severidade(_EnumCodigo):
    BAIXA = 1, "Baixa"
    MEDIA = 2, "Média"
    ALTA = 3, "Alta"
    CRITICA = 4, "Crítica"


class Setor(_EnumCodigo):
    DATACENTER = 1, "Datacenter"
    SALA_SERVIDORES = 2, "Sala de Servidores"
    ESCRITORIO = 3, "Escritório"
    RECEPCAO = 4, "Recepção"
    SALA_REUNIOES = 5, "Sala de Reuniões"
    ALMOXARIFADO = 6, "Almoxarifado"
    SALA_TECNICA = 7, "Sala Técnica"
    REMOTO = 8, "Remoto/Home Office"


class StatusVulnerabilidade(_EnumCodigo):
    ABERTA = 1, "Aberta"
    EM_ANALISE = 2, "Em Análise"
    EM_CORRECAO = 3, "Em Correção"
    CORRIGIDA = 4, "Corrigida"
    ACEITA = 5, "Aceita (Risco Aceito)"
    FALSO_POSITIVO = 6, "Falso Positivo"


def _texto_obrigatorio(valor, campo):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} não pode ser vazio.")
    return valor.strip()


class Vulnerabilidade:

    def __init__(self, descricao, categoria, severidade, status, cvss=0.0):
        self.descricao = descricao
        self.categoria = categoria
        self.severidade = severidade
        self.status = status
        self.cvss = cvss

    @property
    def descricao(self):
        return self._descricao

    @descricao.setter
    def descricao(self, valor):
        self._descricao = _texto_obrigatorio(valor, "Descrição")

    @property
    def categoria(self):
        return self._categoria

    @categoria.setter
    def categoria(self, valor):
        self._categoria = _texto_obrigatorio(valor, "Categoria")

    @property
    def severidade(self):
        return self._severidade

    @severidade.setter
    def severidade(self, valor):
        if isinstance(valor, Severidade):
            self._severidade = valor
            return
        if isinstance(valor, str) and valor.strip():
            sev = Severidade.por_rotulo(valor.strip())
            if sev is not None:
                self._severidade = sev
                return
            raise ValueError(f"Severidade inválida: {valor!r}")
        raise ValueError("Severidade inválida.")

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, valor):
        if isinstance(valor, StatusVulnerabilidade):
            self._status = valor
            return
        if isinstance(valor, str) and valor.strip():
            limpo = valor.strip()
            st = (
                StatusVulnerabilidade.por_rotulo(limpo)
                or StatusVulnerabilidade.por_rotulo(limpo.title())
            )
            if st is not None:
                self._status = st
                return
            raise ValueError(
                f"Status inválido: {valor!r}. "
                f"Válidos: {', '.join(s.rotulo for s in StatusVulnerabilidade)}"
            )
        raise ValueError("Status inválido.")

    @property
    def cvss(self):
        return self._cvss

    @cvss.setter
    def cvss(self, valor):
        try:
            v = float(valor)
        except (TypeError, ValueError):
            raise ValueError("CVSS deve ser numérico (ex: 7.5).")
        if not (0.0 <= v <= 10.0):
            raise ValueError("CVSS deve estar entre 0.0 e 10.0.")
        self._cvss = v

    @property
    def severidade_rotulo(self):
        if isinstance(self.severidade, Severidade):
            return self.severidade.rotulo
        return str(self.severidade)

    @property
    def status_rotulo(self):
        if isinstance(self.status, StatusVulnerabilidade):
            return self.status.rotulo
        return str(self.status)

    def to_dict(self):
        return {
            "descricao": self.descricao,
            "categoria": self.categoria,
            "severidade": self.severidade_rotulo,
            "severidade_codigo": (
                self.severidade.codigo if isinstance(self.severidade, Severidade) else None
            ),
            "status": self.status_rotulo,
            "status_codigo": (
                self.status.codigo if isinstance(self.status, StatusVulnerabilidade) else None
            ),
            "cvss": self.cvss,
        }

    @classmethod
    def from_dict(cls, dados):
        severidade_raw = dados.get("severidade", "")
        sev_codigo = dados.get("severidade_codigo")
        if sev_codigo is not None:
            severidade = Severidade.por_codigo(int(sev_codigo))
        else:
            severidade = Severidade.por_rotulo(severidade_raw)
        if severidade is None:
            severidade = Severidade.BAIXA

        status_raw = dados.get("status", "")
        st_codigo = dados.get("status_codigo")
        if st_codigo is not None:
            status = StatusVulnerabilidade.por_codigo(int(st_codigo))
        else:
            status = (
                StatusVulnerabilidade.por_rotulo(status_raw)
                or StatusVulnerabilidade.por_rotulo(str(status_raw).title())
            )
        if status is None:
            status = StatusVulnerabilidade.ABERTA

        return cls(
            descricao=dados["descricao"],
            categoria=dados["categoria"],
            severidade=severidade,
            status=status,
            cvss=dados.get("cvss", 0.0),
        )


class Equipamento(ABC):
    TIPO_CODIGO: int = 0
    TIPO_ROTULO: str = "Equipamento"
    FATOR_EXPOSICAO: float = 1.0

    def __init__(self, id, nome, responsavel, localizacao, vulnerabilidades=None, dependencias=None):
        if not isinstance(id, int) or id <= 0:
            raise ValueError("ID deve ser um inteiro positivo.")

        self._id = id
        self.nome = nome
        self.responsavel = responsavel
        self.localizacao = localizacao
        self.vulnerabilidades = vulnerabilidades if vulnerabilidades is not None else []
        self.dependencias = dependencias if dependencias is not None else []

    @property
    def id(self):
        return self._id

    @property
    def nome(self):
        return self._nome

    @nome.setter
    def nome(self, valor):
        self._nome = _texto_obrigatorio(valor, "Nome/Hostname").upper()

    @property
    def responsavel(self):
        return self._responsavel

    @responsavel.setter
    def responsavel(self, valor):
        self._responsavel = _texto_obrigatorio(valor, "Responsável")

    @property
    def localizacao(self):
        return self._localizacao

    @localizacao.setter
    def localizacao(self, valor):
        if isinstance(valor, Setor):
            self._localizacao = valor
            return
        if isinstance(valor, str):
            setor = Setor.por_rotulo(valor.strip())
            if setor is not None:
                self._localizacao = setor
                return
            raise ValueError(
                f"Setor inválido: '{valor}'. "
                f"Válidos: {', '.join(s.rotulo for s in Setor)}"
            )
        raise ValueError("Setor inválido (esperado Setor ou string).")

    @property
    def localizacao_rotulo(self):
        if isinstance(self.localizacao, Setor):
            return self.localizacao.rotulo
        return str(self.localizacao)

    @property
    def dependencias(self):
        return self._dependencias

    @dependencias.setter
    def dependencias(self, valor):
        if valor is None:
            self._dependencias = []
            return
        if not isinstance(valor, list):
            raise ValueError("Dependências devem ser uma lista.")
        normalizadas = []
        for item in valor:
            if isinstance(item, dict):
                dep_id = int(item.get("id", 0))
                peso = float(item.get("peso", 0.0))
            else:
                dep_id = int(item)
                peso = 0.0
            if dep_id <= 0:
                raise ValueError("ID de dependência deve ser positivo.")
            if dep_id == self._id:
                raise ValueError("Um equipamento não pode depender de si mesmo.")
            if not (0.0 <= peso < 1.0):
                raise ValueError("Peso de dependência deve estar em [0, 1).")
            normalizadas.append({"id": dep_id, "peso": peso})
        if sum(d["peso"] for d in normalizadas) >= 1.0:
            raise ValueError(
                "A soma dos pesos das dependências deve ser menor que 1 "
                "(garante diagonal dominância e invertibilidade de I - A)."
            )
        self._dependencias = normalizadas

    @property
    def tipo_codigo(self):
        return self.TIPO_CODIGO

    @property
    def tipo_rotulo(self):
        return self.TIPO_ROTULO

    @property
    def fator_exposicao(self):
        return self.FATOR_EXPOSICAO

    @property
    def risco_proprio_bruto(self):
        return sum(float(v.cvss) for v in self.vulnerabilidades)

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "responsavel": self.responsavel,
            "localizacao": self.localizacao_rotulo,
            "setor_codigo": (
                self.localizacao.codigo if isinstance(self.localizacao, Setor) else None
            ),
            "tipo": self.tipo_rotulo,
            "tipo_codigo": self.tipo_codigo,
            "fator_exposicao": self.fator_exposicao,
            "dependencias": list(self.dependencias),
            "vulnerabilidades": [v.to_dict() for v in self.vulnerabilidades],
        }

    @classmethod
    def from_dict(cls, dados):
        if cls is Equipamento:
            classe = _CLASSE_POR_ROTULO.get(dados.get("tipo", ""))
            if classe is None:
                classe = _CLASSE_POR_CODIGO.get(int(dados.get("tipo_codigo", 0)))
            if classe is None:
                raise ValueError(f"Tipo desconhecido: {dados.get('tipo')!r}")
            return classe._from_dict_impl(dados)
        return cls._from_dict_impl(dados)

    @classmethod
    def _from_dict_impl(cls, dados):
        localizacao_raw = dados.get("localizacao", "")
        setor = None
        codigo = dados.get("setor_codigo")
        if codigo is not None:
            setor = Setor.por_codigo(int(codigo))
        if setor is None:
            setor = Setor.por_rotulo(localizacao_raw)
        if setor is None:
            raise ValueError(
                f"Setor desconhecido no JSON: {localizacao_raw!r}. "
                f"Válidos: {', '.join(s.rotulo for s in Setor)}"
            )

        vulns = [Vulnerabilidade.from_dict(v) for v in dados.get("vulnerabilidades", [])]
        return cls(
            id=int(dados["id"]),
            nome=dados["nome"],
            responsavel=dados["responsavel"],
            localizacao=setor,
            vulnerabilidades=vulns,
            dependencias=dados.get("dependencias", []),
        )


class Notebook(Equipamento):
    TIPO_CODIGO = 1
    TIPO_ROTULO = "Notebook"
    FATOR_EXPOSICAO = 0.8


class Servidor(Equipamento):
    TIPO_CODIGO = 2
    TIPO_ROTULO = "Servidor"
    FATOR_EXPOSICAO = 1.5


class Roteador(Equipamento):
    TIPO_CODIGO = 3
    TIPO_ROTULO = "Roteador"
    FATOR_EXPOSICAO = 1.3


class SoftwareLicenciado(Equipamento):
    TIPO_CODIGO = 4
    TIPO_ROTULO = "Software Licenciado"
    FATOR_EXPOSICAO = 0.7


class AplicacaoWeb(Equipamento):
    TIPO_CODIGO = 5
    TIPO_ROTULO = "Aplicação Web"
    FATOR_EXPOSICAO = 1.4


class BancoDeDados(Equipamento):
    TIPO_CODIGO = 6
    TIPO_ROTULO = "Banco de Dados"
    FATOR_EXPOSICAO = 1.8


class ImpressoraDeRede(Equipamento):
    TIPO_CODIGO = 7
    TIPO_ROTULO = "Impressora de Rede"
    FATOR_EXPOSICAO = 0.5


class EstacaoTrabalho(Equipamento):
    TIPO_CODIGO = 8
    TIPO_ROTULO = "Estação de Trabalho"
    FATOR_EXPOSICAO = 0.9


_CLASSE_POR_ROTULO = {
    "Notebook": Notebook,
    "Servidor": Servidor,
    "Roteador": Roteador,
    "Software Licenciado": SoftwareLicenciado,
    "Aplicação Web": AplicacaoWeb,
    "Banco de Dados": BancoDeDados,
    "Impressora de Rede": ImpressoraDeRede,
    "Estação de Trabalho": EstacaoTrabalho,
}

_CLASSE_POR_CODIGO = {
    1: Notebook, 2: Servidor, 3: Roteador, 4: SoftwareLicenciado,
    5: AplicacaoWeb, 6: BancoDeDados, 7: ImpressoraDeRede, 8: EstacaoTrabalho,
}


def classe_por_tipo_codigo(codigo: int):
    return _CLASSE_POR_CODIGO.get(codigo)


Ativo = Equipamento