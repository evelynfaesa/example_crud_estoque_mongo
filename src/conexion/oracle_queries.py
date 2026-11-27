"""Conexão com o Oracle, usada apenas pelo createCollectionsAndData.py para copiar
os dados das tabelas da C2 para o MongoDB.

- Driver: usa o cx_Oracle (instalado na VM do laboratório); se não existir, usa o oracledb.
- Credenciais: arquivo conexion/passphrase/authentication.oracle, no formato usuario,senha
  (igual ao projeto de exemplo do professor).
- DSN: localhost:1521, SID XE (igual ao projeto de exemplo do professor).
"""
import os

try:
    import cx_Oracle as driver
except ImportError:
    try:
        import oracledb as driver
    except ImportError:
        raise ImportError("Nenhum driver do Oracle instalado (cx_Oracle ou oracledb).")

# Caminho do arquivo de credenciais, relativo a este módulo
AUTH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "passphrase", "authentication.oracle")


class OracleQueries:

    def __init__(self):
        self.host = "localhost"
        self.port = 1521
        self.service_name = "XEPDB1"
        self.sid = "XE"

        with open(AUTH_FILE, "r") as f:
            self.user, self.passwd = [parte.strip() for parte in f.read().strip().split(",", 1)]

        self.conn = None
        self.cursor = None

    def connectionString(self, in_container: bool = False) -> str:
        """Monta o DSN como no projeto do professor: SID 'XE' por padrão,
        ou o service name 'XEPDB1' quando in_container=True."""
        if in_container:
            return driver.makedsn(host=self.host, port=self.port, service_name=self.service_name)
        return driver.makedsn(host=self.host, port=self.port, sid=self.sid)

    def connect(self):
        self.conn = driver.connect(user=self.user, password=self.passwd, dsn=self.connectionString(in_container=True))
        self.cursor = self.conn.cursor()
        return self

    def close(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()

    def query(self, sql: str) -> list:
        """Executa uma consulta e devolve uma lista de dicionários {coluna_minuscula: valor}."""
        self.cursor.execute(sql)
        colunas = [c[0].lower() for c in self.cursor.description]
        return [dict(zip(colunas, linha)) for linha in self.cursor.fetchall()]

    def __enter__(self):
        return self.connect()

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
