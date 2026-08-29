import re
from table import insert, select_advanced, get_row, update_row, delete_row

_counter = {"n": 0}

_OP_PATTERN = r"(>=|<=|!=|>|<|=)"
_COND_PATTERN = rf"(\w+)\s*{_OP_PATTERN}\s*['\"]?([\w.]+)['\"]?"

def _parse_conditions(where_clause: str):
    """Aceita 1 ou 2 condicoes separadas por AND/OR. Ex:
    idade > 20
    cidade = 'quixada' AND idade >= 18
    """
    logic = "AND"
    if re.search(r"\bOR\b", where_clause, re.IGNORECASE):
        logic = "OR"
        parts = re.split(r"\bOR\b", where_clause, flags=re.IGNORECASE)
    else:
        parts = re.split(r"\bAND\b", where_clause, flags=re.IGNORECASE)

    conditions = []
    for part in parts:
        m = re.match(_COND_PATTERN, part.strip())
        if not m:
            return None, None
        field, op, value = m.groups()
        conditions.append((field, op, value))
    return conditions, logic

def execute(path, tree, wal_file, sql: str):
    sql = sql.strip().rstrip(";")

    m = re.match(r"INSERT INTO (\w+) \((.*?)\) VALUES \((.*?)\)", sql, re.IGNORECASE)
    if m:
        _, fields, values = m.groups()
        fields = [f.strip() for f in fields.split(",")]
        values = [v.strip().strip("'\"") for v in values.split(",")]
        row = dict(zip(fields, values))
        row_id = f"row_{_counter['n']}_{values[0]}"
        _counter["n"] += 1
        insert(path, tree, wal_file, row_id, row)
        return f"1 linha inserida (id={row_id})"

    m = re.match(r"SELECT \* FROM (\w+) WHERE (.+)", sql, re.IGNORECASE)
    if m:
        _, where_clause = m.groups()
        conditions, logic = _parse_conditions(where_clause)
        if conditions is None:
            return f"WHERE nao reconhecido: {where_clause}"
        return select_advanced(path, conditions, logic)

    m = re.match(r"UPDATE \w+ SET (\w+) = ['\"]?([\w]+)['\"]? WHERE _id = ['\"]?([\w]+)['\"]?", sql, re.IGNORECASE)
    if m:
        field, value, row_id = m.groups()
        ok = update_row(path, tree, wal_file, row_id, {field: value})
        return "1 linha atualizada" if ok else "linha nao encontrada"

    m = re.match(r"DELETE FROM \w+ WHERE _id = ['\"]?([\w]+)['\"]?", sql, re.IGNORECASE)
    if m:
        row_id = m.group(1)
        delete_row(path, tree, wal_file, row_id)
        return "1 linha deletada"

    return f"comando nao reconhecido: {sql}"