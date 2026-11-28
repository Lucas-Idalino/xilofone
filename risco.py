import numpy as np


class RiscoSingular(Exception):
    """I - A não é invertível (sistema singular)."""


class AnaliseRisco:
    """Modelo de análise de risco do Trabalho 2.

    b = M v
    (I - A) x = b   <=>   x = risco efetivo
    """

    LIMIAR_DET = 1e-10

    def __init__(self, ativos):
        self.ativos = list(ativos)
        self.indice = {a.id: i for i, a in enumerate(self.ativos)}

    # ---------- montagem ----------
    def construir_M(self):
        """M[i,j] = 1 se ativo i tem a vulnerabilidade j."""
        n = len(self.ativos)
        # achata vulnerabilidades em ordem global
        colunas = []
        for ativo in self.ativos:
            for v in ativo.vulnerabilidades:
                colunas.append(id(v))
        m = len(colunas)
        pos = {chave: j for j, chave in enumerate(colunas)}

        M = np.zeros((n, m))
        for i, ativo in enumerate(self.ativos):
            for v in ativo.vulnerabilidades:
                j = pos[id(v)]
                M[i, j] = 1.0
        return M

    def construir_v(self):
        """v[j] = cvss da vulnerabilidade j (ordem global)."""
        valores = []
        for ativo in self.ativos:
            for v in ativo.vulnerabilidades:
                valores.append(float(v.cvss))
        return np.array(valores, dtype=float)

    def construir_A(self):
        """A[i,j] = peso da dependência de i em j (0 se não depende)."""
        n = len(self.ativos)
        A = np.zeros((n, n))
        for i, ativo in enumerate(self.ativos):
            for dep in ativo.dependencias:
                dep_id = dep["id"]
                if dep_id in self.indice:
                    j = self.indice[dep_id]
                    A[i, j] = float(dep["peso"])
        return A

    def construir_fatores(self):
        """Vetor f[i] = fator de exposição do equipamento i."""
        return np.array([a.fator_exposicao for a in self.ativos], dtype=float)

    # ---------- cálculo ----------
    def risco_proprio(self, M=None, v=None):
        if M is None:
            M = self.construir_M()
        if v is None:
            v = self.construir_v()
        if M.size == 0 or v.size == 0:
            return np.zeros(len(self.ativos))
        b = M @ v
        # Polimorfismo: fator de exposição pondera o risco próprio
        f = self.construir_fatores()
        return b * f

    def verificar_invertibilidade(self, I_menos_A):
        det = float(np.linalg.det(I_menos_A))
        try:
            cond = float(np.linalg.cond(I_menos_A))
        except Exception:
            cond = float("inf")
        if abs(det) < self.LIMIAR_DET:
            raise RiscoSingular(
                f"Sistema singular: det(I - A) = {det:.3e} (< {self.LIMIAR_DET}). "
                "Verifique se algum ciclo de dependências soma peso >= 1."
            )
        return det, cond

    def executar(self):
        M = self.construir_M()
        v = self.construir_v()
        A = self.construir_A()
        b = self.risco_proprio(M, v)

        n = len(self.ativos)
        I = np.eye(n)
        I_menos_A = I - A

        det, cond = self.verificar_invertibilidade(I_menos_A)

        # Resolver direto (não calcular a inversa)
        x = np.linalg.solve(I_menos_A, b)

        return {
            "n_equipamentos": n,
            "n_vulnerabilidades": int(v.size),
            "determinante": det,
            "numero_condicao": cond,
            "equipamentos": [
                {
                    "id": ativo.id,
                    "nome": ativo.nome,
                    "tipo": ativo.tipo_rotulo,
                    "fator_exposicao": ativo.fator_exposicao,
                    "risco_proprio": float(b[i]),
                    "risco_efetivo": float(x[i]),
                }
                for i, ativo in enumerate(self.ativos)
            ],
        }
