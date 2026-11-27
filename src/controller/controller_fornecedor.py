from conexion.mongo_queries import MongoQueries
from controller.entrada import ler_texto, ler_inteiro, confirmar
from model.fornecedor import Fornecedor


class Controller_Fornecedor:

    # ------------------------------------------------------------------
    # INSERIR (edital 7.b)
    # ------------------------------------------------------------------
    def inserir_fornecedor(self) -> Fornecedor:
        print("\n--- Novo fornecedor ---")
        with MongoQueries() as mongo:
            cnpj = self._ler_cnpj()
            if self.existe_cnpj(mongo, cnpj):
                print(f"Já existe um fornecedor com o CNPJ {cnpj}.")
                return None

            razao_social = ler_texto("Razão social", tamanho_max=100)
            telefone = ler_texto("Telefone (opcional)", obrigatorio=False, tamanho_max=15)
            email = ler_texto("E-mail (opcional)", obrigatorio=False, tamanho_max=100)

            id_fornecedor = mongo.next_id("fornecedores", "id_fornecedor")
            mongo.db["fornecedores"].insert_one({
                "id_fornecedor": id_fornecedor,
                "razao_social": razao_social,
                "cnpj": cnpj,
                "telefone": telefone,
                "email": email,
            })
            fornecedor = self.buscar(mongo, id_fornecedor)

        print("\nFornecedor cadastrado com sucesso:")
        print(fornecedor.to_string())
        return fornecedor

    # ------------------------------------------------------------------
    # ATUALIZAR (edital 7.d)
    # ------------------------------------------------------------------
    def atualizar_fornecedor(self) -> Fornecedor:
        with MongoQueries() as mongo:
            id_fornecedor = ler_inteiro("\nCódigo do fornecedor que deseja alterar", minimo=1)
            fornecedor = self.buscar(mongo, id_fornecedor)
            if fornecedor is None:
                print(f"O fornecedor de código {id_fornecedor} não existe.")
                return None

            print("\nDados atuais:")
            print(fornecedor.to_string())
            print("\nDigite os novos valores (ENTER mantém o valor atual):")

            razao_social = ler_texto("Razão social", tamanho_max=100, atual=fornecedor.get_razao_social())
            telefone = ler_texto("Telefone", obrigatorio=False, tamanho_max=15,
                                 atual=fornecedor.get_telefone() or "")
            email = ler_texto("E-mail", obrigatorio=False, tamanho_max=100,
                              atual=fornecedor.get_email() or "")

            mongo.db["fornecedores"].update_one(
                {"id_fornecedor": id_fornecedor},
                {"$set": {"razao_social": razao_social,
                          "telefone": telefone or None,
                          "email": email or None}})
            fornecedor = self.buscar(mongo, id_fornecedor)

        print("\nFornecedor atualizado:")
        print(fornecedor.to_string())
        return fornecedor

    # ------------------------------------------------------------------
    # REMOVER (edital 7.c)
    # ------------------------------------------------------------------
    def excluir_fornecedor(self):
        with MongoQueries() as mongo:
            id_fornecedor = ler_inteiro("\nCódigo do fornecedor que deseja remover", minimo=1)
            fornecedor = self.buscar(mongo, id_fornecedor)
            if fornecedor is None:
                print(f"O fornecedor de código {id_fornecedor} não existe.")
                return False

            print(fornecedor.to_string())
            if not confirmar("Deseja realmente remover este fornecedor?"):
                print("Remoção cancelada.")
                return "cancelado"   # volta ao menu principal (edital 7.c.5)

            # (7.c.5.i) Verifica se o fornecedor é referenciado em outras coleções
            filtro = {"id_fornecedor": id_fornecedor}
            qtd_produtos = mongo.db["produtos"].count_documents(filtro)
            qtd_compras = mongo.db["compras"].count_documents(filtro)

            if qtd_produtos > 0 or qtd_compras > 0:
                print(f"\nAtenção: este fornecedor possui {qtd_produtos} produto(s) e "
                      f"{qtd_compras} compra(s) cadastrados.")
                if not confirmar("Deseja remover também esses documentos e os itens de compra ligados a eles?"):
                    print("O fornecedor não pode ser removido enquanto tiver documentos ligados a ele.")
                    return False

                # Remove na ordem certa: primeiro as coleções filhas, depois a mãe
                ids_compras = mongo.db["compras"].distinct("id_compra", filtro)
                ids_produtos = mongo.db["produtos"].distinct("id_produto", filtro)
                mongo.db["itens_compra"].delete_many({"$or": [
                    {"id_compra": {"$in": ids_compras}},
                    {"id_produto": {"$in": ids_produtos}},
                ]})
                mongo.db["compras"].delete_many(filtro)
                mongo.db["produtos"].delete_many(filtro)

            mongo.db["fornecedores"].delete_one(filtro)

        print("\nFornecedor removido com sucesso:")
        print(fornecedor.to_string())
        return True

    # ------------------------------------------------------------------
    # Funções de apoio
    # ------------------------------------------------------------------
    def existe_cnpj(self, mongo: MongoQueries, cnpj: str) -> bool:
        return mongo.db["fornecedores"].count_documents({"cnpj": cnpj}) > 0

    def _ler_cnpj(self) -> str:
        while True:
            cnpj = input("CNPJ (somente números): ").strip()
            cnpj = "".join(c for c in cnpj if c.isdigit())
            if len(cnpj) == 14:
                return cnpj
            print("O CNPJ deve ter 14 dígitos.")

    @staticmethod
    def de_documento(doc: dict) -> Fornecedor:
        """Transforma um documento da coleção fornecedores em objeto Fornecedor."""
        return Fornecedor(doc["id_fornecedor"], doc["razao_social"], doc["cnpj"],
                          doc.get("telefone"), doc.get("email"))

    def buscar(self, mongo: MongoQueries, id_fornecedor: int) -> Fornecedor:
        doc = mongo.db["fornecedores"].find_one({"id_fornecedor": id_fornecedor})
        return self.de_documento(doc) if doc else None
