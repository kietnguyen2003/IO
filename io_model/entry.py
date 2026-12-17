"""Tạo bảng trống và tính các tổng còn thiếu trong chế độ nhập trực tiếp."""
from copy import deepcopy
from math import fsum, isfinite
from .vocabulary import FIELDS
from .schemas import Dataset, DETAIL, AGG, ModelError

def blank(n: int, kind: str) -> Dataset:
    """Mỗi ô chưa nhập là None. Mã ngành dùng chung cho cả hai trục."""
    if n < 1 or kind not in ("coefficients", "detailed", "aggregate"):
        raise ModelError("Chọn ít nhất một ngành và một dạng số liệu.")
    coeff = kind == "coefficients"
    data = dict(mode="coefficients" if coeff else "io_table",
                meta=dict(dataset_id=f"Bài thực hành {n} ngành", period="cơ sở",
                          unit="Đơn vị tiền tệ",price_basis="Giá cố định"),
                sectors=[dict(id=f"N{i+1}",name=f"Ngành {i+1}") for i in range(n)],
                B0=[None]*n)
    data["A" if coeff else "Z"] = [[None]*n for _ in range(n)]
    if not coeff:
        data["X0"] = [None]*n
        fields = DETAIL if kind=="detailed" else AGG
        data["costs"] = dict(kind=kind,**{k:[None]*n for k in fields})
    return data

def complete_entry(raw: Dataset, *, infer_value: bool = False) -> tuple[Dataset,list[dict]]:
    """Chỉ suy ra tổng còn trống. Giữ mọi số người dùng nhập để kiểm tra độc lập."""
    d = deepcopy(raw)
    names = [s["name"] for s in d["sectors"]]
    log = []
    def require(v: float | None, label: str) -> float:
        if v is None or not isfinite(v):
            raise ModelError(f"Hãy điền {label}. Chỉ nhập 0 khi biết giá trị bằng 0.")
        if v < 0:
            raise ModelError(f"{label} không được âm.")
        return v
    def record(i: int, label: str, formula: str, value: float) -> float:
        if value < -1e-9:
            raise ModelError(f"{names[i]} có {label} tính ra âm ({value:g}). Kiểm tra {formula}.")
        value = max(0.,value)
        log.append({"Ngành":names[i],"Đại lượng":label,"Cách tính":formula,"Kết quả":value})
        return value
    def missing(v: float | None) -> bool:
        return v is None or v!=v

    coeff = d["mode"]=="coefficients"
    z = d["A" if coeff else "Z"]
    for i,row in enumerate(z):
        for k,v in enumerate(row):
            require(v, f"{'hệ số kỹ thuật' if coeff else 'giao dịch'} ở hàng {names[i]}, cột {names[k]}")
    if "F0" in d:
        for i,row in enumerate(d["F0"]):
            for v, use in zip(row, ("tiêu dùng","tích lũy","xuất khẩu")):
                require(v,f"{use} của {names[i]}")
            if missing(d["B0"][i]):
                d["B0"][i] = record(i,"Nhu cầu cuối cùng","Tiêu dùng + tích lũy + xuất khẩu",fsum(row))
    if coeff:
        for i,v in enumerate(d["B0"]):
            require(v,f"nhu cầu cuối cùng của {names[i]}")
        return d, log

    costs = d["costs"]
    detailed = costs["kind"]=="detailed"
    for i,name in enumerate(names):
        sales = fsum(z[i])
        purchases = fsum(row[i] for row in z)
        b, x = d["B0"][i], d["X0"][i]
        derive_v = not detailed and infer_value and missing(costs["value_added"][i])
        fields = DETAIL if detailed else ["imports"] if derive_v else AGG
        amounts = [require(costs[k][i],f"{FIELDS[k]} của {name}") for k in fields]
        if missing(x):
            if not missing(b):
                x = record(i,"Sản lượng","Tổng hàng giao dịch + nhu cầu cuối cùng",sales+b)
            elif not derive_v:
                x = record(i,"Sản lượng","Đầu vào trong nước + nhập khẩu + giá trị tăng thêm",
                           purchases+fsum(amounts))
            else:
                raise ModelError(f"Cần sản lượng hoặc nhu cầu cuối cùng của {name} để tính giá trị tăng thêm.")
            d["X0"][i] = x
        if missing(b):
            d["B0"][i] = record(i,"Nhu cầu cuối cùng","Sản lượng − tổng hàng giao dịch",x-sales)
        if derive_v:
            costs["value_added"][i] = record(i,"Giá trị tăng thêm",
                    "Sản lượng − đầu vào trong nước − nhập khẩu",x-purchases-amounts[0])
    return d, log
