"""Dados de exemplo, os mesmos do arquivo SQL/inserir_dados_exemplo.sql da C2.

Usados pelo createCollectionsAndData.py com a opção --exemplo, para testar o
sistema em uma máquina sem Oracle. Alguns produtos já estão abaixo do estoque
mínimo, para aparecerem no relatório de estoque baixo.
"""
from datetime import datetime

FORNECEDORES = [
    {"id_fornecedor": 1, "razao_social": "Distribuidora Capixaba de Alimentos LTDA", "cnpj": "12345678000101",
     "telefone": "2733451200", "email": "vendas@capixabaalimentos.com.br"},
    {"id_fornecedor": 2, "razao_social": "Limpeza Total Produtos de Higiene ME", "cnpj": "23456789000102",
     "telefone": "2799881234", "email": "comercial@limpezatotal.com.br"},
    {"id_fornecedor": 3, "razao_social": "Bebidas Serra Azul S.A.", "cnpj": "34567890000103",
     "telefone": "2733216500", "email": "pedidos@serraazul.com.br"},
    {"id_fornecedor": 4, "razao_social": "Papelaria e Embalagens Cariacica LTDA", "cnpj": "45678901000104",
     "telefone": "2733367711", "email": "vendas@embalagenscariacica.com.br"},
    {"id_fornecedor": 5, "razao_social": "Hortifruti Montanhas Capixabas LTDA", "cnpj": "56789012000105",
     "telefone": "2832541090", "email": None},
]

# (id, nome, categoria, unidade, preco_custo, qtd_estoque, estoque_minimo, id_fornecedor)
_PRODUTOS = [
    (1, "Arroz Tipo 1 5kg", "Alimentos", "PCT", 22.90, 120, 50, 1),
    (2, "Feijão Preto 1kg", "Alimentos", "PCT", 7.50, 18, 40, 1),             # estoque baixo
    (3, "Café Torrado 500g", "Alimentos", "PCT", 16.40, 12, 25, 1),           # estoque baixo
    (4, "Detergente Neutro 500ml", "Limpeza", "UN", 1.90, 200, 80, 2),
    (5, "Água Sanitária 2L", "Limpeza", "UN", 4.30, 22, 50, 2),               # estoque baixo
    (6, "Sabão em Pó 1kg", "Limpeza", "CX", 11.70, 45, 40, 2),
    (7, "Refrigerante Cola 2L", "Bebidas", "UN", 5.60, 150, 60, 3),
    (8, "Água Mineral 500ml (fardo 12)", "Bebidas", "FD", 10.20, 8, 30, 3),   # estoque baixo
    (9, "Suco de Uva Integral 1L", "Bebidas", "UN", 9.90, 35, 20, 3),
    (10, "Caixa de Papelão Média", "Embalagens", "UN", 2.10, 300, 100, 4),
    (11, "Fita Adesiva 48mm", "Embalagens", "RL", 3.80, 15, 40, 4),           # estoque baixo
    (12, "Banana Prata", "Hortifruti", "KG", 3.50, 40, 20, 5),
]
PRODUTOS = [
    {"id_produto": p[0], "nome": p[1], "categoria": p[2], "unidade_medida": p[3], "preco_custo": p[4],
     "qtd_estoque": p[5], "estoque_minimo": p[6], "id_fornecedor": p[7]}
    for p in _PRODUTOS
]

# (id, data, id_fornecedor)
_COMPRAS = [
    (1, "05/08/2026", 1), (2, "03/09/2026", 2), (3, "11/09/2026", 3), (4, "22/09/2026", 4),
    (5, "25/09/2026", 5), (6, "01/10/2026", 1), (7, "08/10/2026", 3), (8, "20/10/2026", 2),
]
COMPRAS = [
    {"id_compra": c[0], "data_compra": datetime.strptime(c[1], "%d/%m/%Y"), "id_fornecedor": c[2]}
    for c in _COMPRAS
]

# (id_compra, id_produto, quantidade, preco_unitario)
# Cada compra só tem produtos do mesmo fornecedor da compra.
_ITENS = [
    (1, 1, 100, 22.50), (1, 2, 80, 7.30), (1, 3, 40, 16.00),
    (2, 4, 150, 1.85), (2, 5, 60, 4.20), (2, 6, 40, 11.50),
    (3, 7, 120, 5.40), (3, 8, 30, 10.00), (3, 9, 30, 9.80),
    (4, 10, 250, 2.05), (4, 11, 50, 3.70),
    (5, 12, 60, 3.40),
    (6, 1, 40, 22.90), (6, 3, 20, 16.40),
    (7, 7, 80, 5.60), (7, 9, 15, 9.90),
    (8, 4, 100, 1.90), (8, 6, 25, 11.70),
]
ITENS_COMPRA = [
    {"id_compra": i[0], "id_produto": i[1], "quantidade": i[2], "preco_unitario": i[3]}
    for i in _ITENS
]

DADOS = {
    "fornecedores": FORNECEDORES,
    "produtos": PRODUTOS,
    "compras": COMPRAS,
    "itens_compra": ITENS_COMPRA,
}
