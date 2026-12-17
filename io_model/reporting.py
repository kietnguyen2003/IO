"""Bảng và nhận xét dùng chung cho giao diện và báo cáo n ngành."""
from html import escape
import pandas as pd
import numpy as np
from .schemas import COST_NAMES
from .vocabulary import display_meta

def labels(result: dict) -> list:
    return [s["id"] for s in result["input"]["sectors"]]

def context(meta: dict) -> str:
    """Chuyển mã mô tả trong các bộ mẫu thành nhãn tiếng Việt."""
    period = display_meta("period",meta["period"])
    price = display_meta("price_basis",meta["price_basis"])
    source = display_meta("source",meta.get("source") or "Người dùng cung cấp")
    return f"Kỳ {period}   •   {price}   •   {source}"

def unit(result: dict) -> str:
    return display_meta("unit",result["metadata"]["unit"])

def comparison(r: dict) -> pd.DataFrame:
    a,b = r["base"],r["scenario"]
    return pd.DataFrame({"Ngành":[s["name"] for s in r["input"]["sectors"]],
                         "B0":a["B0"],"B1":b["B1"],"ΔB":b["delta_B"],
                         "X0":a["X0"],"X1":b["X1"],"ΔX":b["delta_X"],
                         "ΔX (%)":b["pct_delta_X"],"AX0":a["intermediate_demand0"],
                         "AX1":b["intermediate_demand1"]},index=labels(r))

def io_table(r: dict, t: int) -> pd.DataFrame:
    """Bảng 3.1, 3.2 và 4.1. Chỉ cộng đầu vào khi có đủ chi phí."""
    p = r["base" if t==0 else "scenario"]
    sectors = r["input"]["sectors"]
    n = len(sectors)
    names = [s["name"] for s in sectors]
    if len(set(names))!=n or set(names)&set(["C","I","E","Cầu cuối cùng","Sản lượng","Cộng","Tổng đầu vào",*COST_NAMES]):
        names = [s["id"]+" · "+s["name"] for s in sectors]
    # Kỳ cơ sở ưu tiên số quan sát. Kỳ kế hoạch sử dụng hệ số giữ cố định.
    observed = t==0 and r["input"]["mode"]=="io_table"
    z = r["input"]["Z"] if observed else p[f"Z{t}"]
    x = p["X0_observed"] if observed else p[f"X{t}"]
    f = p.get(f"F{t}")
    cols = names + (["C","I","E"] if f is not None else []) + ["Cầu cuối cùng","Sản lượng"]
    values = [[*row,*(f[i] if f is not None else []),p[f"B{t}"][i],x[i]] for i,row in enumerate(z)]
    rows = names.copy()
    if t==0:
        rows.append("Cộng")
        values.append(np.sum(values,axis=0).tolist())
    if p[f"m{t}"] is not None:
        if observed:
            from .schemas import AGG, DETAIL
            costs = r["input"]["costs"]
            y = [costs[k] for k in (DETAIL if costs["kind"]=="detailed" else AGG)]
        else:
            y = p[f"Y{t}"] or [p[f"m{t}"],p[f"v{t}"]]
        rows.extend(COST_NAMES if len(y)==5 else [COST_NAMES[0],"Giá trị tăng thêm"])
        rows.append("Tổng đầu vào")
        inputs = np.sum(z,axis=0)+np.sum(y,axis=0)
        for row in [*y,inputs]:
            values.append([*row,*([None]*(len(cols)-n))])
    return pd.DataFrame(values,columns=cols,index=rows)

def balance_html(r: dict, t: int) -> str:
    """Bảng ghép nhóm cột, giải thích từng ô, có thể cuộn trên màn hình nhỏ."""
    df = io_table(r,t)
    n = len(r["input"]["sectors"])
    detailed = len(df.columns)==n+5
    title = "Bảng cân đối liên ngành kỳ " + ("kế hoạch" if t else "cơ sở")
    html = [f'<div class="io-scroll" tabindex="0"><table class="io-grid" aria-label="{title}">',
            '<thead><tr><th rowspan="2">Ngành cung cấp</th>',
            f'<th colspan="{n}">Nhu cầu trung gian</th>']
    if detailed:
        html.append('<th colspan="3">Nhu cầu cuối cùng</th>')
    html.append('<th rowspan="2">Cầu cuối cùng<br>bᵢ</th><th rowspan="2">Sản lượng<br>xᵢ</th></tr><tr>')
    uses = {"C":"Tiêu dùng","I":"Tích lũy tài sản","E":"Xuất khẩu"}
    for j,name in enumerate(df.columns[:-2]):
        hint = "Ngành sử dụng "+name if j<n else uses[name]
        html.append(f'<th title="{escape(hint)}">{escape(name)}</th>')
    html.append("</tr></thead><tbody>")
    for i,(name,row) in enumerate(df.iterrows()):
        cls = "sum" if i>=n and name in ("Cộng","Tổng đầu vào") else ""
        html.append(f'<tr class="{cls}"><th scope="row">{escape(name)}</th>')
        for j,v in enumerate(row):
            if pd.isna(v):
                html.append('<td class="empty"></td>')
                continue
            col = df.columns[j]
            if i<n and j<n:
                hint = f"{name} cung cấp cho {col} làm đầu vào trung gian"
            elif j<n:
                hint = f"{name} của ngành sử dụng {col}"
            else:
                hint = f"{uses.get(col,col)} của {name}" if i<n else f"Tổng {uses.get(col,col)}"
            fmt = f"{v:,.4f}".rstrip("0").rstrip(".").translate(str.maketrans(".,",",."))
            html.append(f'<td title="{escape(hint)} · {v}">{fmt}</td>')
        html.append("</tr>")
    html.append("</tbody></table></div>")
    if detailed:
        html.append('<small>C = Tiêu dùng &nbsp; · &nbsp; I = Tích lũy tài sản &nbsp; · &nbsp; E = Xuất khẩu</small>')
    return "".join(html)

def cost_table(r: dict) -> pd.DataFrame:
    a,b = r["base"],r["scenario"]
    return pd.DataFrame({"m0":a["m0"],"m1":b["m1"],"v0":a["v0"],"v1":b["v1"],
                         "μ":r["matrices"]["mu"], "g":r["matrices"]["g"]},index=labels(r))

def conclusion(r: dict) -> str:
    p = r["scenario"]
    k = max(range(len(p["delta_X"])),key=lambda i: abs(p["delta_X"][i]))
    name = r["input"]["sectors"][k]["name"]
    def change(x: float) -> str:
        if abs(x)<1e-10:
            return "không đổi"
        return ("tăng " if x>0 else "giảm ")+f"{abs(x):.4f}"
    if not any(p["delta_B"]):
        return (f"Nhu cầu cuối cùng giữ nguyên ở mức {sum(p['B1']):.4f}. Tổng giá trị sản lượng cân bằng "
                f"là {sum(p['X1']):.4f}, gồm {sum(p['intermediate_demand1']):.4f} dùng làm đầu vào trung gian.")
    return (f"Tổng nhu cầu cuối cùng {change(sum(p['delta_B']))}. Nhu cầu trung gian {change(sum(p['delta_intermediate']))}, "
            f"nên tổng giá trị sản lượng {change(sum(p['delta_X']))}. "
            f"{name} có mức biến động sản lượng lớn nhất về giá trị tuyệt đối. "
            f"Nhu cầu cuối cùng của ngành {change(p['delta_B'][k])} và sản lượng {change(p['delta_X'][k])}.")
