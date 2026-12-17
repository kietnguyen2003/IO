"""Quy ước dữ liệu JSON. Chỉ số ngành theo thứ tự sectors, từ 0 đến n−1."""
from enum import StrEnum
from typing import Any

Dataset = dict[str, Any]

class Mode(StrEnum):
    TABLE = "io_table"
    COEFF = "coefficients"

class CostKind(StrEnum):
    DETAILED = "detailed"
    AGGREGATE = "aggregate"

class Demand(StrEnum):
    DIRECT = "B1"
    CHANGE = "delta_B"
    MIX = "T1"
    DETAIL = "F1"

class Severity(StrEnum):
    ERROR = "error"
    WARN = "warning"
    INFO = "info"

DETAIL = ["imports", "wages", "depreciation", "taxes", "profits"]
AGG = ["imports", "value_added"]
PURPOSE = ["consumption", "investment", "exports"]
COST_NAMES = ["Nhập khẩu", "Tiền lương", "Khấu hao", "Thuế", "Lợi nhuận"]
USES = ["Tiêu dùng", "Tích lũy", "Xuất khẩu"]

class ModelError(ValueError):
    """Lỗi dừng mô phỏng, kèm chi tiết từng ô hoặc phương trình."""
    severity = Severity.ERROR

    def __init__(self, message: str, code: str = "ERR_SCHEMA", details: list | None = None):
        self.code = code
        self.details = details or []
        super().__init__(f"{code} · {message}")
