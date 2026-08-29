from bindex import SimpleBTree
from sqlparser import execute
from table import get_row

tree = SimpleBTree(order=4)

with open("dados.db", "ab") as f:
    print(execute("dados.db", tree, f, "INSERT INTO users (nome, cidade) VALUES ('irandilson', 'quixada')"))
    print(execute("dados.db", tree, f, "INSERT INTO users (nome, cidade) VALUES ('maria', 'fortaleza')"))

print("select antes:", execute("dados.db", tree, None, "SELECT * FROM users WHERE cidade = 'quixada'"))

with open("dados.db", "ab") as f:
    print(execute("dados.db", tree, f, "UPDATE users SET cidade = 'sobral' WHERE _id = 'row_0_irandilson'"))

print("select depois do update:", execute("dados.db", tree, None, "SELECT * FROM users WHERE cidade = 'sobral'"))

with open("dados.db", "ab") as f:
    print(execute("dados.db", tree, f, "DELETE FROM users WHERE _id = 'row_1_maria'"))

print("get row1 depois do delete:", get_row("dados.db", tree, "row_1_maria"))