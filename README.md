# Sistema de Controle de Estoque (MongoDB)

Trabalho C3 da disciplina **Banco de Dados** (FAESA, 2026/2), orientado pelo professor **Howard Roatti**.

Aplicação de console em Python integrada ao banco de dados não relacional **MongoDB**, com controle de
fornecedores, produtos, compras e itens de compra. É a continuação do projeto da C2
([Sistema-de-Controle-de-Estoque---BD](https://github.com/evelynfaesa/Sistema-de-Controle-de-Estoque---BD)),
que usava Oracle: as tabelas viraram coleções e as consultas SQL viraram comandos do MongoDB.

## Integrantes

| Nome | GitHub |
|---|---|
| Evelyn Constantino Bandeira | evelynfaesa |
| Graciellen Reis Fagundes | graciellyfagundess |
| Micaellen Reis Fagundes | micafagundesfaesa |

## Funcionalidades

- **Splash screen** com o nome do sistema, os integrantes, os dados da disciplina e a quantidade de
  documentos em cada coleção.
- **Relatórios:** um com agrupamento (sumarização) e um com junção de coleções (`$lookup`).
- **Inserir, atualizar e remover** documentos de fornecedores, produtos, compras e itens de compra.
- **Integridade na remoção:** ao remover um documento referenciado em outra coleção, o sistema avisa
  e pergunta se deseja remover também os documentos dependentes.

## Modelo relacional

O diagrama está em [diagrams/diagrama_relacional.png](diagrams/diagrama_relacional.png).

| Coleção | Campos | Chaves |
|---|---|---|
| fornecedores | id_fornecedor, razao_social, cnpj, telefone, email | PK id_fornecedor, UK cnpj |
| produtos | id_produto, nome, categoria, unidade_medida, preco_custo, qtd_estoque, estoque_minimo, id_fornecedor | PK id_produto, FK id_fornecedor |
| compras | id_compra, data_compra, id_fornecedor | PK id_compra, FK id_fornecedor |
| itens_compra | id_compra, id_produto, quantidade, preco_unitario | PK (id_compra, id_produto), FKs id_compra e id_produto |

Relacionamentos: um fornecedor fornece vários produtos e recebe várias compras; uma compra tem um ou
mais itens; um produto pode aparecer em vários itens de compra.

## Como executar no Linux (máquina virtual do laboratório)

### 1. Pré-requisitos

- Python 3 com as bibliotecas `pymongo`, `pandas` e `cx_Oracle`
- Docker, com as imagens `mongo:4.4` e `gvenzl/oracle-xe:21-slim-faststart`
  (já disponíveis na máquina virtual do laboratório)

### 2. Ligar o MongoDB e o Oracle pelo Docker

MongoDB na porta 27017:

```shell
docker run -d --name mongodb -p 27017:27017 mongo:4.4
```

Oracle na porta 1521, já criando o usuário `labdatabase` no serviço `XEPDB1`
(o mesmo usuário e senha do arquivo `src/conexion/passphrase/authentication.oracle`):

```shell
docker run -d --name oracle -p 1521:1521 -e ORACLE_PASSWORD=labDatabase2022 -e APP_USER=labdatabase -e APP_USER_PASSWORD=labDatabase2022 gvenzl/oracle-xe:21-slim-faststart
```

O Oracle leva de 1 a 3 minutos para ligar. Acompanhe com o comando abaixo e espere aparecer
`DATABASE IS READY TO USE!` (depois saia com Ctrl + C):

```shell
docker logs -f oracle
```

Se os containers já existirem (por exemplo, depois de reiniciar a máquina), basta ligá-los:

```shell
docker start mongodb oracle
```

### 3. Criar as tabelas da C2 no Oracle

Baixe o repositório da C2
([Sistema-de-Controle-de-Estoque---BD](https://github.com/evelynfaesa/Sistema-de-Controle-de-Estoque---BD))
dentro de `~/Workspace` e execute os dois scripts SQL dentro do container do Oracle.
A variável `NLS_LANG` evita erro nos nomes com acento.

```shell
cd ~/Workspace
docker cp Sistema-de-Controle-de-Estoque---BD-*/SQL/criar_tabelas.sql oracle:/tmp/
docker cp Sistema-de-Controle-de-Estoque---BD-*/SQL/inserir_dados_exemplo.sql oracle:/tmp/
printf 'exit\n' | docker exec -i -e NLS_LANG=.AL32UTF8 oracle sqlplus -s labdatabase/labDatabase2022@localhost/XEPDB1 @/tmp/criar_tabelas.sql
printf 'exit\n' | docker exec -i -e NLS_LANG=.AL32UTF8 oracle sqlplus -s labdatabase/labDatabase2022@localhost/XEPDB1 @/tmp/inserir_dados_exemplo.sql
```

### 4. Baixar o projeto

```shell
cd ~/Workspace
git clone https://github.com/evelynfaesa/example_crud_estoque_mongo.git
cd example_crud_estoque_mongo
```

### 5. Ativar o ambiente Python e conferir as bibliotecas

```shell
source ~/Workspace/.venv/bin/activate
pip list | grep -i -E "pymongo|oracle|pandas"
```

Se faltar alguma biblioteca:

```shell
pip install pymongo pandas cx_Oracle
```

### 6. Conferir se o MongoDB está ligado

```shell
python -c "import pymongo; print(pymongo.MongoClient('localhost', 27017, serverSelectionTimeoutMS=3000).server_info()['version'])"
```

Se aparecer um número de versão, o MongoDB está funcionando. Se aparecer `Connection refused`,
ligue o container com `docker start mongodb`.

### 7. Criar as coleções

Lendo as tabelas do Oracle da C2 e copiando os registros para o MongoDB:

```shell
cd src
python createCollectionsAndData.py
```

Sem Oracle disponível, usando os dados de exemplo:

```shell
cd src
python createCollectionsAndData.py --exemplo
```

O script apaga e recria as coleções `fornecedores`, `produtos`, `compras` e `itens_compra`.
Com os dados da C2, devem ser lidos 5 fornecedores, 12 produtos, 8 compras e 18 itens de compra.

### 8. Executar o sistema

```shell
python principal.py
```

## Organização

- [diagrams](diagrams): diagrama relacional do sistema
- [src](src): código do sistema
  - [conexion](src/conexion): conexão com o MongoDB e com o Oracle
  - [controller](src/controller): classes que inserem, atualizam e removem documentos de cada coleção
  - [model](src/model): classes que representam as entidades do diagrama
  - [reports](src/reports): relatórios do sistema
  - [utils](src/utils): menus e splash screen
  - [createCollectionsAndData.py](src/createCollectionsAndData.py): cria as coleções e os documentos
  - [principal.py](src/principal.py): ponto de entrada do sistema, com o menu principal

## Bibliotecas utilizadas

- `pymongo`: comunicação com o MongoDB
- `pandas`: exibição dos resultados em tabela
- `cx_Oracle`: leitura das tabelas do Oracle no script de criação das coleções

## Vídeo demonstrativo

[Link do vídeo](https://youtu.be/NcVyrtrrQmA?is=3JFoOLjJsPovJIIW))
