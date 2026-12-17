"""Các vòng là lớp phụ thuộc đầu vào, không phải các kỳ thời gian."""
import numpy as np

def simulate_rounds(A: np.ndarray, delta_B: np.ndarray, epsilon: float = 1e-10,
                    max_rounds: int = 200, *, target: np.ndarray | None = None,
                    rho: float | None = None) -> dict:
    """Lưu từng vector A^r ΔB và tổng lũy kế n ngành."""
    if rho is None:
        rho = max(abs(np.linalg.eigvals(A)))
    if rho >= 1:
        return dict(available=False, reason="ρ(A) ≥ 1, không diễn giải theo chuỗi lũy thừa.")
    if target is None:
        target = np.linalg.solve(np.eye(len(A))-A, delta_B)
    term = delta_B.copy()
    total = np.zeros_like(term, dtype=float)
    trace = []
    for i in range(max_rounds+1):
        total += term
        error = np.max(abs(total-target))
        trace.append(dict(round=i, term=term, cumulative=total.copy(), error=error))
        if error <= epsilon*max(1.,np.max(abs(target))):
            break
        term = A @ term
    return dict(available=True, rounds=trace, max_abs_error=error,
                converged=bool(error <= epsilon*max(1.,np.max(abs(target)))))
