import json

def wal_append(wal_path, op: str, row_id: str, row: dict):
    entry = json.dumps({"op": op, "row_id": row_id, "row": row})
    with open(wal_path, "a") as f:
        f.write(entry + "\n")
        f.flush()

def wal_replay(wal_path, apply_fn):
    try:
        with open(wal_path, "r") as f:
            for line in f:
                entry = json.loads(line)
                apply_fn(entry["op"], entry["row_id"], entry["row"])
    except FileNotFoundError:
        pass

def wal_clear(wal_path):
    open(wal_path, "w").close()