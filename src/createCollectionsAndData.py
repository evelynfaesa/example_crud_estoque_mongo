"""
Script de criação das coleções (edital, item 4).

Uso (executar de dentro da pasta src):
    python3 createCollectionsAndData.py            -> copia os dados das tabelas da C2 (Oracle)
    python3 createCollectionsAndData.py --exemplo  -> usa os dados de exemplo (máquina sem Oracle)

Passos:
    I.   Conecta ao Oracle (credenciais em conexion/passphrase/authentication.oracle)
    II.  Consulta cada uma das tabelas do projeto da C2
    III. Conecta ao MongoDB
    IV.  Cria uma coleção com o mesmo nome de cada tabela (apaga e recria se já existir)
    V.   Insere os registros da C2 como documentos nas coleções

Também cria índices únicos que fazem o papel das chaves primárias e do UNIQUE do CNPJ.
"""
import sys
from datetime import date, datetime

from pymongo import ASCENDING

from conexion.mongo_queries import MongoQueries

LIST_OF_COLLECTIONS = ["fornecedores", "produtos", "compras", "itens_compra"]

# Chaves primárias (e únicas) de cada coleção, iguais às da C2
INDICES_UNICOS = {
    "fornecedores": [["id_fornecedor"], ["cnpj"]],
    "produtos": [["id_produto"]],
    "compras": [["id_compra"]],
    "itens_compra": [["id_compra", "id_produto"]],
}

# Índices das chaves estrangeiras, usados nos $lookup e nas verificações de remoção
INDICES_FK = {
    "produtos": ["id_fornecedor"],
    "compras": ["id_fornecedor"],
    "itens_compra": ["id_produto"],
}

# Tipo de cada campo, para os valores vindos do Oracle ficarem iguais aos do programa
CAMPOS_INTEIROS = {"id_fornecedor", "id_produto", "id_compra", "qtd_estoque", "estoque_minimo", "quantidade"}
CAMPOS_DECIMAIS = {"preco_custo", "preco_unitario"}


def create_collections(mongo: MongoQueries, drop_if_exists: bool = True):
    """Cria as coleções. Se já existirem e drop_if_exists for True, apaga e cria de novo."""
    existentes = mongo.db.list_collection_names()
    for collection in LIST_OF_COLLECTIONS:
        if collection in existentes:
            if not drop_if_exists:
                continue
            mongo.db.drop_collection(collection)
            print(f"  coleção {collection} apagada")
        mongo.db.create_collection(collection)
        for campos in INDICES_UNICOS[collection]:
            mongo.db[collection].create_index([(c, ASCENDING) for c in campos], unique=True)
        for campo in INDICES_FK.get(collection, []):
            mongo.db[collection].create_index([(campo, ASCENDING)])
        print(f"  coleção {collection} criada")


def converter(documento: dict) -> dict:
    """Ajusta os tipos de um registro vindo do Oracle (Decimal -> float, date -> datetime)."""
    convertido = {}
    for campo, valor in documento.items():
        if valor is None:
            convertido[campo] = None
        elif campo in CAMPOS_INTEIROS:
            convertido[campo] = int(valor)
        elif campo in CAMPOS_DECIMAIS:
            convertido[campo] = round(float(valor), 2)
        elif isinstance(valor, date) and not isinstance(valor, datetime):
            convertido[campo] = datetime(valor.year, valor.month, valor.day)
        elif isinstance(valor, str):
            convertido[campo] = valor.strip()   # CHAR(14) do CNPJ pode vir com espaços
        else:
            convertido[campo] = valor
    return convertido


def extrair_do_oracle() -> dict:
    """Passos I e II: lê todas as tabelas da C2 no Oracle."""
    from conexion.oracle_queries import OracleQueries   # só precisa do cx_Oracle/oracledb neste modo

    dados = {}
    with OracleQueries() as oracle:
        for tabela in LIST_OF_COLLECTIONS:
            linhas = oracle.query(f"SELECT * FROM {tabela}")
            dados[tabela] = [converter(linha) for linha in linhas]
            print(f"  {len(linhas)} registro(s) lidos da tabela {tabela.upper()}")
    return dados


def inserir_documentos(mongo: MongoQueries, dados: dict):
    """Passo V: insere os registros como documentos (cópia, para não alterar os originais)."""
    for collection in LIST_OF_COLLECTIONS:
        documentos = [dict(d) for d in dados.get(collection, [])]
        if documentos:
            mongo.db[collection].insert_many(documentos)
        print(f"  {len(documentos)} documento(s) inseridos em {collection}")


def main():
    usar_exemplo = "--exemplo" in sys.argv

    if usar_exemplo:
        from utils.dados_exemplo import DADOS
        print("Usando os dados de exemplo (sem Oracle).")
        dados = DADOS
    else:
        print("Lendo as tabelas da C2 no Oracle...")
        try:
            dados = extrair_do_oracle()
        except Exception as erro:
            print(f"\nNão foi possível ler os dados do Oracle: {erro}")
            print("Confira o arquivo conexion/passphrase/authentication.oracle e se o Oracle está ativo,")
            print("ou rode com --exemplo")
            print("para criar as coleções com os dados de exemplo.")
            sys.exit(1)

    print("Criando as coleções no MongoDB...")
    with MongoQueries() as mongo:
        create_collections(mongo, drop_if_exists=True)
        inserir_documentos(mongo, dados)
    print("Concluído.")


if __name__ == "__main__":
    main()
