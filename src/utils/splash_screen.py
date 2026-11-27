from utils import config


class SplashScreen:

    LARGURA = 50

    def __init__(self):
        # Nome(s) do(s) criador(es) e dados da disciplina
        self.created_by = config.NOMES_GRUPO
        self.professor = config.PROFESSOR
        self.disciplina = config.DISCIPLINA
        self.semestre = config.SEMESTRE

        # Guarda a mensagem do último erro de banco, para avisar o usuário
        self.erro = None

    def get_documents_count(self, collection_name: str):
        """Conta os documentos da coleção (ou devolve 'n/d' se o banco não responder)."""
        try:
            return config.query_count(collection_name)
        except Exception as erro:
            self.erro = str(erro)
            return "n/d"

    def get_total_fornecedores(self):
        return self.get_documents_count("fornecedores")

    def get_total_produtos(self):
        return self.get_documents_count("produtos")

    def get_total_compras(self):
        return self.get_documents_count("compras")

    def get_total_itens_compra(self):
        return self.get_documents_count("itens_compra")

    # --------------------------------------------------------------------- tela
    def _linha(self, texto: str = "") -> str:
        return "# " + texto.ljust(self.LARGURA - 4) + " #"

    def _centralizada(self, texto: str) -> str:
        return "# " + texto.center(self.LARGURA - 4) + " #"

    def _linha_total(self, numero: int, rotulo: str, total) -> str:
        return self._linha(f"   {numero} - {rotulo}:".ljust(26) + str(total).rjust(10))

    def get_updated_screen(self) -> str:
        self.erro = None
        borda = "#" * self.LARGURA
        linhas = [
            borda,
            self._centralizada(config.NOME_SISTEMA),
            self._linha(),
            self._linha("TOTAL DE DOCUMENTOS EXISTENTES"),
            self._linha_total(1, "FORNECEDORES", self.get_total_fornecedores()),
            self._linha_total(2, "PRODUTOS", self.get_total_produtos()),
            self._linha_total(3, "COMPRAS", self.get_total_compras()),
            self._linha_total(4, "ITENS DE COMPRA", self.get_total_itens_compra()),
            self._linha(),
        ]
        for i, nome in enumerate(self.created_by):
            prefixo = "CRIADO POR: " if i == 0 else " " * 12
            linhas.append(self._linha(prefixo + nome))
        linhas += [
            self._linha(),
            self._linha(f"DISCIPLINA: {self.disciplina}"),
            self._linha(" " * 12 + self.semestre),
            self._linha(f"PROFESSOR: {self.professor}"),
            borda,
        ]
        return "\n".join(linhas)

    def exibir(self):
        print(self.get_updated_screen())
        if self.erro:
            print(f"Aviso: não foi possível contar os documentos ({self.erro})")
