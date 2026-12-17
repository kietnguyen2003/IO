"""Giải (I−A)X=B cho A cỡ n×n và B cỡ n, không nhân nghịch đảo với B."""
import numpy as np
from .schemas import ModelError
from .validation import check

def analyze_system(A: np.ndarray, B: np.ndarray) -> dict:
    M = np.eye(len(A)) - A
    # Chuẩn hóa vế phải để đơn vị tiền không làm sai hạng của khối M.
    scale = np.linalg.norm(M, ord=np.inf) or 1.
    augmented = np.column_stack((M, B / (np.max(abs(B)) or 1.) * scale))
    tol = np.finfo(float).eps * (len(A)+1) * scale
    rank = np.linalg.matrix_rank(M, tol=tol)
    aug = np.linalg.matrix_rank(augmented, tol=tol)
    if rank < len(A):
        if aug > rank:
            raise ModelError(f"Hệ vô nghiệm. Hạng M = {rank}, hạng [M|B] = {aug}.",
                             "ERR_SINGULAR_INCONSISTENT")
        raise ModelError(f"Hệ có vô số nghiệm. Hai hạng cùng bằng {rank} < {len(A)}.",
                         "ERR_SINGULAR_MULTIPLE")
    sums = A.sum(0)
    return dict(rank_M=rank, rank_augmented=aug, solvability="unique",
                condition_number=np.linalg.cond(M), spectral_radius=max(abs(np.linalg.eigvals(A))),
                column_sums_A=sums, sufficient_column_condition=bool((sums < 1).all()))

def solve_leontief(A: np.ndarray, B: np.ndarray) -> tuple[np.ndarray, dict]:
    diag = analyze_system(A, B)
    X = np.linalg.solve(np.eye(len(A))-A, B)
    if (X < -1e-9).any():
        k = np.argmin(X)
        raise ModelError(f"Nghiệm ngành thứ {k+1} là {X[k]:.8g}, âm và không phù hợp kinh tế.",
                         "ERR_NEGATIVE_SOLUTION")
    X = np.maximum(X, 0.)
    check(X, A@X+B, "X = AX + B", range(1, len(A)+1), "ERR_RESIDUAL")
    return X, diag

def compute_inverse_leontief(A: np.ndarray) -> np.ndarray:
    """Cột k của L đo thay đổi X khi nhu cầu cuối cùng k tăng một đơn vị."""
    I = np.eye(len(A))
    return np.linalg.solve(I-A, I)
