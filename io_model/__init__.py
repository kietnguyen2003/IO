"""API mô phỏng Leontief mở, tĩnh với n ngành."""
from .simulation import simulate
from .schemas import ModelError

__all__ = ["simulate", "ModelError"]
