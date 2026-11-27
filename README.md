# Sistema de Controle de Estoque (MongoDB)

Trabalho C3 da disciplina **Banco de Dados** (Faesa, 2026/2), orientado pelo professor **Howard Roatti**.

Aplicação de console em Python integrada ao banco de dados não relacional **MongoDB**, com controle de
fornecedores, produtos, compras e itens de compra, e relatórios de quantidade comprada, itens de compra
e estoque baixo.

Este projeto é a continuação da C2 ([Sistema-de-Controle-de-Estoque---BD](https://github.com/evelynfaesa/Sistema-de-Controle-de-Estoque---BD)),
que usava Oracle. As tabelas da C2 viraram coleções com o mesmo nome e os mesmos campos, e os comandos SQL
foram substituídos por comandos do MongoDB executados com a biblioteca `pymongo`.

**Vídeo demonstrativo:** _(adicionar o link do vídeo aqui)_

## Integrantes

| Nome | GitHub |
|---|---|
| Evelyn Constantino Bandeira | evelynfaesa |
| Graciellen Reis Fagundes | graciellyfagundess |
| Micaellen Reis Fagundes | micafagundesfaesa |

## Funcionalidades

- **Splash screen** com o nome do sistema, o total de documentos de cada coleção (`count_documents`),
  os integrantes do grupo e os dados da disciplina.
- **Relatórios:**
  1. Quantidade comprada por produto: agrupamento com `$group`.
  2. Itens de compra: junção das coleções `itens_compra`, `compras`, `fornecedores` e `produtos` com `$lookup`.
  3. Produtos com estoque baixo: filtro com `$expr` e junção com o fornecedor.
- **Inserir, remover e atualizar** documentos de fornecedores, produtos, compras e itens de compra.
- **Estoque automático:** inserir, alterar ou remover um item de compra ajusta a quantidade em estoque do produto.
- **Integridade na remoção:** ao remover um documento referenciado em outra coleção, o sistema avisa
  e pergunta se deseja remover também os documentos dependentes.

## Modelo relacional

O diagrama relacional está em [`diagrams/diagrama_relacional.png`](diagrams/diagrama_relacional.png).

```mermaid
erDiagram
    FORNECEDORES ||--o{ PRODUTOS : "fornece"
    FORNECEDORES ||--o{ COMPRAS : "recebe pedidos de compra"
    COMPRAS ||--|{ ITENS_COMPRA : "contem"
    PRODUTOS ||--o{ ITENS_COMPRA : "e comprado em"

    FORNECEDORES {
        NUMBER id_fornecedor PK "obrigatorio"
        VARCHAR2 razao_social "obrigatorio, ate 100"
        CHAR cnpj UK "obrigatorio, 14 digitos"
        VARCHAR2 telefone "opcional, ate 15"
        VARCHAR2 email "opcional, ate 100"
    }

    PRODUTOS {
        NUMBER id_produto PK "obrigatorio"
        VARCHAR2 nome "obrigatorio, ate 100"
        VARCHAR2 categoria "obrigatorio, ate 50"
        VARCHAR2 unidade_medida "obrigatorio, ate 10"
        NUMBER preco_custo "obrigatorio, 10,2, maior que 0"
        NUMBER qtd_estoque "obrigatorio, padrao 0, maior ou igual a 0"
        NUMBER estoque_minimo "obrigatorio, maior ou igual a 0"
        NUMBER id_fornecedor FK "obrigatorio"
    }

    COMPRAS {
        NUMBER id_compra PK "obrigatorio"
        DATE data_compra "obrigatorio"
        NUMBER id_fornecedor FK "obrigatorio"
    }

    ITENS_COMPRA {
        NUMBER id_compra PK, FK "obrigatorio"
        NUMBER id_produto PK, FK "obrigatorio"
        NUMBER quantidade "obrigatorio, maior que 0"
        NUMBER preco_unitario "obrigatorio, 10,2, maior que 0"
    }
```

### Como o modelo foi levado para o MongoDB

- **Tabelas viram coleções** com o mesmo nome: `fornecedores`, `produtos`, `compras` e `itens_compra`.
  Cada registro é um documento com os mesmos campos da tabela.
- **Chaves primárias:** índices únicos em `id_fornecedor`, `id_produto`, `id_compra` e no par
  (`id_compra`, `id_produto`). O CNPJ também tem índice único.
- **Chaves estrangeiras:** o documento guarda o código do documento relacionado (por exemplo,
  `id_fornecedor` em `produtos`). A junção é feita com `$lookup`.
- **Sequences:** o próximo código é o maior código existente na coleção mais 1.

## Estrutura do repositório

```
.
├── README.md
├── requirements.txt
├── diagrams/
│   └── diagrama_relacional.png
└── src/
    ├── createCollectionsAndData.py  # script de criação das coleções (copia os dados da C2)
    ├── principal.py                 # programa principal (menus)
    ├── conexion/
    │   ├── mongo_queries.py         # conexão com o MongoDB
    │   ├── oracle_queries.py        # conexão com o Oracle (usada só pelo script de criação)
    │   └── passphrase/
    │       ├── authentication.mongo  # usuário e senha do MongoDB
    │       └── authentication.oracle # usuário e senha do Oracle
    ├── model/                       # classes das entidades
    ├── controller/                  # inserir, atualizar e remover documentos
    ├── reports/                     # consultas (pipelines de agregação) e exibição dos relatórios
    └── utils/                       # menus, leitura de dados, splash screen e dados de exemplo
```

## Requisitos

- Linux (ambiente da VM da disciplina)
- Python 3.9 ou superior
- MongoDB em execução em `localhost:27017`
- Biblioteca Python `pymongo`
- Para copiar os dados da C2: Oracle em `localhost:1521` (SID `XE`) e a biblioteca `cx_Oracle`
  (já instalada na VM; em outra máquina pode ser usada a `oracledb`)

## Como executar (Linux)

**1. Clonar o repositório**

```bash
git clone https://github.com/evelynfaesa/example_crud_estoque_mongo.git
cd example_crud_estoque_mongo
```

**2. Criar o ambiente virtual e instalar as dependências**

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
```

A opção `--system-site-packages` deixa o ambiente virtual usar o `cx_Oracle` que já está instalado na VM.

**3. Conferir se o MongoDB está em execução**

```bash
sudo systemctl start mongod
sudo systemctl status mongod
```

**4. Configurar o usuário do MongoDB**

O arquivo `src/conexion/passphrase/authentication.mongo` guarda o usuário e a senha no formato
`usuario,senha`. Ele já vem com o usuário da VM da disciplina (`labdatabase`). Se o seu MongoDB não
exigir senha, o programa percebe isso sozinho e conecta sem autenticação.

**5. Criar as coleções**

Execute os comandos de dentro da pasta `src`. Há duas formas:

*a) Copiando os dados da C2 (Oracle).* As tabelas da C2 precisam existir no Oracle. O usuário e a senha
do Oracle ficam no arquivo `src/conexion/passphrase/authentication.oracle` (formato `usuario,senha`, já
preenchido com o usuário da VM). A conexão usa `localhost:1521`, SID `XE`, como no projeto de exemplo.

```bash
cd src
python3 createCollectionsAndData.py
```

*b) Sem Oracle, com os dados de exemplo* (os mesmos do `inserir_dados_exemplo.sql` da C2):

```bash
cd src
python3 createCollectionsAndData.py --exemplo
```

Nos dois casos, as coleções que já existirem são apagadas e criadas de novo.

**6. Executar o programa**

```bash
python3 principal.py
```

## Como usar

1. Ao iniciar, a **splash screen** mostra o total de documentos de cada coleção. Pressione Enter para continuar.
2. No **menu principal**, escolha uma opção digitando o número:
   `1` Relatórios, `2` Inserir, `3` Remover, `4` Atualizar, `5` Sair.
3. Em **Relatórios**, escolha um dos três relatórios; `0` volta ao menu principal.
4. Em **Inserir, Remover e Atualizar**, escolha a coleção (fornecedores, produtos, compras ou itens de compra).
   - *Inserir:* informe cada campo solicitado.
   - *Remover:* o sistema lista os documentos, você informa o código e confirma. Se responder "Não"
     na confirmação, volta ao menu principal.
   - *Atualizar:* o sistema lista os documentos, você informa o código e digita os novos valores
     (Enter mantém o valor atual); o documento atualizado é exibido ao final.
5. Depois de cada operação, o sistema pergunta se deseja continuar (`S`/`N`):
   `S` volta ao menu de coleções da mesma ação; `N` volta ao menu principal.

### Ordem recomendada para o primeiro uso

Como existem dependências entre as coleções, cadastre nesta ordem:
**fornecedor → produto → compra → item de compra**.

## Regras de negócio

- O CNPJ do fornecedor é único e tem 14 dígitos.
- Todo produto pertence a um fornecedor, e uma compra só aceita itens de produtos do fornecedor da compra.
- Preços e quantidades de itens devem ser maiores que zero; o estoque nunca fica negativo.
- Um produto aparece uma única vez em cada compra.
- As consultas e alterações são escritas diretamente com os comandos do MongoDB (`find`, `insert_one`,
  `update_one`, `delete_many`, `aggregate` etc.), sem bibliotecas que montem as consultas, conforme o edital.
