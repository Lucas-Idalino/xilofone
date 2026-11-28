# Trabalho 2 — Inventário de Ativos

**Aluno:** Lucas da Silva Idalino — `12621CBS210`

---

## Subir o container

```bash
mkdir -p data
echo '[]' > data/base_inventario.json
docker compose up --build -d
sleep 5
docker compose ps
```

Esperado: container `api` com status **`Up (healthy)`**.

## Acessar no navegador

```bash
# Swagger UI (interface interativa)
xdg-open http://localhost:2210/docs

# Health check
curl http://localhost:2210/health
```

## Criar equipamento (curl)

```bash
curl -X POST http://localhost:2210/ativos \
  -H "Content-Type: application/json" \
  -d '{
    "nome": "srv-01",
    "responsavel": "Maria",
    "setor_codigo": 1,
    "tipo_codigo": 2,
    "dependencias": []
  }'
```

Anote o `id` retornado (ex: `170958`).

## Adicionar vulnerabilidade (curl)

```bash
# Substitua 170958 pelo ID retornado acima
curl -X POST http://localhost:2210/ativos/170958/vulnerabilidades \
  -H "Content-Type: application/json" \
  -d '{
    "descricao": "Senha em texto plano",
    "categoria": "autenticacao",
    "severidade_codigo": 4,
    "status_codigo": 1,
    "cvss": 9.8
  }'
```

## Calcular risco (curl)

```bash
curl http://localhost:2210/risco | python3 -m json.tool
```

Esperado para o `SRV-01` (Servidor, fator 1.5, vuln CVSS 9.8):

```json
{
  "determinante": 1.0,
  "numero_condicao": 1.0,
  "equipamentos": [
    {
      "nome": "SRV-01",
      "tipo": "Servidor",
      "fator_exposicao": 1.5,
      "risco_proprio": 14.7,
      "risco_efetivo": 14.7
    }
  ]
}
```

**Risco próprio = 9.8 × 1.5 = 14.7**. Sem dependências, risco efetivo = risco próprio.

## Listar equipamentos

```bash
curl http://localhost:2210/ativos | python3 -m json.tool
```

## Ver o JSON persistido

```bash
cat data/base_inventario.json | python3 -m json.tool
```

## Rodar testes

```bash
source .venv/bin/activate
python -m pytest
```

Esperado: `53 passed`.

## Derrubar o container

```bash
docker compose down
```

## Tabelas de referência

**Setores:**

| Código | Setor |
|---|---|
| 1 | Datacenter |
| 2 | Sala de Servidores |
| 3 | Escritório |
| 4 | Recepção |
| 5 | Sala de Reuniões |
| 6 | Almoxarifado |
| 7 | Sala Técnica |
| 8 | Remoto/Home Office |

**Tipos de equipamento:**

| Código | Tipo | Fator |
|---|---|---|
| 1 | Notebook | 0.8 |
| 2 | Servidor | 1.5 |
| 3 | Roteador | 1.3 |
| 4 | Software Licenciado | 0.7 |
| 5 | Aplicação Web | 1.4 |
| 6 | Banco de Dados | 1.8 |
| 7 | Impressora de Rede | 0.5 |
| 8 | Estação de Trabalho | 0.9 |

**Severidade:**

| Código | Severidade |
|---|---|
| 1 | Baixa |
| 2 | Média |
| 3 | Alta |
| 4 | Crítica |

**Status:**

| Código | Status |
|---|---|
| 1 | Aberta |
| 2 | Em Análise |
| 3 | Em Correção |
| 4 | Corrigida |
| 5 | Aceita |
| 6 | Falso Positivo |
