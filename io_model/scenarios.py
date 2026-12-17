"""Nhu cầu cuối cùng n ngành theo mức, thay đổi, ba tổng mục đích hoặc bảng n×3 mới."""
import numpy as np
from scipy.optimize import nnls
from .schemas import Demand, ModelError
from .validation import numbers, check

def resolve_final_demand(B0: np.ndarray, scenario: dict, D: np.ndarray | None = None) -> np.ndarray:
    n = len(B0)
    mode = scenario.get("demand_mode")
    if mode not in list(Demand):
        raise ModelError("Chọn demand_mode B1, delta_B, T1 hoặc F1.")
    lock = scenario.get("keep_D", False)
    if not isinstance(lock, bool):
        raise ModelError("keep_D phải là true hoặc false.")
    fixed = mode == Demand.MIX or lock
    if fixed and (D is None or not np.isfinite(D).all()):
        raise ModelError("Thiếu D hoặc có cột chưa xác định. Hãy chọn Nhu cầu mới từng ngành và bỏ chọn Giữ D kỳ cơ sở.",
                         "ERR_D_INCOMPATIBLE")
    ids = list(range(1,n+1))
    if mode == Demand.DIRECT:
        B = numbers(scenario.get("B1"), (n,), "B1")
    elif mode == Demand.CHANGE:
        B = B0 + numbers(scenario.get("delta_B"), (n,), "delta_B", signed=True)
    elif mode == Demand.DETAIL:
        F = numbers(scenario.get("F1"), (n,3), "F1")
        B = F.sum(1)
        if fixed:
            for j in range(3):
                check(D[:,j]*F[:,j].sum(), F[:,j], "F1 theo D cố định", ids, "ERR_D_INCOMPATIBLE")
    else:
        B = D @ numbers(scenario.get("T1"), (3,), "T1")
    if "T1" in scenario and not fixed:
        raise ModelError("Muốn dùng T1 cần chọn giữ D.")
    if "F1" in scenario and mode != Demand.DETAIL:
        raise ModelError("Chọn chế độ F1 để dùng bảng nhu cầu cuối cùng chi tiết.")
    if "delta_B" in scenario and mode != Demand.CHANGE:
        delta = numbers(scenario["delta_B"], (n,), "delta_B", signed=True)
        check(B, B0 + delta, "B1 = B0 + ΔB", ids)
    if fixed:
        # Khi chỉ khóa D, kiểm tra tồn tại T ≥ 0. Không thay B bằng giá trị xấp xỉ.
        T = numbers(scenario["T1"], (3,), "T1") if "T1" in scenario else nnls(D,B)[0]
        check(D@T, B, "D × T1 = B1. Bỏ chọn Giữ D kỳ cơ sở để nhập nhu cầu mới từng ngành", ids, "ERR_D_INCOMPATIBLE")
    if "B1" in scenario:
        check(B, numbers(scenario["B1"], (n,), "B1"), "nhu cầu cuối cùng B1 đã nhập", ids,
              "ERR_D_INCOMPATIBLE" if fixed else "ERR_SCHEMA")
    return numbers(B, (n,), "B1")
