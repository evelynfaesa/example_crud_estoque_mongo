from conexion.mongo_queries import MongoQueries
from controller.controller_compra import Controller_Compra, ajustar_estoque
from controller.controller_produto import Controller_Produto
from controller.entrada import ler_inteiro, ler_decimal, confirmar
from model.item_compra import ItemCompra


class Controller_Item_Compra:
    """Itens de compra. Toda inclusão, alteração ou remoção de item
    ajusta automaticamente o estoque do produto (qtd_estoque)."""

    def __init__(self):
        self.ctrl_compra = Controller_Compra()
        self.ctrl_produto = Controller_Produto()

    # ------------------------------------------------------------------
    # INSERIR (edital 7.b)
    # ------------------------------------------------------------------
    def inserir_item_compra(self) -> ItemCompra:
        print("\n--- Novo item de compra ---")
        with MongoQueries() as mongo:
            self.ctrl_compra.listar_compras(mongo)
            id_compra = ler_inteiro("Código da compra", minimo=1)
            compra = self.ctrl_compra.buscar(mongo, id_compra)
            if compra is None:
                print(f"A compra de código {id_compra} não existe. Cadastre a compra primeiro.")
                return None

            # Regra: a compra só aceita produtos do fornecedor dela
            id_fornecedor = compra.get_fornecedor().get_id_fornecedor()
            produtos = list(mongo.db["produtos"].find(
                {"id_fornecedor": id_fornecedor},
                {"_id": 0, "id_produto": 1, "nome": 1, "preco_custo": 1}).sort("nome", 1))
            if not produtos:
                print("Este fornecedor não possui produtos cadastrados.")
                return None
            print(f"\nProdutos de {compra.get_fornecedor().get_razao_social()}:")
            for p in produtos:
                print(f"  {p['id_produto']} - {p['nome']} (custo R$ {float(p['preco_custo']):.2f})")

            id_produto = ler_inteiro("Código do produto", minimo=1)
            if not any(p["id_produto"] == id_produto for p in produtos):
                print("Este produto não pertence ao fornecedor da compra.")
                return None
            if self._existe(mongo, id_compra, id_produto):
                print("Este produto já está nesta compra. Use Atualizar para mudar a quantidade.")
                return None

            quantidade = ler_inteiro("Quantidade comprada", minimo=1)
            preco = ler_decimal("Preço unitário (R$)")

            # Insere o item e soma a quantidade ao estoque do produto
            mongo.db["itens_compra"].insert_one({
                "id_compra": id_compra,
                "id_produto": id_produto,
                "quantidade": quantidade,
                "preco_unitario": preco,
            })
            ajustar_estoque(mongo, id_produto, quantidade)
            item = self._buscar(mongo, id_compra, id_produto)

        print("\nItem cadastrado com sucesso (estoque atualizado):")
        print(item.to_string())
        print(f"Estoque atual do produto: {item.get_produto().get_qtd_estoque()}")
        return item

    # ------------------------------------------------------------------
    # ATUALIZAR (edital 7.d)
    # ------------------------------------------------------------------
    def atualizar_item_compra(self) -> ItemCompra:
        with MongoQueries() as mongo:
            id_compra = ler_inteiro("\nCódigo da compra do item", minimo=1)
            id_produto = ler_inteiro("Código do produto do item", minimo=1)
            item = self._buscar(mongo, id_compra, id_produto)
            if item is None:
                print("Este item não existe (confira os códigos na listagem acima).")
                return None

            print("\nDados atuais:")
            print(item.to_string())
            print("\nDigite os novos valores (ENTER mantém o valor atual):")
            quantidade = ler_inteiro("Quantidade comprada", minimo=1, atual=item.get_quantidade())
            preco = ler_decimal("Preço unitário (R$)", atual=item.get_preco_unitario())

            mongo.db["itens_compra"].update_one(
                {"id_compra": id_compra, "id_produto": id_produto},
                {"$set": {"quantidade": quantidade, "preco_unitario": preco}})
            # Ajusta o estoque pela diferença entre a quantidade nova e a antiga
            ajustar_estoque(mongo, id_produto, quantidade - item.get_quantidade())
            item = self._buscar(mongo, id_compra, id_produto)

        print("\nItem atualizado (estoque ajustado):")
        print(item.to_string())
        print(f"Estoque atual do produto: {item.get_produto().get_qtd_estoque()}")
        return item

    # ------------------------------------------------------------------
    # REMOVER (edital 7.c) - itens_compra não é referenciada por nenhuma coleção
    # ------------------------------------------------------------------
    def excluir_item_compra(self):
        with MongoQueries() as mongo:
            id_compra = ler_inteiro("\nCódigo da compra do item", minimo=1)
            id_produto = ler_inteiro("Código do produto do item", minimo=1)
            item = self._buscar(mongo, id_compra, id_produto)
            if item is None:
                print("Este item não existe (confira os códigos na listagem acima).")
                return False

            print(item.to_string())
            if not confirmar("Deseja realmente remover este item (o estoque do produto será reduzido)?"):
                print("Remoção cancelada.")
                return "cancelado"   # volta ao menu principal (edital 7.c.5)

            ajustar_estoque(mongo, id_produto, -item.get_quantidade())
            mongo.db["itens_compra"].delete_one({"id_compra": id_compra, "id_produto": id_produto})

        print("\nItem removido com sucesso:")
        print(item.to_string())
        return True

    # ------------------------------------------------------------------
    # Funções de apoio
    # ------------------------------------------------------------------
    def _existe(self, mongo: MongoQueries, id_compra: int, id_produto: int) -> bool:
        return mongo.db["itens_compra"].count_documents(
            {"id_compra": id_compra, "id_produto": id_produto}) > 0

    def _buscar(self, mongo: MongoQueries, id_compra: int, id_produto: int) -> ItemCompra:
        doc = mongo.db["itens_compra"].find_one({"id_compra": id_compra, "id_produto": id_produto})
        if doc is None:
            return None
        compra = self.ctrl_compra.buscar(mongo, id_compra)
        produto = self.ctrl_produto.buscar(mongo, id_produto)
        return ItemCompra(compra, produto, int(doc["quantidade"]), float(doc["preco_unitario"]))
