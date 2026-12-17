"""Kiểm tra cấu trúc, giá trị và hai chiều của bảng giao dịch n ngành."""
import numpy as np
from .schemas import Dataset, Mode, ModelError
from .vocabulary import META

def numbers(value: object, shape: tuple, field: str, signed: bool = False) -> np.ndarray:
    """Đọc số thực, chỉ chấp nhận dấu âm cho thay đổi cầu."""
    try:
        a = np.asarray(value, dtype=object)
    except (ValueError, TypeError):
        raise ModelError(f"{field} phải có kích thước {shape}.") from None
    if a.shape != shape:
        raise ModelError(f"{field} cần kích thước {shape}, nhận được {a.shape}. Kiểm tra ô thiếu.")
    for idx, x in np.ndenumerate(a):
        pos = ",".join(str(i+1) for i in idx)
        if isinstance(x, bool) or not isinstance(x, (float, int, np.integer, np.floating)) or not np.isfinite(float(x)):
            raise ModelError(f"{field}[{pos}] thiếu hoặc sai kiểu. Hãy nhập một số hữu hạn.")
        if not signed and x < 0:
            raise ModelError(f"{field}[{pos}] không được âm.")
    return a.astype(np.float64)

def validate_dataset(d: Dataset) -> list[str]:
    """Trả mã ngành theo thứ tự nguồn, từ chối khác đơn vị, kỳ hoặc giá."""
    if not isinstance(d, dict) or d.get("mode") not in list(Mode):
        raise ModelError("mode phải là io_table hoặc coefficients.")
    meta, sectors = d.get("meta"), d.get("sectors")
    if not isinstance(meta, dict) or not isinstance(sectors, list) or not sectors:
        raise ModelError("Cần thông tin chung và danh sách có ít nhất một ngành.")
    for key in ("dataset_id", "unit", "period", "price_basis"):
        v = meta.get(key)
        if not isinstance(v, str) or not v.strip():
            raise ModelError(f"Hãy điền mục {META[key]} trong Thông tin chung.",
                             "ERR_SCHEMA" if key=="dataset_id" else "ERR_UNIT")
    ids = []
    for i, sector in enumerate(sectors, 1):
        if not isinstance(sector, dict) or any(not isinstance(sector.get(k), str) or
                not sector[k].strip() for k in ("id", "name")):
            raise ModelError(f"Ngành thứ {i} cần có mã và tên ngành.")
        if any(sector.get(k, meta[k]) != meta[k] for k in ("unit", "period", "price_basis")):
            raise ModelError(f"Ngành {sector['id']} khác kỳ, đơn vị hoặc cơ sở giá.", "ERR_UNIT")
        ids.append(sector["id"])
    if len({s.strip() for s in ids}) != len(ids):
        raise ModelError("Mã ngành bị trùng.")
    scenarios = d.get("scenarios", [])
    if not isinstance(scenarios, list) or any(not isinstance(s, dict) or
            not isinstance(s.get("id"), str) or not s["id"].strip() for s in scenarios):
        raise ModelError("scenarios cần danh sách phương án có mã id.")
    if len({s["id"] for s in scenarios}) != len(scenarios):
        raise ModelError("Mã phương án bị trùng.")
    return ids

def check(lhs: np.ndarray, rhs: np.ndarray, label: str, ids: list,
          code: str = "ERR_SCHEMA", tol: float = 0.) -> np.ndarray:
    """Đối chiếu từng phương trình theo thang giá trị của hai vế."""
    lhs, rhs = np.atleast_1d(lhs), np.atleast_1d(rhs)
    diff = lhs - rhs
    bad = ~np.isclose(lhs, rhs, atol=1e-8 + tol, rtol=1e-8) | ~np.isfinite(diff)
    if bad.any():
        rows = [{"Ngành / mục": ids[i], "Công thức": label, "Vế trái": float(lhs[i]),
                 "Vế phải": float(rhs[i]), "Chênh lệch": float(diff[i])} for i in np.flatnonzero(bad)]
        raise ModelError(f"Sai {label} tại {rows[0]['Ngành / mục']}. Kiểm tra lại dữ liệu.", code, rows)
    return diff
