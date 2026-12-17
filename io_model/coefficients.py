"""Từ Z[i,k] lập hệ số theo cột k. H có 5 hàng, D có 3 cột."""
import numpy as np
from .schemas import Dataset, ModelError, Mode, CostKind, DETAIL, AGG, USES
from .vocabulary import FIELDS
from .validation import numbers, check, validate_dataset

def build_coefficients(d: Dataset) -> dict:
    ids = validate_dataset(d)
    n = len(ids)
    tol = float(numbers(d.get("source_tolerance", 0), (), "source_tolerance"))
    B = numbers(d.get("B0"), (n,), "B0")
    cap = numbers(d["capacity"], (n,), "capacity") if "capacity" in d else None
    X = H = mu = g = D = T = F = row = col = None
    if d["mode"] == Mode.TABLE:
        Z = numbers(d.get("Z"), (n,n), "Z")
        X = numbers(d.get("X0"), (n,), "X0")
        if (X == 0).any():
            k = np.argmin(X)
            raise ModelError(f"Sản lượng kỳ cơ sở của {ids[k]} bằng 0. Bỏ ngành này hoặc nhập A trực tiếp.",
                             "ERR_ZERO_BASE_OUTPUT")
        c = d.get("costs")
        if not isinstance(c, dict) or c.get("kind") not in list(CostKind):
            raise ModelError("Chọn năm khoản đầu vào sơ cấp hoặc nhập khẩu và giá trị tăng thêm.", "ERR_COST_INCOMPLETE")
        fields = DETAIL if c["kind"] == CostKind.DETAILED else AGG
        if any(c.get(k) is None for k in fields):
            raise ModelError("Cần đủ các khoản " + ", ".join(FIELDS[k] for k in fields), "ERR_COST_INCOMPLETE")
        Y = np.stack([numbers(c[k], (n,), FIELDS[k]) for k in fields])
        row = check(Z.sum(1)+B, X, "tổng hàng giao dịch + nhu cầu cuối cùng = sản lượng", ids, "ERR_IO_ROW", tol)
        col = check(Z.sum(0)+Y.sum(0), X, "đầu vào trong nước + nhập khẩu + giá trị tăng thêm = sản lượng", ids, "ERR_IO_COL", tol)
        A = Z / X[None,:]
        mu, g = Y[0]/X, Y[1:].sum(0)/X
        if fields == DETAIL:
            H = Y / X[None,:]
    else:
        A = numbers(d.get("A"), (n,n), "A")
        if "H" in d:
            H = numbers(d["H"], (5,n), "H")
            mu, g = H[0], H[1:].sum(0)
        if "mu" in d or "g" in d:
            m, v = (numbers(d.get(k), (n,), k) for k in ("mu","g"))
            if H is not None:
                check(m, mu, "mu = H[0]", ids)
                check(v, g, "g = tổng 4 dòng cuối H", ids)
            mu, g = m, v
    if mu is not None:
        check(A.sum(0)+mu+g, np.ones(n), "tổng cột A + μ + g = 1", ids,
              "ERR_IO_COL", tol/X if X is not None else 0.)
    if "F0" in d:
        F = numbers(d["F0"], (n,3), "F0")
        check(F.sum(1), B, "tiêu dùng + tích lũy + xuất khẩu (F0) = nhu cầu cuối cùng", ids, tol=tol)
        T = F.sum(0)
        D = np.divide(F, T, out=np.full_like(F, np.nan), where=T>0)
        check(D[:,T>0] @ T[T>0], B, "D × T0 = B0", ids, tol=tol)
    if "D" in d or "T0" in d:
        given = numbers(d.get("D"), (n,3), "D")
        totals = numbers(d.get("T0"), (3,), "T0")
        check(given.sum(0), np.ones(3), "tổng cột D = 1", USES)
        check(given @ totals, B, "D × T0 = B0", ids, "ERR_D_INCOMPATIBLE")
        if F is not None:
            for j in range(3):
                check(given[:,j]*totals[j], F[:,j], USES[j], ids)
        D, T, F = given, totals, given*totals
    return dict(ids=ids, A=A, H=H, mu=mu, g=g, D=D, T0=T, F0=F, observed=X,
                B0=B, capacity=cap, row_check=row, col_check=col, tol=tol)
