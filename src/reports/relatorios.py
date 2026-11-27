from datetime import date, datetime

from conexion.mongo_queries import MongoQueries


def lookup(colecao: str, campo_local: str, campo_estrangeiro: str, como: str) -> list:
    """Etapas de junção ($lookup + $unwind) de um documento com o documento relacionado."""
    return [
        {"$lookup": {"from": colecao, "localField": campo_local,
                     "foreignField": campo_estrangeiro, "as": como}},
        {"$unwind": f"${como}"},
    ]


class Relatorio:
    """Monta as consultas (pipelines de agregação do MongoDB) e mostra o resultado em forma de tabela."""

    def __init__(self):
        # ---------------------------------------------------------------
        # Relatório 1 - agrupamento (edital 7.a.1.i):
        # quantidade total comprada e valor total de cada produto
        # ---------------------------------------------------------------
        self.query_quantidade_por_produto = [
            {"$group": {
                "_id": "$id_produto",
                "quantidade_comprada": {"$sum": "$quantidade"},
                "valor_total": {"$sum": {"$multiply": ["$quantidade", "$preco_unitario"]}},
            }},
            *lookup("produtos", "_id", "id_produto", "produto"),
            {"$project": {
                "_id": 0,
                "codigo": "$_id",
                "produto": "$produto.nome",
                "unidade": "$produto.unidade_medida",
                "quantidade_comprada": 1,
                "valor_total": {"$round": ["$valor_total", 2]},
            }},
            {"$sort": {"quantidade_comprada": -1, "produto": 1}},
        ]

        # ---------------------------------------------------------------
        # Relatório 2 - junção (edital 7.a.1.ii):
        # itens de compra com a compra, o fornecedor e o produto
        # ---------------------------------------------------------------
        self.query_itens_compra = [
            *lookup("compras", "id_compra", "id_compra", "compra"),
            *lookup("fornecedores", "compra.id_fornecedor", "id_fornecedor", "fornecedor"),
            *lookup("produtos", "id_produto", "id_produto", "produto"),
            {"$project": {
                "_id": 0,
                "compra": "$id_compra",
                "data": "$compra.data_compra",
                "fornecedor": "$fornecedor.razao_social",
                "cod_produto": "$id_produto",
                "produto": "$produto.nome",
                "quantidade": 1,
                "preco_unitario": 1,
                "valor_item": {"$round": [{"$multiply": ["$quantidade", "$preco_unitario"]}, 2]},
            }},
            {"$sort": {"data": 1, "compra": 1, "produto": 1}},
        ]

        # ---------------------------------------------------------------
        # Relatório 3 - junção + filtro: produtos abaixo do estoque mínimo
        # ---------------------------------------------------------------
        self.query_estoque_baixo = [
            {"$match": {"$expr": {"$lt": ["$qtd_estoque", "$estoque_minimo"]}}},
            *lookup("fornecedores", "id_fornecedor", "id_fornecedor", "fornecedor"),
            {"$project": {
                "_id": 0,
                "codigo": "$id_produto",
                "produto": "$nome",
                "estoque_atual": "$qtd_estoque",
                "estoque_minimo": 1,
                "faltam": {"$subtract": ["$estoque_minimo", "$qtd_estoque"]},
                "fornecedor": "$fornecedor.razao_social",
                "telefone": "$fornecedor.telefone",
            }},
            {"$sort": {"faltam": -1}},
        ]

        # ---------------------------------------------------------------
        # Listagens usadas antes de remover/atualizar (edital 7.c.3 e 7.d.3)
        # ---------------------------------------------------------------
        self.query_fornecedores = [
            {"$project": {"_id": 0, "codigo": "$id_fornecedor", "razao_social": 1, "cnpj": 1,
                          "telefone": 1, "email": 1}},
            {"$sort": {"razao_social": 1}},
        ]

        self.query_produtos = [
            *lookup("fornecedores", "id_fornecedor", "id_fornecedor", "fornecedor"),
            {"$project": {"_id": 0, "codigo": "$id_produto", "produto": "$nome", "categoria": 1,
                          "unidade": "$unidade_medida", "preco_custo": 1, "estoque": "$qtd_estoque",
                          "minimo": "$estoque_minimo", "fornecedor": "$fornecedor.razao_social"}},
            {"$sort": {"produto": 1}},
        ]

        self.query_compras = [
            *lookup("fornecedores", "id_fornecedor", "id_fornecedor", "fornecedor"),
            {"$project": {"_id": 0, "codigo": "$id_compra", "data": "$data_compra",
                          "fornecedor": "$fornecedor.razao_social"}},
            {"$sort": {"codigo": 1}},
        ]

    # ------------------------------------------------------------------
    # Relatórios do menu "Relatórios"
    # ------------------------------------------------------------------
    def get_relatorio_quantidade_por_produto(self):
        """Relatório 1 - agrupamento."""
        self._executar("QUANTIDADE COMPRADA POR PRODUTO", "itens_compra", self.query_quantidade_por_produto,
                       colunas=["codigo", "produto", "unidade", "quantidade_comprada", "valor_total"])

    def get_relatorio_itens_compra(self):
        """Relatório 2 - junção de coleções."""
        self._executar("ITENS DE COMPRA", "itens_compra", self.query_itens_compra,
                       colunas=["compra", "data", "fornecedor", "cod_produto", "produto",
                                "quantidade", "preco_unitario", "valor_item"])

    def get_relatorio_estoque_baixo(self):
        """Relatório 3 - produtos abaixo do estoque mínimo."""
        self._executar("PRODUTOS COM ESTOQUE BAIXO", "produtos", self.query_estoque_baixo,
                       colunas=["codigo", "produto", "estoque_atual", "estoque_minimo", "faltam",
                                "fornecedor", "telefone"],
                       mensagem_vazio="Nenhum produto está abaixo do estoque mínimo.")

    # ------------------------------------------------------------------
    # Listagens usadas antes de remover/atualizar
    # ------------------------------------------------------------------
    def get_relatorio_fornecedores(self):
        self._executar("FORNECEDORES", "fornecedores", self.query_fornecedores,
                       colunas=["codigo", "razao_social", "cnpj", "telefone", "email"])

    def get_relatorio_produtos(self):
        self._executar("PRODUTOS", "produtos", self.query_produtos,
                       colunas=["codigo", "produto", "categoria", "unidade", "preco_custo",
                                "estoque", "minimo", "fornecedor"])

    def get_relatorio_compras(self):
        self._executar("COMPRAS", "compras", self.query_compras,
                       colunas=["codigo", "data", "fornecedor"])

    # ------------------------------------------------------------------
    # Execução e formatação
    # ------------------------------------------------------------------
    def _executar(self, titulo: str, colecao: str, pipeline: list, colunas: list,
                  mensagem_vazio: str = "Nenhum registro encontrado."):
        try:
            with MongoQueries() as mongo:
                # collation "pt": ordena textos em português (acentos e maiúsculas no lugar certo)
                linhas = list(mongo.db[colecao].aggregate(pipeline, collation={"locale": "pt"}))
        except Exception as erro:
            print(f"\nNão foi possível gerar o relatório: {erro}")
            return

        print(f"\n===== {titulo} =====")
        if not linhas:
            print(mensagem_vazio)
            return
        print(self._formatar_tabela(linhas, colunas))
        print(f"\nTotal de registros: {len(linhas)}")

    def _formatar_valor(self, valor) -> str:
        if valor is None:
            return "-"
        if isinstance(valor, (datetime, date)):
            return valor.strftime("%d/%m/%Y")
        if isinstance(valor, float):
            # 1234.5 -> "1.234,50" (padrão brasileiro)
            return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return str(valor)

    def _formatar_tabela(self, linhas: list, colunas: list) -> str:
        """Monta uma tabela de texto alinhada a partir da lista de documentos."""
        titulos = [c.replace("_", " ").upper() for c in colunas]
        dados = [[self._formatar_valor(linha.get(c)) for c in colunas] for linha in linhas]

        larguras = [max(len(titulos[i]), *(len(d[i]) for d in dados)) for i in range(len(colunas))]

        def montar(valores):
            return " | ".join(v.ljust(larguras[i]) for i, v in enumerate(valores))

        separador = "-+-".join("-" * l for l in larguras)
        return "\n".join([montar(titulos), separador] + [montar(d) for d in dados])
