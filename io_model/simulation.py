"""Điều phối hai kỳ và trả một kết quả JSON độc lập với giao diện."""
import numpy as np
from .coefficients import build_coefficients
from .economics import reconstruct_io, check_capacities, compute_impacts
from .leontief import solve_leontief, compute_inverse_leontief
from .propagation import simulate_rounds
from .scenarios import resolve_final_demand
from .schemas import Dataset, ModelError, Severity
from .validation import check

def plain(x: object) -> object:
    if isinstance(x, dict):
        return {k:plain(v) for k,v in x.items()}
    if isinstance(x, np.ndarray):
        return plain(x.tolist())
    if isinstance(x, list):
        return [plain(v) for v in x]
    if isinstance(x,np.generic):
        return plain(x.item())
    if isinstance(x,float) and np.isnan(x):
        return None
    if isinstance(x,float) and not np.isfinite(x):
        raise ModelError("Giá trị vượt miền số thực. Hãy kiểm tra thang đơn vị.")
    return x

def simulate(dataset: Dataset, scenario: dict | str | None = None) -> dict:
    """Có thể truyền dữ liệu gốc, hoặc toàn bộ kết quả đã xuất để chạy lại."""
    if not isinstance(dataset, dict):
        raise ModelError("Đầu vào cần là đối tượng JSON.")
    if "input" in dataset and "selected_scenario" in dataset:
        if scenario is None:
            scenario = dataset["selected_scenario"]
        dataset = dataset["input"]
    try:
        with np.errstate(over="raise",divide="raise",invalid="raise"):
            return _run(dataset, scenario)
    except (np.linalg.LinAlgError, FloatingPointError, OverflowError) as e:
        raise ModelError("Kiểm tra lại thang số liệu hoặc điều kiện của hệ.", "ERR_NUMERIC") from e

def _run(d: Dataset, scenario: dict | str | None) -> dict:
    c = build_coefficients(d)
    A, B, ids = c["A"], c["B0"], c["ids"]
    if isinstance(scenario, str):
        scenario = next((s for s in d.get("scenarios",[]) if s["id"] == scenario), None)
        if scenario is None:
            raise ModelError("Không tìm thấy mã phương án.")
    if scenario is None:
        scenario = dict(id="base", name="Giữ nguyên nhu cầu kỳ cơ sở", demand_mode="B1", B1=B.tolist())
    if not isinstance(scenario,dict):
        raise ModelError("Phương án cần là đối tượng JSON.")
    X, diag = solve_leontief(A,B)
    observed = c["observed"]
    if observed is not None:
        check(X, observed, "X0 giải lại = X0 quan sát", ids, "ERR_IO_ROW", c["tol"])
    B1 = resolve_final_demand(B,scenario,c["D"])
    X1, d1 = solve_leontief(A,B1)
    L = compute_inverse_leontief(A)
    base = reconstruct_io(c,X,B,0)
    base.update(X0_observed=observed, F0=c["F0"], T0=c["T0"])
    plan = reconstruct_io(c,X1,B1,1)
    plan.update(compute_impacts(c,L,base,plan))
    if scenario["demand_mode"] == "F1":
        plan["F1"] = scenario["F1"]
    elif "T1" in scenario:
        plan["F1"] = c["D"]*scenario["T1"]
    cap = check_capacities(X1,c["capacity"])
    prop = simulate_rounds(A,plan["delta_B"],target=plan["delta_X_via_L"],rho=diag["spectral_radius"])
    diag.update(base_balanced=True if observed is not None else None,
                source_row_check=c["row_check"],source_col_check=c["col_check"],
                source_tolerance=c["tol"], rank_augmented_plan=d1["rank_augmented"],
                nonnegative_solution=True, max_abs_residual=max(np.max(abs(p["reconstruction_residual"]))
                                                                for p in (base,plan)))
    warnings = []
    def note(code: str, msg: str) -> None:
        warnings.append(dict(code=code,message=msg,
                             severity=Severity.INFO if code.startswith("INFO") else Severity.WARN))
    if diag["condition_number"] > 1e10:
        note("WARN_CONDITION",f"Hệ nhạy với sai số. cond(M) = {diag['condition_number']:.3g}.")
    if not diag["sufficient_column_condition"]:
        note("WARN_COLUMN_SUFF","Không thỏa điều kiện đủ tổng cột A < 1. Riêng điều này chưa thể kết luận vô nghiệm.")
    if c["mu"] is None:
        note("INFO_COST_MISSING","Chưa có hệ số nhập khẩu và tỷ trọng giá trị tăng thêm để kiểm tra cân đối cột và tính U, V.")
    if c["D"] is not None and np.isnan(c["D"]).any():
        note("WARN_D","Mục đích có tổng bằng 0 nên cột D tương ứng chưa xác định.")
    if cap["available"]:
        for k in np.flatnonzero(cap["exceeded"]):
            note("WARN_CAPACITY",f"{ids[k]} vượt công suất {-cap['capacity_slack'][k]:.4f}.")
    if str(d["meta"]["period"])=="1989":
        note("WARN_HISTORY","Số liệu lịch sử năm 1989 chỉ minh họa phương pháp, không đại diện kinh tế hiện nay.")
    if prop["available"] and not prop["converged"]:
        note("WARN_ROUNDS","Đã đến giới hạn vòng. Tổng từng vòng còn khác nghiệm trực tiếp.")
    if c["tol"]:
        note("WARN_TOL",f"Đã dùng dung sai nguồn bổ sung {c['tol']:g} theo đơn vị gốc.")
    matrices = {key:c[key] for key in ("A","H","D","mu","g")}
    matrices.update(M=np.eye(len(A))-A,L=L)
    availability = {k:dict(available=c[k] is not None,
                        reason=None if c[k] is not None else "Thiếu dữ liệu để lập "+k)
                    for k in ("H","D","mu","g")}
    return plain(dict(input=d,selected_scenario=scenario, metadata={**d["meta"],
                 "scenario_id":scenario.get("id","custom")}, diagnostics=diag,
                 matrices=matrices, base=base, scenario=plan, capacity=cap, propagation=prop,
                 availability=availability,warnings=warnings,
                 source_trace=dict(method="leontief_static_open",formula="(I-A)X=B")))
