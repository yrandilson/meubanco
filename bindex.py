import bisect
import pickle

class BTreeNode:
    def __init__(self, leaf=True):
        self.keys = []
        self.values = []
        self.children = []
        self.leaf = leaf

class SimpleBTree:
    def __init__(self, order=4):
        self.root = BTreeNode()
        self.order = order

    def insert(self, key, value):
        root = self.root
        if len(root.keys) >= self.order:
            new_root = BTreeNode(leaf=False)
            new_root.children.append(root)
            self._split_child(new_root, 0)
            self.root = new_root
        self._insert_non_full(self.root, key, value)

    def _insert_non_full(self, node, key, value):
        if node.leaf:
            pos = bisect.bisect_left(node.keys, key)
            if pos < len(node.keys) and node.keys[pos] == key:
                node.values[pos] = value
                return
            node.keys.insert(pos, key)
            node.values.insert(pos, value)
        else:
            pos = bisect.bisect_right(node.keys, key)
            if pos < len(node.keys) and node.keys[pos] == key:
                node.values[pos] = value
                return
            if len(node.children[pos].keys) >= self.order:
                self._split_child(node, pos)
                if key > node.keys[pos]:
                    pos += 1
            self._insert_non_full(node.children[pos], key, value)

    def _split_child(self, parent, i):
        order = self.order
        child = parent.children[i]
        mid = order // 2
        new_node = BTreeNode(leaf=child.leaf)
        new_node.keys = child.keys[mid+1:]
        new_node.values = child.values[mid+1:]
        if not child.leaf:
            new_node.children = child.children[mid+1:]
            child.children = child.children[:mid+1]
        up_key, up_value = child.keys[mid], child.values[mid]
        child.keys = child.keys[:mid]
        child.values = child.values[:mid]
        parent.keys.insert(i, up_key)
        parent.values.insert(i, up_value)
        parent.children.insert(i+1, new_node)

    def search(self, key):
        return self._search(self.root, key)

    def _search(self, node, key):
        pos = bisect.bisect_left(node.keys, key)
        if pos < len(node.keys) and node.keys[pos] == key:
            return node.values[pos]
        if node.leaf:
            return None
        return self._search(node.children[pos], key)

    def range_query(self, low, high):
        result = []
        self._range(self.root, low, high, result)
        return result

    def _range(self, node, low, high, result):
        for i, k in enumerate(node.keys):
            if not node.leaf and k >= low:
                self._range(node.children[i], low, high, result)
            if low <= k <= high:
                result.append((k, node.values[i]))
        if not node.leaf and (not node.keys or node.keys[-1] < high):
            self._range(node.children[-1], low, high, result)

    def save(self, path):
        with open(path, "wb") as f:
            pickle.dump(self.root, f)

    def load(self, path):
        with open(path, "rb") as f:
            self.root = pickle.load(f)