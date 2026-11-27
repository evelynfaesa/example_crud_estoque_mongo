from conexion.mongo_queries import MongoQueries
from controller.controller_fornecedor import Controller_Fornecedor
from controller.entrada import ler_texto, ler_inteiro, ler_decimal, confirmar
from model.produto import Produto


def listar_fornecedores(mongo: MongoQueries):
    print("\nFornecedores cadastrados:")
    for f in mongo.db["fornecedores"].find({}, {"_id": 0, "id_fornecedor": 1, "razao_social": 1}) \
                                     .sort("id_fornecedor", 1):
        print(f"  {f['id_fornecedor']} - {f['razao_social']}")


class Controller_Produto:

    def __init__(self):
        self.ctrl_fornecedor = Controller_Fornecedor()

    # ------------------------------------------------------------------
    # INSERIR (edital 7.b)
    # ------------------------------------------------------------------
    def inserir_produto(self) -> Produto:
        print("\n--- Novo produto ---")
        with MongoQueries() as mongo:
            # Todo produto pertence a um fornecedor: mostra a lista para o usuário escolher
            listar_fornecedores(mongo)
            id_fornecedor = ler_inteiro("Código do fornecedor deste produto", minimo=1)
            if self.ctrl_fornecedor.buscar(mongo, id_fornecedor) is None:
                print(f"O fornecedor de código {id_fornecedor} não existe. Cadastre-o primeiro.")
                return None

            nome = ler_texto("Nome do produto", tamanho_max=100)
            categoria = ler_texto("Categoria", tamanho_max=50)
            unidade = ler_texto("Unidade de medida (ex.: UN, KG, CX)", tamanho_max=10).upper()
            preco_custo = ler_decimal("Preço de custo (R$)")
            qtd_estoque = ler_inteiro("Quantidade em estoque", minimo=0, padrao=0)
            estoque_minimo = ler_inteiro("Estoque mínimo", minimo=0)

            id_produto = mongo.next_id("produtos", "id_produto")
            mongo.db["produtos"].insert_one({
                "id_produto": id_produto,
                "nome": nome,
                "categoria": categoria,
                "unidade_medida": unidade,
                "preco_custo": preco_custo,
                "qtd_estoque": qtd_estoque,
                "estoque_minimo": estoque_minimo,
                "id_fornecedor": id_fornecedor,
            })
            produto = self.buscar(mongo, id_produto)

        print("\nProduto cadastrado com sucesso:")
        print(produto.to_string())
        return produto

    # ------------------------------------------------------------------
    # ATUALIZAR (edital 7.d)
    # ------------------------------------------------------------------
    def atualizar_produto(self) -> Produto:
        with MongoQueries() as mongo:
            id_produto = ler_inteiro("\nCódigo do produto que deseja alterar", minimo=1)
            produto = self.buscar(mongo, id_produto)
            if produto is None:
                print(f"O produto de código {id_produto} não existe.")
                return None

            print("\nDados atuais:")
            print(produto.to_string())
            print("\nDigite os novos valores (ENTER mantém o valor atual):")

            nome = ler_texto("Nome do produto", tamanho_max=100, atual=produto.get_nome())
            categoria = ler_texto("Categoria", tamanho_max=50, atual=produto.get_categoria())
            unidade = ler_texto("Unidade de medida", tamanho_max=10,
                                atual=produto.get_unidade_medida()).upper()
            preco_custo = ler_decimal("Preço de custo (R$)", atual=produto.get_preco_custo())
            qtd_estoque = ler_inteiro("Quantidade em estoque", minimo=0, atual=produto.get_qtd_estoque())
            estoque_minimo = ler_inteiro("Estoque mínimo", minimo=0, atual=produto.get_estoque_minimo())

            # Só permite trocar o fornecedor se o produto ainda não aparece em nenhuma compra,
            # porque cada compra só pode ter produtos do fornecedor dela
            id_fornecedor = produto.get_fornecedor().get_id_fornecedor()
            if mongo.db["itens_compra"].count_documents({"id_produto": id_produto}) > 0:
                print("(O fornecedor não pode ser alterado: este produto já aparece em compras.)")
            else:
                novo = ler_inteiro("Código do fornecedor", minimo=1, atual=id_fornecedor)
                if novo != id_fornecedor and self.ctrl_fornecedor.buscar(mongo, novo) is None:
                    print(f"O fornecedor {novo} não existe. O fornecedor atual foi mantido.")
                else:
                    id_fornecedor = novo

            mongo.db["produtos"].update_one(
                {"id_produto": id_produto},
                {"$set": {"nome": nome,
                          "categoria": categoria,
                          "unidade_medida": unidade,
                          "preco_custo": preco_custo,
                          "qtd_estoque": qtd_estoque,
                          "estoque_minimo": estoque_minimo,
                          "id_fornecedor": id_fornecedor}})
            produto = self.buscar(mongo, id_produto)

        print("\nProduto atualizado:")
        print(produto.to_string())
        return produto

    # ------------------------------------------------------------------
    # REMOVER (edital 7.c)
    # ------------------------------------------------------------------
    def excluir_produto(self):
        with MongoQueries() as mongo:
            id_produto = ler_inteiro("\nCódigo do produto que deseja remover", minimo=1)
            produto = self.buscar(mongo, id_produto)
            if produto is None:
                print(f"O produto de código {id_produto} não existe.")
                return False

            print(produto.to_string())
            if not confirmar("Deseja realmente remover este produto?"):
                print("Remoção cancelada.")
                return "cancelado"   # volta ao menu principal (edital 7.c.5)

            # (7.c.5.i) Verifica se o produto é referenciado na coleção itens_compra
            qtd_itens = mongo.db["itens_compra"].count_documents({"id_produto": id_produto})
            if qtd_itens > 0:
                print(f"\nAtenção: este produto aparece em {qtd_itens} item(ns) de compra.")
                if not confirmar("Deseja remover também esses itens de compra?"):
                    print("O produto não pode ser removido enquanto aparecer em compras.")
                    return False
                mongo.db["itens_compra"].delete_many({"id_produto": id_produto})

            mongo.db["produtos"].delete_one({"id_produto": id_produto})

        print("\nProduto removido com sucesso:")
        print(produto.to_string())
        return True

    # ------------------------------------------------------------------
    # Funções de apoio
    # ------------------------------------------------------------------
    def buscar(self, mongo: MongoQueries, id_produto: int) -> Produto:
        """Busca o produto junto com o fornecedor dele ($lookup)."""
        docs = list(mongo.db["produtos"].aggregate([
            {"$match": {"id_produto": id_produto}},
            {"$lookup": {"from": "fornecedores", "localField": "id_fornecedor",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
        ]))
        if not docs:
            return None
        p = docs[0]
        fornecedor = Controller_Fornecedor.de_documento(p["fornecedor"])
        return Produto(p["id_produto"], p["nome"], p["categoria"], p["unidade_medida"],
                       float(p["preco_custo"]), int(p["qtd_estoque"]), int(p["estoque_minimo"]), fornecedor)
