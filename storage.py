import struct
import os

def write_record(file, key: str, value: str):
    key_bytes = key.encode("utf-8")
    value_bytes = value.encode("utf-8")
    header = struct.pack("II", len(key_bytes), len(value_bytes))
    file.write(header)
    file.write(key_bytes)
    file.write(value_bytes)
    file.flush()

def read_all_records(path):
    records = []
    with open(path, "rb") as f:
        while True:
            header = f.read(8)
            if not header:
                break
            key_len, val_len = struct.unpack("II", header)
            key = f.read(key_len).decode("utf-8")
            value = f.read(val_len).decode("utf-8")
            records.append((key, value))
    return records

def build_index(path):
    index = {}
    with open(path, "rb") as f:
        while True:
            offset = f.tell()
            header = f.read(8)
            if not header:
                break
            key_len, val_len = struct.unpack("II", header)
            key = f.read(key_len).decode("utf-8")
            f.read(val_len)
            index[key] = offset
    return index

def build_btree_index(path):
    from bindex import SimpleBTree
    tree = SimpleBTree(order=4)
    with open(path, "rb") as f:
        while True:
            offset = f.tell()
            header = f.read(8)
            if not header:
                break
            key_len, val_len = struct.unpack("II", header)
            key = f.read(key_len).decode("utf-8")
            f.read(val_len)
            tree.insert(key, offset)
    return tree

TOMBSTONE = "\0__DELETED__\0"

def delete(file, index, key):
    write_record(file, key, TOMBSTONE)
    index.pop(key, None)

def get(path, index, key):
    offset = index.get(key)
    if offset is None:
        return None
    with open(path, "rb") as f:
        f.seek(offset)
        header = f.read(8)
        key_len, val_len = struct.unpack("II", header)
        f.read(key_len)
        value = f.read(val_len).decode("utf-8")
        return None if value == TOMBSTONE else value

def compact(path):
    index = build_index(path)
    tmp_path = path + ".tmp"
    with open(tmp_path, "wb") as out:
        for key, offset in index.items():
            value = get(path, index, key)
            if value is not None:
                write_record(out, key, value)
    os.replace(tmp_path, path)