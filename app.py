from modelos import (
    Equipamento, Vulnerabilidade, TipoAtivo, Severidade, Setor,
    StatusVulnerabilidade, classe_por_tipo_codigo,
)
from risco import RiscoSingular


def escolher_opcao_enum(enum_cls, titulo, mensagem, valor_atual=None):
    print(f"\n{titulo}:")
    for item in enum_cls:
        print(f"[{item.codigo}] {item.rotulo}")

    if valor_atual is not None:
        atual_rotulo = valor_atual.rotulo if isinstance(valor_atual, enum_cls) else str(valor_atual)
        entrada = input(f"{mensagem} [{atual_rotulo}] (ENTER para manter): ").strip()
        if not entrada:
            return True, valor_atual
    else:
        entrada = input(f"{mensagem}: ").strip()

    if not entrada.isdigit():
        print("[!] Erro: Digite um número inteiro!")
        return False, None

    item = enum_cls.por_codigo(int(entrada))
    if item is None:
        print("[!] Erro: Opção inválida!")
        return False, None
    return True, item


class AppInventario:

    def __init__(self, inventario):
        self.inventario = inventario

    def executar(self):
        self.inventario.carregar()
        while True:
            self._exibir_menu()
            opcao = input("Escolha a opção desejada: ").strip()
            if opcao == "0":
                print("\nEncerrando sistema. Até logo!")
                break
            handler = self._handlers().get(opcao)
            if handler:
                handler()
            else:
                print("[-] Erro: Opção inválida. Digite um número do menu.")

    def _exibir_menu(self):
        print("\n" + "-" * 55)
        print("   INVENTÁRIO DE CIBERSEGURANÇA E ATIVOS (T2)   ")
        print("-" * 55)
        print("[ 1 ] Cadastrar Equipamento")
        print("[ 2 ] Consultar/Listar Equipamentos")
        print("[ 3 ] Atualizar Dados de Equipamento")
        print("[ 4 ] Remover Equipamento")
        print("[ 5 ] Gerenciar Vulnerabilidades")
        print("[ 6 ] Calcular Risco (Próprio e Efetivo)")
        print("[ 0 ] Sair")
        print("-" * 55)

    def _handlers(self):
        return {
            "1": self.cadastrar_ativo,
            "2": self.consultar_ativos,
            "3": self.atualizar_ativo,
            "4": self.remover_ativo,
            "5": self.gerenciar_vulnerabilidades,
            "6": self.calcular_risco,
        }

    def _perguntar_dependencias(self, ignorar_id=None):
        if len(self.inventario) == 0:
            return []

        print("\nEquipamentos disponíveis para dependência:")
        for ativo in self.inventario.todos():
            if ignorar_id is not None and ativo.id == ignorar_id:
                continue
            print(f"  ID {ativo.id} | {ativo.nome}")

        deps = []
        print("Digite os pares ID:PESO um por linha (ENTER para encerrar). PESO em [0,1).")
        while True:
            linha = input("  > ").strip()
            if not linha:
                break
            if ":" not in linha:
                print("  [!] Formato: ID:PESO, ex: 123456:0.3")
                continue
            try:
                id_str, peso_str = linha.split(":", 1)
                dep_id = int(id_str.strip())
                peso = float(peso_str.strip())
            except ValueError:
                print("  [!] Valores inválidos.")
                continue
            ok, msg = self.inventario.dependencia_valida(dep_id, ignorar_id or 0)
            if not ok:
                print(f"  [!] {msg}")
                continue
            if not (0.0 <= peso < 1.0):
                print("  [!] Peso deve estar em [0, 1).")
                continue
            deps.append({"id": dep_id, "peso": peso})

        if sum(d["peso"] for d in deps) >= 1.0:
            print("[!] Soma dos pesos >= 1. Dependências descartadas (regra do modelo).")
            return []
        return deps

    def cadastrar_ativo(self):
        print("\n--- CADASTRAR NOVO EQUIPAMENTO ---")
        id_ativo = self.inventario.gerar_id()
        print(f"[*] ID gerado automaticamente: {id_ativo}")

        nome = input("Nome ou Hostname: ").strip()
        responsavel = input("Responsável: ").strip()

        if not nome or not responsavel:
            print("[!] Erro: Nome e responsável são obrigatórios!")
            return

        ok, setor = escolher_opcao_enum(Setor, "Setores disponíveis", "Código do setor")
        if not ok:
            return

        ok, tipo = escolher_opcao_enum(TipoAtivo, "Tipos disponíveis", "Código do tipo")
        if not ok:
            return

        dependencias = self._perguntar_dependencias(ignorar_id=id_ativo)

        classe = classe_por_tipo_codigo(tipo.codigo)
        try:
            ativo = classe(id_ativo, nome, responsavel, setor,
                           dependencias=dependencias)
            self.inventario.adicionar(ativo)
        except ValueError as e:
            print(f"[!] Erro: {e}")
            return

        self.inventario.salvar()
        print(f"[+] Equipamento '{ativo.nome}' cadastrado com sucesso!")

    def consultar_ativos(self):
        print("\n--- CONSULTAR EQUIPAMENTO ---")
        if len(self.inventario) == 0:
            print("[i] Nenhum equipamento cadastrado.")
            return

        print("Dica: ENTER em branco para listar todos.")
        termo = input("Digite o ID ou Nome/Hostname: ").strip()

        if not termo:
            encontrados = self.inventario.todos()
        elif termo.isdigit() and self.inventario.obter(int(termo)):
            encontrados = [self.inventario.obter(int(termo))]
        else:
            encontrados = self.inventario.buscar_por_nome(termo)

        if not encontrados:
            print("[-] Nenhum equipamento encontrado.")
            return

        for ativo in encontrados:
            self._imprimir_ativo(ativo)

    @staticmethod
    def _imprimir_ativo(ativo):
        print("-" * 55)
        print(f"ID: {ativo.id}")
        print(f"Nome/Hostname: {ativo.nome}")
        print(f"Tipo: {ativo.tipo_rotulo} (fator exposição: {ativo.fator_exposicao})")
        print(f"Responsável: {ativo.responsavel}")
        print(f"Setor: {ativo.localizacao_rotulo}")
        if ativo.dependencias:
            deps = ", ".join(f"{d['id']} (peso {d['peso']})" for d in ativo.dependencias)
            print(f"Dependências: {deps}")
        else:
            print("Dependências: (nenhuma)")
        print(f"Vulnerabilidades: {len(ativo.vulnerabilidades)}")
        print("-" * 55)

    def atualizar_ativo(self):
        print("\n--- ATUALIZAR EQUIPAMENTO ---")
        id_input = input("ID do equipamento: ").strip()
        if not id_input.isdigit():
            print("[!] Digite um ID numérico.")
            return

        ativo = self.inventario.obter(int(id_input))
        if ativo is None:
            print("[!] Equipamento não encontrado.")
            return

        print(f"[*] Editando: {ativo.nome}")
        print("Dica: ENTER mantém o valor atual.")

        novo_responsavel = input(f"Novo Responsável [{ativo.responsavel}]: ").strip()

        ok, novo_setor = escolher_opcao_enum(
            Setor, "Setores disponíveis", "Novo setor",
            valor_atual=ativo.localizacao,
        )
        if not ok:
            return

        novo_nome = input(f"Novo Hostname [{ativo.nome}]: ").strip()

        if novo_nome and self.inventario.nome_existe(novo_nome, ignorar_id=ativo.id):
            print(f"[!] Já existe equipamento com nome '{novo_nome.upper()}'.")
            return

        if input("Editar dependências? (s/N): ").strip().lower() == "s":
            deps = self._perguntar_dependencias(ignorar_id=ativo.id)
            ativo.dependencias = deps

        try:
            if novo_responsavel:
                ativo.responsavel = novo_responsavel
            if isinstance(novo_setor, Setor):
                ativo.localizacao = novo_setor
            if novo_nome:
                ativo.nome = novo_nome
        except ValueError as e:
            print(f"[!] Erro: {e}")
            return

        self.inventario.salvar()
        print("[+] Equipamento atualizado!")

    def remover_ativo(self):
        print("\n--- REMOVER EQUIPAMENTO ---")
        id_input = input("ID do equipamento: ").strip()
        if not id_input.isdigit():
            print("[!] Digite um ID numérico.")
            return

        removido = self.inventario.remover(int(id_input))
        if removido is None:
            print("[-] Equipamento não encontrado.")
            return

        self.inventario.salvar()
        print(f"[+] '{removido.nome}' removido (com {len(removido.vulnerabilidades)} vulns).")

    def gerenciar_vulnerabilidades(self):
        print("\n--- VULNERABILIDADES ---")
        id_input = input("ID do equipamento: ").strip()
        if not id_input.isdigit():
            print("[!] Digite um ID numérico.")
            return

        ativo = self.inventario.obter(int(id_input))
        if ativo is None:
            print("[-] Equipamento não encontrado.")
            return

        print(f"\n[*] Equipamento: {ativo.nome}")
        print("[ 1 ] Cadastrar vulnerabilidade")
        print("[ 2 ] Visualizar vulnerabilidades")
        print("[ 3 ] Editar vulnerabilidade")
        print("[ 4 ] Remover vulnerabilidade")

        escolha = input("Opção: ").strip()
        handlers = {
            "1": lambda: self._cadastrar_vuln(ativo),
            "2": lambda: self._visualizar_vulns(ativo),
            "3": lambda: self._editar_vuln(ativo),
            "4": lambda: self._remover_vuln(ativo),
        }
        handler = handlers.get(escolha)
        if handler:
            handler()
        else:
            print("[-] Opção inválida.")

    def _cadastrar_vuln(self, ativo):
        desc = input("Descrição: ").strip()
        categoria = input("Categoria: ").strip()

        ok, severidade = escolher_opcao_enum(Severidade, "Severidades disponíveis", "Código")
        if not ok:
            return

        cvss_input = input("CVSS (0.0-10.0, ENTER para 0): ").strip()
        try:
            cvss = float(cvss_input) if cvss_input else 0.0
        except ValueError:
            print("[!] CVSS deve ser numérico.")
            return
        if not (0.0 <= cvss <= 10.0):
            print("[!] CVSS deve estar entre 0.0 e 10.0.")
            return

        ok, status = escolher_opcao_enum(
            StatusVulnerabilidade, "Status disponíveis", "Código do status"
        )
        if not ok:
            return

        try:
            vuln = Vulnerabilidade(desc, categoria, severidade, status, cvss=cvss)
        except ValueError as e:
            print(f"[!] Erro: {e}")
            return

        ativo.vulnerabilidades.append(vuln)
        self.inventario.salvar()
        print("[+] Vulnerabilidade cadastrada!")

    def _visualizar_vulns(self, ativo):
        vulns = ativo.vulnerabilidades
        if not vulns:
            print(f"\n[i] {ativo.nome} não tem vulnerabilidades.")
            return
        print(f"\n[!] Vulnerabilidades de {ativo.nome}:")
        for i, v in enumerate(vulns, 1):
            print(f"  [{i}] {v.descricao}")
            print(f"      Categoria: {v.categoria} | Severidade: {v.severidade_rotulo} | "
                  f"CVSS: {v.cvss} | Status: {v.status_rotulo}\n")

    def _editar_vuln(self, ativo):
        vulns = ativo.vulnerabilidades
        if not vulns:
            print("[-] Sem vulnerabilidades para editar.")
            return

        for i, v in enumerate(vulns, 1):
            print(f"  [{i}] {v.descricao} (Status: {v.status_rotulo})")

        idx_input = input("Número da vulnerabilidade: ").strip()
        if not idx_input.isdigit() or not (1 <= int(idx_input) <= len(vulns)):
            print("[!] Número inválido.")
            return
        v = vulns[int(idx_input) - 1]

        n_desc = input(f"Nova Descrição [{v.descricao}]: ").strip()
        n_cat = input(f"Nova Categoria [{v.categoria}]: ").strip()

        ok, n_sev = escolher_opcao_enum(
            Severidade, "Severidades disponíveis", "Nova severidade",
            valor_atual=v.severidade,
        )
        if not ok:
            return

        ok, n_status = escolher_opcao_enum(
            StatusVulnerabilidade, "Status disponíveis", "Novo status",
            valor_atual=v.status,
        )
        if not ok:
            return

        n_cvss_input = input(f"Novo CVSS [{v.cvss}]: ").strip()
        n_cvss = None
        if n_cvss_input:
            try:
                n_cvss = float(n_cvss_input)
            except ValueError:
                print("[!] CVSS deve ser numérico.")
                return
            if not (0.0 <= n_cvss <= 10.0):
                print("[!] CVSS deve estar entre 0.0 e 10.0.")
                return

        try:
            if n_desc: v.descricao = n_desc
            if n_cat: v.categoria = n_cat
            v.severidade = n_sev
            v.status = n_status
            if n_cvss is not None: v.cvss = n_cvss
        except ValueError as e:
            print(f"[!] Erro: {e}")
            return

        self.inventario.salvar()
        print("[+] Vulnerabilidade atualizada!")

    def _remover_vuln(self, ativo):
        vulns = ativo.vulnerabilidades
        if not vulns:
            print("[-] Sem vulnerabilidades para remover.")
            return

        for i, v in enumerate(vulns, 1):
            print(f"  [{i}] {v.descricao} (Status: {v.status_rotulo})")

        idx_input = input("Número da vulnerabilidade: ").strip()
        if not idx_input.isdigit() or not (1 <= int(idx_input) <= len(vulns)):
            print("[!] Número inválido.")
            return
        removida = vulns.pop(int(idx_input) - 1)
        self.inventario.salvar()
        print(f"[+] '{removida.descricao}' removida!")

    def calcular_risco(self):
        print("\n--- ANÁLISE DE RISCO ---")
        if len(self.inventario) == 0:
            print("[i] Nenhum equipamento cadastrado.")
            return

        try:
            resultado = self.inventario.analisar_risco()
        except RiscoSingular as e:
            print(f"[!] {e}")
            print("[!] Ajuste as dependências (soma dos pesos por linha < 1) e tente novamente.")
            return
        except Exception as e:
            print(f"[-] Erro ao calcular risco: {e}")
            return

        print(f"\nEquipamentos: {resultado['n_equipamentos']} | "
              f"Vulnerabilidades: {resultado['n_vulnerabilidades']}")
        print(f"det(I - A) = {resultado['determinante']:.6e}")
        print(f"cond(I - A) = {resultado['numero_condicao']:.6e}")
        if resultado["numero_condicao"] > 1e10:
            print("[!] Número de condição alto: solução pode ser instável.")

        print("\n{:<10} {:<20} {:<18} {:<15} {:<15}".format(
            "ID", "Nome", "Tipo", "Risco Próprio", "Risco Efetivo"
        ))
        print("-" * 80)
        for eq in resultado["equipamentos"]:
            print("{:<10} {:<20} {:<18} {:<15.4f} {:<15.4f}".format(
                eq["id"], eq["nome"][:19], eq["tipo"][:17],
                eq["risco_proprio"], eq["risco_efetivo"]
            ))
        print("-" * 80)