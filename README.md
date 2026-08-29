# meubanco

Um banco de dados construído do zero, em Python, como projeto de aprendizado — o objetivo não é competir com Postgres ou SQLite, e sim entender **por baixo dos panos** como um SGBD real funciona: como os dados viram bytes em disco, como um índice acelera busca, como um WAL garante que nada se perde numa queda de energia, e como um `SELECT` em texto vira uma operação executada de verdade.

## O que já funciona

- **Storage binário append-only** — cada escrita vira um registro novo no fim do arquivo, nunca sobrescreve no meio.
- **Índice hash em memória** — busca O(1) por chave, mapeando chave → offset no arquivo.
- **Índice B-tree** — busca O(log n) e `range_query`, com suporte a persistência em disco (sobrevive a um restart).
- **Delete via tombstone + compactação** — como o arquivo é append-only, deletar grava uma marca especial; a compactação depois reescreve só os registros válidos.
- **Write-Ahead Log (WAL)** — toda operação é registrada como intenção antes de ser aplicada, com replay automático em caso de recuperação.
- **Camada de tabelas** — linhas armazenadas como JSON serializado em cima do motor chave-valor.
- **Parser SQL mínimo** — interpreta comandos de texto real:
  - `INSERT INTO tabela (campo1, campo2) VALUES (val1, val2)`
  - `SELECT * FROM tabela WHERE campo = valor`
  - `SELECT * FROM tabela WHERE campo1 > valor1 AND campo2 = valor2`
  - `SELECT * FROM tabela WHERE campo1 = valor1 OR campo2 < valor2`
  - `UPDATE tabela SET campo = valor WHERE _id = row_id`
  - `DELETE FROM tabela WHERE _id = row_id`

## Como rodar

\`\`\`bash
git clone https://github.com/SEU_USUARIO/meubanco.git
cd meubanco
python3 main.py
\`\`\`

Exemplo de uso direto via SQL:

\`\`\`python
from bindex import SimpleBTree
from sqlparser import execute

tree = SimpleBTree(order=4)

with open("dados.db", "ab") as f:
    execute("dados.db", tree, f, "INSERT INTO users (nome, cidade, idade) VALUES ('irandilson', 'quixada', '23')")

resultado = execute("dados.db", tree, None, "SELECT * FROM users WHERE cidade = 'quixada'")
print(resultado)
\`\`\`

## Arquitetura

O projeto é organizado em camadas — cada uma só conversa com a de baixo, nunca pula uma etapa:

\`\`\`
main.py
   |
   v
sqlparser.py   (interpreta texto SQL, decide o que executar)
   |
   v
table.py       (linhas como JSON, orquestra WAL + storage + indice)
   |
   +----> storage.py   (bytes no disco, append-only)
   +----> bindex.py     (indice B-tree, busca e range query)
   +----> wal.py         (log de intencao, recuperacao de crash)
\`\`\`

### Fluxo de um INSERT

1. `sqlparser.execute()` reconhece o comando via regex e extrai tabela/campos/valores
2. `table.insert()` grava a intenção no WAL (`wal.wal_append`)
3. grava os bytes de verdade no arquivo (`storage.write_record`)
4. atualiza o índice em memória (`bindex.SimpleBTree.insert`)

### Fluxo de um SELECT

1. `sqlparser.execute()` reconhece `SELECT ... WHERE`, separa as condições (`AND`/`OR`)
2. `table.select_advanced()` varre o arquivo inteiro (`storage.read_all_records`) e filtra — é um full table scan, porque só o `_id` tem índice B-tree

### Formato de cada registro no disco

\`\`\`
[4 bytes: tamanho da chave] [4 bytes: tamanho do valor] [chave em UTF-8] [valor em UTF-8]
\`\`\`

## O que NÃO tem (por design — é um projeto didático)

- Concorrência: assume um único processo acessando o arquivo por vez
- Query planner/otimizador: o SQL vira execução direta via regex, sem escolha de estratégia
- Joins entre tabelas
- Schema fixo e tipos validados (tudo é guardado como JSON solto)
- Constraints (chave estrangeira, `NOT NULL`, `UNIQUE`)
- Índice em colunas além de `_id`
- Transações agrupando múltiplas operações (`BEGIN`/`COMMIT`/`ROLLBACK`)

## Roadmap

- [x] Storage binário append-only
- [x] Índice hash em memória
- [x] Delete + compactação
- [x] Índice B-tree com range query
- [x] Persistência do índice B-tree em disco
- [x] WAL com recuperação de crash
- [x] Camada de tabelas (JSON sobre KV)
- [x] Parser SQL mínimo (INSERT/SELECT/UPDATE/DELETE)
- [x] WHERE com `>`, `<`, `AND`, `OR`
- [ ] Índice em colunas além de `_id`
- [ ] Transações multi-operação (`BEGIN`/`COMMIT`/`ROLLBACK`)
- [ ] Joins entre tabelas
- [ ] Controle de concorrência

## Estrutura dos arquivos

| Arquivo         | Responsabilidade                                      |
|-----------------|---------------------------------------------------------|
| `storage.py`    | Leitura/escrita binária em disco, tombstones, compactação |
| `bindex.py`     | Índice B-tree (busca exata e por faixa), persistência    |
| `wal.py`        | Write-Ahead Log e recuperação                            |
| `table.py`      | Camada de tabelas, orquestra WAL + storage + índice       |
| `sqlparser.py`  | Interpretador de comandos SQL em texto                    |
| `main.py`       | Ponto de entrada / exemplos de uso                         |

## Por que este projeto existe

Feito como exercício prático pra entender, na mão, decisões que todo SGBD real precisa tomar: como serializar dados em bytes, por que bancos usam append-only em vez de sobrescrever, como um índice transforma busca linear em busca rápida, e por que um WAL é o que garante que um "commit" realmente signifique alguma coisa mesmo se o processo cair no meio.
