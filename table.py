import json
import struct
from storage import write_record, read_all_records, TOMBSTONE
from wal import wal_append
from bindex import SimpleBTree

def insert(path, tree: SimpleBTree, file, row_id: str, row: dict, wal_path="wal.log"):
    wal_append(wal_path, "insert", row_id, row)
    offset = file.tell()
    value = json.dumps(row)
    write_record(file, row_id, value)
    tree.insert(row_id, offset)

def get_row(path, tree: SimpleBTree, row_id: str):
    offset = tree.search(row_id)
    if offset is None:
        return None
    with open(path, "rb") as f:
        f.seek(offset)
        header = f.read(8)
        key_len, val_len = struct.unpack("II", header)
        f.read(key_len)
        value = f.read(val_len).decode("utf-8")
        if value == TOMBSTONE:
            return None
        row = json.loads(value)
        row["_id"] = row_id
        return row

def update_row(path, tree: SimpleBTree, file, row_id: str, changes: dict, wal_path="wal.log"):
    row = get_row(path, tree, row_id)
    if row is None:
        return False
    row.pop("_id", None)
    row.update(changes)
    wal_append(wal_path, "update", row_id, row)
    offset = file.tell()
    value = json.dumps(row)
    write_record(file, row_id, value)
    tree.insert(row_id, offset)
    return True

def delete_row(path, tree: SimpleBTree, file, row_id: str, wal_path="wal.log"):
    wal_append(wal_path, "delete", row_id, {})
    write_record(file, row_id, TOMBSTONE)
    if tree.search(row_id) is not None:
        tree.insert(row_id, None)

def select_where(path, field, value):
    """Compat: igualdade simples, mantido para quem ja usava."""
    return select_advanced(path, [(field, "=", value)], "AND")

def _cast(v):
    """Tenta converter pra numero, senao mantem string."""
    try:
        if "." in v:
            return float(v)
        return int(v)
    except ValueError:
        return v

def _match(row_value, op, cond_value):
    a = _cast(str(row_value))
    b = _cast(str(cond_value))
    try:
        if op == "=":
            return a == b
        if op == "!=":
            return a != b
        if op == ">":
            return a > b
        if op == "<":
            return a < b
        if op == ">=":
            return a >= b
        if op == "<=":
            return a <= b
    except TypeError:
        return False
    return False

def select_advanced(path, conditions, logic="AND"):
    """
    conditions: lista de tuplas (field, operador, valor)
    logic: "AND" ou "OR" entre as condicoes (nao mistura os dois no mesmo comando)
    Faz full scan (nao usa a B-tree, que so indexa _id) -- exatamente
    como um banco real faz quando a coluna filtrada nao tem indice.
    """
    results = []
    for row_id, raw_value in read_all_records(path):
        if raw_value == TOMBSTONE:
            continue
        try:
            row = json.loads(raw_value)
        except json.JSONDecodeError:
            continue
        checks = [_match(row.get(f), op, v) for f, op, v in conditions]
        if not checks:
            continue
        ok = all(checks) if logic == "AND" else any(checks)
        if ok:
            row["_id"] = row_id
            results.append(row)
    return results