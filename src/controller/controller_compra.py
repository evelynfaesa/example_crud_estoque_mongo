from datetime import datetime

from conexion.mongo_queries import MongoQueries
from controller.controller_fornecedor import Controller_Fornecedor
from controller.controller_produto import listar_fornecedores
from controller.entrada import ler_inteiro, confirmar
from model.compra import Compra


def ler_data(mensagem: str, atual: datetime = None) -> datetime:
    """Lê uma data no formato DD/MM/AAAA. ENTER usa a data atual do registro ou a data de hoje."""
    padrao = atual or datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    while True:
        valor = input(f"{mensagem} [ENTER = {padrao.strftime('%d/%m/%Y')}]: ").strip()
        if valor == "":
            return padrao
        try:
            return datetime.strptime(valor, "%d/%m/%Y")
        except ValueError:
            print("Data inválida. Use o formato DD/MM/AAAA (ex.: 29/10/2026).")


class Controller_Compra:

    def __init__(self):
        self.ctrl_fornecedor = Controller_Fornecedor()

    # ------------------------------------------------------------------
    # INSERIR (edital 7.b)
    # ------------------------------------------------------------------
    def inserir_compra(self) -> Compra:
        print("\n--- Nova compra ---")
        with MongoQueries() as mongo:
            listar_fornecedores(mongo)
            id_fornecedor = ler_inteiro("Código do fornecedor da compra", minimo=1)
            if self.ctrl_fornecedor.buscar(mongo, id_fornecedor) is None:
                print(f"O fornecedor de código {id_fornecedor} não existe.")
                return None
            data = ler_data("Data da compra (DD/MM/AAAA)")

            id_compra = mongo.next_id("compras", "id_compra")
            mongo.db["compras"].insert_one({
                "id_compra": id_compra,
                "data_compra": data,
                "id_fornecedor": id_fornecedor,
            })
            compra = self.buscar(mongo, id_compra)

        print("\nCompra cadastrada com sucesso:")
        print(compra.to_string())
        print("Agora cadastre os produtos desta compra em: Inserir > Itens de Compra.")
        return compra

    # ------------------------------------------------------------------
    # ATUALIZAR (edital 7.d)
    # ------------------------------------------------------------------
    def atualizar_compra(self) -> Compra:
        with MongoQueries() as mongo:
            id_compra = ler_inteiro("\nCódigo da compra que deseja alterar", minimo=1)
            compra = self.buscar(mongo, id_compra)
            if compra is None:
                print(f"A compra de código {id_compra} não existe.")
                return None

            print("\nDados atuais:")
            print(compra.to_string())
            print("\nDigite os novos valores (ENTER mantém o valor atual):")
            data = ler_data("Data da compra (DD/MM/AAAA)", atual=compra.get_data_compra())

            # O fornecedor só pode mudar se a compra ainda não tem itens,
            # porque cada item precisa ser de um produto do fornecedor da compra
            id_fornecedor = compra.get_fornecedor().get_id_fornecedor()
            if mongo.db["itens_compra"].count_documents({"id_compra": id_compra}) > 0:
                print("(O fornecedor não pode ser alterado: esta compra já possui itens.)")
            else:
                listar_fornecedores(mongo)
                novo = ler_inteiro("Código do fornecedor", minimo=1, atual=id_fornecedor)
                if novo != id_fornecedor and self.ctrl_fornecedor.buscar(mongo, novo) is None:
                    print(f"O fornecedor {novo} não existe. O fornecedor atual foi mantido.")
                else:
                    id_fornecedor = novo

            mongo.db["compras"].update_one(
                {"id_compra": id_compra},
                {"$set": {"data_compra": data, "id_fornecedor": id_fornecedor}})
            compra = self.buscar(mongo, id_compra)

        print("\nCompra atualizada:")
        print(compra.to_string())
        return compra

    # ------------------------------------------------------------------
    # REMOVER (edital 7.c)
    # ------------------------------------------------------------------
    def excluir_compra(self):
        with MongoQueries() as mongo:
            id_compra = ler_inteiro("\nCódigo da compra que deseja remover", minimo=1)
            compra = self.buscar(mongo, id_compra)
            if compra is None:
                print(f"A compra de código {id_compra} não existe.")
                return False

            print(compra.to_string())
            if not confirmar("Deseja realmente remover esta compra?"):
                print("Remoção cancelada.")
                return "cancelado"   # volta ao menu principal (edital 7.c.5)

            # (7.c.5.i) A compra é referenciada na coleção itens_compra
            itens = list(mongo.db["itens_compra"].find({"id_compra": id_compra},
                                                      {"_id": 0, "id_produto": 1, "quantidade": 1}))
            if itens:
                print(f"\nAtenção: esta compra possui {len(itens)} item(ns).")
                if not confirmar("Deseja remover também os itens (o estoque dos produtos será reduzido)?"):
                    print("A compra não pode ser removida enquanto tiver itens.")
                    return False
                # Desfaz a entrada no estoque de cada produto (sem deixar negativo)
                for item in itens:
                    ajustar_estoque(mongo, item["id_produto"], -item["quantidade"])
                mongo.db["itens_compra"].delete_many({"id_compra": id_compra})

            mongo.db["compras"].delete_one({"id_compra": id_compra})

        print("\nCompra removida com sucesso:")
        print(compra.to_string())
        return True

    # ------------------------------------------------------------------
    # Funções de apoio
    # ------------------------------------------------------------------
    def buscar(self, mongo: MongoQueries, id_compra: int) -> Compra:
        """Busca a compra junto com o fornecedor dela ($lookup)."""
        docs = list(mongo.db["compras"].aggregate([
            {"$match": {"id_compra": id_compra}},
            {"$lookup": {"from": "fornecedores", "localField": "id_fornecedor",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
        ]))
        if not docs:
            return None
        c = docs[0]
        fornecedor = Controller_Fornecedor.de_documento(c["fornecedor"])
        return Compra(c["id_compra"], c["data_compra"], fornecedor)

    def listar_compras(self, mongo: MongoQueries):
        print("\nCompras cadastradas:")
        for c in mongo.db["compras"].aggregate([
            {"$lookup": {"from": "fornecedores", "localField": "id_fornecedor",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
            {"$sort": {"id_compra": 1}},
        ]):
            print(f"  {c['id_compra']} - {c['data_compra'].strftime('%d/%m/%Y')} - "
                  f"{c['fornecedor']['razao_social']}")


def ajustar_estoque(mongo: MongoQueries, id_produto: int, diferenca: int):
    """Soma 'diferenca' ao estoque do produto, sem deixar ficar negativo
    (equivale ao GREATEST(QTD_ESTOQUE + diferenca, 0) usado na C2)."""
    mongo.db["produtos"].update_one(
        {"id_produto": id_produto},
        [{"$set": {"qtd_estoque": {"$max": [{"$add": ["$qtd_estoque", diferenca]}, 0]}}}])
