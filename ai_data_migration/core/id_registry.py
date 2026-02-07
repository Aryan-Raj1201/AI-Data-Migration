import uuid
import hashlib

def stable_uuid(namespace: str, key: str) -> str:
    # deterministic UUID from namespace + key
    raw = (namespace + "|" + key).encode("utf-8")
    h = hashlib.sha1(raw).hexdigest()
    # format into UUID-like string deterministically
    return str(uuid.UUID(h[:32]))

class IdRegistry:
    def __init__(self, deterministic: bool, namespace: str):
        self.deterministic = deterministic
        self.namespace = namespace
        self.customer = {}  # cust_id -> uuid
        self.order = {}     # order_id -> uuid

    def customer_uuid(self, cust_id: int) -> str:
        if cust_id in self.customer:
            return self.customer[cust_id]
        u = stable_uuid(self.namespace, f"customer:{cust_id}") if self.deterministic else str(uuid.uuid4())
        self.customer[cust_id] = u
        return u

    def order_uuid(self, order_id: int) -> str:
        if order_id in self.order:
            return self.order[order_id]
        u = stable_uuid(self.namespace, f"order:{order_id}") if self.deterministic else str(uuid.uuid4())
        self.order[order_id] = u
        return u

    def to_dict(self):
        return {"customers": self.customer, "orders": self.order}
