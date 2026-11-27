import os
import pymongo
from pymongo.errors import OperationFailure
from urllib.parse import quote_plus

# Caminho do arquivo de credenciais, relativo a este módulo (não depende do
# diretório de onde o programa foi executado).
AUTH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "passphrase", "authentication.mongo")

# Código de erro do MongoDB para "Authentication failed".
AUTH_FAILED = 18


class MongoQueries:
    # Modo de conexão descoberto na primeira chamada a connect():
    # True = com usuário/senha, False = sem autenticação, None = ainda não testado.
    # É compartilhado entre todas as instâncias para não repetir o teste.
    _use_auth = None

    def __init__(self):
        self.host = "localhost"
        self.port = 27017
        self.service_name = 'labdatabase'
        self.user, self.passwd = self._read_credentials()

    def __del__(self):
        if hasattr(self, "mongo_client"):
            self.close()

    @staticmethod
    def _read_credentials():
        """Lê 'usuario,senha' do arquivo. Retorna (None, None) se não houver."""
        try:
            with open(AUTH_FILE, "r") as f:
                content = f.read().strip()
        except FileNotFoundError:
            return None, None
        if not content:
            return None, None
        user, passwd = content.split(',', 1)
        return user.strip(), passwd.strip()

    def _client(self, with_auth: bool) -> pymongo.MongoClient:
        if with_auth:
            uri = f"mongodb://{quote_plus(self.user)}:{quote_plus(self.passwd)}@{self.host}:{self.port}/"
        else:
            uri = f"mongodb://{self.host}:{self.port}/"
        return pymongo.MongoClient(uri, serverSelectionTimeoutMS=5000)

    def _detect_auth_mode(self) -> bool:
        """
        Descobre se o servidor exige autenticação.
        1) Tenta com as credenciais do arquivo (caso da VM do laboratório).
        2) Se a autenticação falhar, tenta sem credenciais (MongoDB local sem
           controle de acesso) e confirma que consegue ler o banco.
        """
        if not self.user:
            return False

        client = self._client(with_auth=True)
        try:
            client.admin.command("ping")
            return True
        except OperationFailure as auth_error:
            if auth_error.code != AUTH_FAILED:
                raise
            # Usuário não existe neste servidor: verifica se ele roda sem senha.
            no_auth = self._client(with_auth=False)
            try:
                no_auth[self.service_name].list_collection_names()
            except OperationFailure:
                # O servidor exige senha e a do arquivo está errada.
                raise auth_error
            finally:
                no_auth.close()
            return False
        finally:
            client.close()

    def connect(self):
        if MongoQueries._use_auth is None:
            MongoQueries._use_auth = self._detect_auth_mode()
        self.mongo_client = self._client(with_auth=MongoQueries._use_auth)
        self.db = self.mongo_client[self.service_name]
        return self

    def close(self):
        self.mongo_client.close()

    def next_id(self, collection: str, field: str) -> int:
        """
        Devolve o próximo código de uma coleção (maior código existente + 1).
        Faz o papel das sequences do Oracle usadas na C2.
        """
        ultimo = self.db[collection].find_one({}, {field: 1, "_id": 0}, sort=[(field, -1)])
        return (ultimo[field] + 1) if ultimo else 1

    # Permite usar "with MongoQueries() as mongo:", que conecta e fecha sozinho
    def __enter__(self):
        return self.connect()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
