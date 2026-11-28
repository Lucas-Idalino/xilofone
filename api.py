import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from persistencia import PersistenciaJSON
from inventario import Inventario
from modelos import (
    Vulnerabilidade, Severidade, Setor, TipoAtivo,
    StatusVulnerabilidade, classe_por_tipo_codigo,
)
from risco import RiscoSingular


DB_PATH = os.environ.get("INVENTARIO_DB_PATH", "data/base_inventario.json")

persistencia = PersistenciaJSON(DB_PATH)
inventario = Inventario(persistencia)
inventario.carregar()


app = FastAPI(title="Inventário de Ativos - T2", version="1.2.0")


# ---------- schemas ----------
class DependenciaIn(BaseModel):
    id: int = Field(gt=0)
    peso: float = Field(ge=0.0, lt=1.0)


class EquipamentoIn(BaseModel):
    nome: str
    responsavel: str
    setor_codigo: int
    tipo_codigo: int
    dependencias: list[DependenciaIn] = []

    @field_validator("setor_codigo")
    @classmethod
    def validar_setor(cls, v):
        if Setor.por_codigo(v) is None:
            validos = ", ".join(f"{s.codigo}={s.rotulo}" for s in Setor)
            raise ValueError(f"Setor inválido: {v}. Válidos: {validos}")
        return v

    @field_validator("tipo_codigo")
    @classmethod
    def validar_tipo(cls, v):
        if classe_por_tipo_codigo(v) is None:
            validos = ", ".join(f"{t.codigo}={t.rotulo}" for t in TipoAtivo)
            raise ValueError(f"Tipo inválido: {v}. Válidos: {validos}")
        return v


class EquipamentoUpdate(BaseModel):
    nome: str | None = None
    responsavel: str | None = None
    setor_codigo: int | None = None
    dependencias: list[DependenciaIn] | None = None

    @field_validator("setor_codigo")
    @classmethod
    def validar_setor(cls, v):
        if v is None:
            return v
        if Setor.por_codigo(v) is None:
            validos = ", ".join(f"{s.codigo}={s.rotulo}" for s in Setor)
            raise ValueError(f"Setor inválido: {v}. Válidos: {validos}")
        return v


class VulnerabilidadeIn(BaseModel):
    descricao: str
    categoria: str
    severidade_codigo: int
    status_codigo: int
    cvss: float = Field(default=0.0, ge=0.0, le=10.0)

    @field_validator("severidade_codigo")
    @classmethod
    def validar_severidade(cls, v):
        if Severidade.por_codigo(v) is None:
            validos = ", ".join(f"{s.codigo}={s.rotulo}" for s in Severidade)
            raise ValueError(f"Severidade inválida: {v}. Válidos: {validos}")
        return v

    @field_validator("status_codigo")
    @classmethod
    def validar_status(cls, v):
        if StatusVulnerabilidade.por_codigo(v) is None:
            validos = ", ".join(f"{s.codigo}={s.rotulo}" for s in StatusVulnerabilidade)
            raise ValueError(f"Status inválido: {v}. Válidos: {validos}")
        return v


def _erro(e: Exception) -> HTTPException:
    msg = str(e)
    if "não encontrad" in msg.lower():
        return HTTPException(status_code=404, detail=msg)
    if "já existe" in msg.lower() or "duplicad" in msg.lower():
        return HTTPException(status_code=409, detail=msg)
    return HTTPException(status_code=422, detail=msg)


# ---------- health ----------
@app.get("/health")
def health():
    return {"status": "ok", "equipamentos": len(inventario)}


# ---------- CRUD ----------
@app.get("/ativos")
def listar():
    return [a.to_dict() for a in inventario.todos()]


@app.get("/ativos/{id_ativo}")
def obter(id_ativo: int):
    a = inventario.obter(id_ativo)
    if a is None:
        raise HTTPException(404, "Equipamento não encontrado")
    return a.to_dict()


@app.post("/ativos", status_code=201)
def criar(payload: EquipamentoIn):
    classe = classe_por_tipo_codigo(payload.tipo_codigo)
    setor = Setor.por_codigo(payload.setor_codigo)

    novo_id = inventario.gerar_id()
    try:
        ativo = classe(
            novo_id, payload.nome, payload.responsavel, setor,
            dependencias=[d.model_dump() for d in payload.dependencias],
        )
        inventario.adicionar(ativo)
    except ValueError as e:
        raise _erro(e)

    inventario.salvar()
    return ativo.to_dict()


@app.put("/ativos/{id_ativo}")
def atualizar(id_ativo: int, payload: EquipamentoUpdate):
    ativo = inventario.obter(id_ativo)
    if ativo is None:
        raise HTTPException(404, "Equipamento não encontrado")

    if payload.nome and inventario.nome_existe(payload.nome, ignorar_id=id_ativo):
        raise HTTPException(409, f"Já existe equipamento com nome '{payload.nome.upper()}'")

    try:
        if payload.nome:
            ativo.nome = payload.nome
        if payload.responsavel:
            ativo.responsavel = payload.responsavel
        if payload.setor_codigo is not None:
            ativo.localizacao = Setor.por_codigo(payload.setor_codigo)
        if payload.dependencias is not None:
            ativo.dependencias = [d.model_dump() for d in payload.dependencias]
    except ValueError as e:
        raise _erro(e)

    inventario.salvar()
    return ativo.to_dict()


@app.delete("/ativos/{id_ativo}", status_code=204)
def remover(id_ativo: int):
    if inventario.remover(id_ativo) is None:
        raise HTTPException(404, "Equipamento não encontrado")
    inventario.salvar()


# ---------- vulnerabilidades ----------
@app.get("/ativos/{id_ativo}/vulnerabilidades")
def listar_vulns(id_ativo: int):
    ativo = inventario.obter(id_ativo)
    if ativo is None:
        raise HTTPException(404, "Equipamento não encontrado")
    return [v.to_dict() for v in ativo.vulnerabilidades]


@app.post("/ativos/{id_ativo}/vulnerabilidades", status_code=201)
def adicionar_vuln(id_ativo: int, payload: VulnerabilidadeIn):
    ativo = inventario.obter(id_ativo)
    if ativo is None:
        raise HTTPException(404, "Equipamento não encontrado")

    sev = Severidade.por_codigo(payload.severidade_codigo)
    status = StatusVulnerabilidade.por_codigo(payload.status_codigo)

    try:
        vuln = Vulnerabilidade(
            payload.descricao, payload.categoria, sev, status,
            cvss=payload.cvss,
        )
    except ValueError as e:
        raise _erro(e)

    ativo.vulnerabilidades.append(vuln)
    inventario.salvar()
    return vuln.to_dict()


# ---------- risco ----------
@app.get("/risco")
def risco():
    if len(inventario) == 0:
        return {"n_equipamentos": 0, "n_vulnerabilidades": 0,
                "determinante": 1.0, "numero_condicao": 1.0,
                "equipamentos": []}
    try:
        return inventario.analisar_risco()
    except RiscoSingular as e:
        raise HTTPException(422, str(e))