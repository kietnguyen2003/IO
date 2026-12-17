"""Hạch toán nội địa. Hàng i bán sản phẩm, cột k sử dụng đầu vào."""
import numpy as np
from .validation import check

def ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.divide(a,b,out=np.full(a.shape,np.nan),where=b>0)

def reconstruct_io(c: dict, X: np.ndarray, B: np.ndarray, t: int) -> dict:
    """Dựng Z và các khoản chi phí của kỳ t bằng sản lượng của ngành mua."""
    A, H, mu, g = (c[k] for k in ("A","H","mu","g"))
    Z = A * X[None,:]
    inter = A @ X
    row = check(Z.sum(1)+B, X, "tổng hàng Z + B = X", c["ids"], "ERR_IO_ROW")
    col = m = v = U = V = Y = HX = None
    if mu is not None:
        m, v = mu*X, g*X
        U, V = m.sum(), v.sum()
        # Sai số tuyệt đối của bảng nguồn được quy đổi theo sản lượng kế hoạch.
        tol = c["tol"]*X/c["observed"] if c["observed"] is not None else np.zeros_like(X)
        col = check(Z.sum(0)+m+v, X, "tổng cột Z + m + v = X", c["ids"], "ERR_IO_COL", tol)
        check(U+V, B.sum(), "U + V = tổng B", ["Toàn bảng"], "ERR_IO_COL", tol.sum())
        if H is not None:
            Y, HX = H*X[None,:], H@X
    return {f"B{t}":B, f"X{t}":X, f"Z{t}":Z, f"m{t}":m, f"v{t}":v, f"U{t}":U, f"V{t}":V,
            f"Y{t}":Y, f"HX{t}":HX, f"intermediate_demand{t}":inter,
            "ratio_final":ratio(B,X), "ratio_intermediate":ratio(inter,X),
            "row_check":row, "col_check":col, "reconstruction_residual":X-inter-B}

def check_capacities(X: np.ndarray, capacity: np.ndarray | None) -> dict:
    if capacity is None:
        return dict(available=False, reason="Chưa có dữ liệu công suất để đánh giá khả năng thực hiện.")
    return dict(available=True, capacity=capacity, capacity_slack=capacity-X,
                utilization=ratio(X,capacity), exceeded=(X>capacity)&~np.isclose(X,capacity,rtol=1e-10,atol=0.))

def compute_impacts(c: dict, L: np.ndarray, base: dict, plan: dict) -> dict:
    dB = plan["B1"]-base["B0"]
    dX = plan["X1"]-base["X0"]
    via = L@dB
    check(dX, via, "ΔX = L ΔB", c["ids"], "ERR_RESIDUAL",
          1e-14*np.maximum(base["X0"],plan["X1"]))
    out = dict(delta_B=dB, delta_X=dX, delta_X_via_L=via, delta_intermediate=dX-dB,
               pct_delta_X=100*ratio(dX,base["X0"]), output_multiplier=L.sum(0),
               delta_U=None, delta_V=None)
    if c["mu"] is not None:
        for key, coef in (("U",c["mu"]),("V",c["g"])):
            diff = plan[key+"1"]-base[key+"0"]
            check(diff, coef@via, "Δ"+key, ["Tổng"], "ERR_RESIDUAL", 1e-14*base[key+"0"])
            out["delta_"+key] = diff
    return out
