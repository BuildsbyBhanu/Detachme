import json
import uuid
from sqlalchemy.types import String, TypeDecorator


class UUID(TypeDecorator):
    """
    A UUID type that works with both PostgreSQL and SQLite.
    Stores as string (char(36)) in SQLite, uses native UUID in PostgreSQL.
    """
    impl = String(36)
    cache_ok = True

    def __init__(self, as_uuid=False):
        self.as_uuid = as_uuid
        super().__init__()

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return str(value)
        return value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if self.as_uuid and not isinstance(value, uuid.UUID):
            return uuid.UUID(value)
        return value

    def copy(self):
        return UUID(as_uuid=self.as_uuid)

class PortableJSON(TypeDecorator):
    """
    JSON type that works on both PostgreSQL and SQLite.

    - PostgreSQL: native JSONB (via variant)
    - SQLite: TEXT with json serialization
    Tolerates values that the driver has already decoded (dict/list) on read.
    """
    impl = String
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, (dict, list)):
            return json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value) if value else None
        except (json.JSONDecodeError, TypeError):
            return None
