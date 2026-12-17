"""Xuất JSON có thể tái lập và Excel có nhãn ngành. Số chỉ định dạng khi hiển thị."""
import json
from io import BytesIO
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from .vocabulary import FIELDS, META, display_meta, SHEETS
from openpyxl.utils import get_column_letter
from .reporting import comparison, cost_table, io_table, labels, conclusion
from .schemas import COST_NAMES, USES, DETAIL, AGG, PURPOSE

def json_bytes(result: dict) -> bytes:
    return json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2).encode("utf8")

def _book(sheets: dict, *, for_input: bool = False) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    wb.calculation.calcMode = "autoNoTable"
    wb.calculation.iterate = True
    wb.calculation.iterateCount = 100
    wb.calculation.iterateDelta = .001
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.print_title_rows = "1:1"
        widths = {}
        for i, row in enumerate(rows,1):
            ws.row_dimensions[i].height = 24 if i==1 else 19
            for j,v in enumerate(row,1):
                if isinstance(v,(dict,list)):
                    v = json.dumps(v,ensure_ascii=False)
                cell = ws.cell(i,j,None if pd.isna(v) else v)
                cell.alignment = Alignment(vertical="center",horizontal="center" if i==1 else None)
                if isinstance(v,str):
                    cell.data_type = "s"
                    if len(v)>88:
                        cell.alignment = Alignment(vertical="center",wrap_text=True)
                        ws.row_dimensions[i].height = max(ws.row_dimensions[i].height,
                                                          min(400,19*(1+len(v)//88)))
                if isinstance(v,float):
                    cell.number_format = "#,##0.0000"
                if i==1:
                    cell.fill = PatternFill("solid",fgColor="144B57")
                    cell.font = Font(color="FFFFFF",bold=True)
                elif for_input and j>1 and name!="Hướng dẫn" and not (name==SHEETS["Metadata"] and i==2):
                    cell.fill = PatternFill("solid",fgColor="FFF3D6")
                    cell.font = Font(color="14419A")
                elif i%2==0:
                    cell.fill = PatternFill("solid",fgColor="EAF5F4")
                widths[j] = max(widths.get(j,16),min(115,int(len(str(v))*1.2)+5))
        if name==SHEETS["Metadata"]:
            widths[2] = max(50,widths[2])
        if name==SHEETS["Sectors"]:
            widths[2] = max(32,widths[2])
        for j,w in widths.items():
            ws.column_dimensions[get_column_letter(j)].width = w
        ws.freeze_panes = "B2"
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()

def template(data: dict | None = None, n: int = 3, mode: str = "io_table",
             detailed: bool = True, *, vietnamese: bool = True, by_use: bool = False) -> bytes:
    """Mẫu đầu vào n ngành. Các ô chưa biết để trống, không gán số 0."""
    d = data or {}
    sectors = d.get("sectors") or [dict(id=f"N{i+1}",name=f"Ngành {i+1}") for i in range(n)]
    ids = [s["id"] for s in sectors]
    n = len(ids)
    mode = d.get("mode",mode)
    key = "Z" if mode=="io_table" else "A"
    meta = d.get("meta",dict.fromkeys(["dataset_id","period","unit","price_basis"]))
    cols = ["B0"]
    costs = d.get("costs",{})
    if key=="A" and "mu" in d and "g" in d:
        cols += ["mu","g"]
    if key=="Z":
        fields = DETAIL if costs.get("kind","detailed" if detailed else "aggregate")=="detailed" else AGG
        cols = ["X0","B0",*fields]
    values = {**d,**costs}
    sheets = {"Metadata":[["key","value"],["mode",mode],*meta.items()],
              "Sectors":[["sector_id","sector_name"],*[[s["id"],s["name"]] for s in sectors]],
              key:[["sector_id",*ids],*[[k,*row] for k,row in zip(ids,d.get(key,[[None]*n]*n))]],
              "Base":[["sector_id",*cols],*[[k,*[values.get(f,[None]*n)[i] for f in cols]]
                                           for i,k in enumerate(ids)]]}
    if "F0" in d or by_use:
        sheets["FinalDemand"] = [["sector_id",*PURPOSE],*[[k,*r] for k,r in zip(ids,d.get("F0",[[None]*3]*n))]]
    if "capacity" in d:
        sheets["Capacity"] = [["sector_id","capacity"],*zip(ids,d["capacity"])]
    plans = [[s["id"],s.get("name",s["id"]),k,v] for s in d.get("scenarios",[])
             if s["demand_mode"]=="B1" for k,v in zip(ids,s["B1"])]
    if plans:
        sheets["Scenarios"] = [["scenario_id","scenario_name","sector_id","B1"],*plans]
    if not vietnamese:
        return _book(sheets)

    instructions = [
        ["Trang tính", "Cách điền"],
        ["Thông tin chung", "Ghi tên bộ số liệu, kỳ cơ sở, đơn vị tiền tệ và cơ sở giá. Giữ nguyên dạng số liệu."],
        ["Danh sách ngành", "Đặt tên từng ngành theo đề bài. Giữ mã và thứ tự ngành trên tất cả các trang."],
        [SHEETS[key], "Hàng là ngành cung cấp. Cột là ngành sử dụng."],
        [SHEETS[key], "Nhập giá trị giao dịch trong nước trong kỳ." if key=="Z"
         else "Nhập đầu vào trực tiếp cho một đơn vị sản lượng của ngành sử dụng."],
        ["Kỳ cơ sở", "Ghi nhu cầu cuối cùng của từng ngành. Số 0 khác với ô bỏ trống."],
    ]
    if key=="Z":
        instructions += [
            ["Sản lượng", "Tổng giao dịch theo hàng cộng nhu cầu cuối cùng phải bằng sản lượng."],
            ["Nhập khẩu", "Chỉ ghi đầu vào trung gian nhập khẩu của từng ngành."],
            ["Tổng đầu vào", "Cộng giao dịch theo cột, nhập khẩu và giá trị tăng thêm để đối chiếu với sản lượng."],
            ["Giá trị tăng thêm", "Gồm tiền lương, khấu hao, thuế và lợi nhuận theo Bảng 3.1."],
        ]
    if "FinalDemand" in sheets:
        instructions.append(["Nhu cầu theo mục đích","Tổng tiêu dùng, tích lũy và xuất khẩu của mỗi hàng phải bằng nhu cầu cuối cùng."])
    if plans:
        instructions.append(["Kỳ kế hoạch","Nhập nhu cầu cuối cùng mới của từng ngành theo cùng thứ tự."])
    instructions.append(["Sau khi điền","Lưu tệp .xlsx và chọn Tải tệp trong ứng dụng để kiểm tra cân đối."])
    local = {"Hướng dẫn":instructions}
    for sheet,rows in sheets.items():
        headers = [FIELDS.get(k,k) if sheet not in ("A","Z") or j==0 else k
                   for j,k in enumerate(rows[0])]
        values = rows[1:]
        if sheet=="Metadata":
            values = [[META.get(k,k),display_meta(k,v)] for k,v in values]
        local[SHEETS[sheet]] = [headers,*values]
    return _book(local,for_input=True)

def excel_bytes(r: dict) -> bytes:
    a,b,m = r["base"],r["scenario"],r["matrices"]
    ids = labels(r)
    def rows(df: pd.DataFrame, label: str="Ngành") -> list:
        return [[label,*df.columns],*df.itertuples(name=None)]
    def period(p: dict,t: int) -> list:
        fields = [f"B{t}",f"X{t}",f"intermediate_demand{t}","ratio_final","ratio_intermediate",
                  "row_check","col_check","reconstruction_residual"]
        titles = ["Nhu cầu cuối cùng","Sản lượng","Nhu cầu trung gian","Tỷ trọng cuối cùng",
                  "Tỷ trọng trung gian","Sai lệch hàng","Sai lệch cột","Sai số cân bằng"]
        return rows(pd.DataFrame({name:p[k] for k,name in zip(fields,titles)},index=ids))
    sheets = {"Metadata":[["Thông tin","Giá trị"],*[[META.get(k,k),display_meta(k,v)] for k,v in r["metadata"].items() if k!="scenario_id"],["Phương án",r["selected_scenario"].get("name") or r["metadata"]["scenario_id"]]],
              "Input":[["Mã","Tên","B0","X0 quan sát"],*[[s["id"],s["name"],a["B0"][i],
                        (a["X0_observed"] or [None]*len(ids))[i]] for i,s in enumerate(r["input"]["sectors"])]],
              "Diagnostics":[["Kiểm tra","Giá trị"],*r["diagnostics"].items(),
                             *[[w["code"],w["message"]] for w in r["warnings"]]],
              "Base":period(a,0),"Scenario":period(b,1),"Comparison":rows(comparison(r)),
              "Base_IO":rows(io_table(r,0)),"Plan_IO":rows(io_table(r,1)),
              "Multipliers":[["Ngành","Tổng cột A","Số nhân sản lượng"],
                           *zip(ids,r["diagnostics"]["column_sums_A"],b["output_multiplier"])],
              "Guide":[["Ký hiệu","Ý nghĩa"],["B / X / AX","Nhu cầu cuối cùng / tổng giá trị sản lượng / nhu cầu trung gian"],
                       ["0 / 1 / Δ","Cơ sở / kế hoạch / thay đổi trong cùng đơn vị Metadata"],
                       ["A / L","Ma trận hệ số kỹ thuật / ma trận nghịch đảo Leontief"],
                       ["IO","Hàng cung cấp, cột sử dụng. Ô trống là không áp dụng hoặc thiếu dữ liệu."],
                       ["H / D","Hệ số đầu vào sơ cấp / cơ cấu nhu cầu cuối cùng"],
                       ["m / v","Nhập khẩu trung gian / giá trị tăng thêm"],["Kết luận",conclusion(r)]]}
    for key in ("A","M","L","H","D"):
        if m[key] is not None:
            sheets[key] = rows(pd.DataFrame(m[key],index=COST_NAMES if key=="H" else ids,
                                              columns=USES if key=="D" else ids),"Hàng / Cột")
    if b["U1"] is not None:
        sheets["Cost_Analysis"] = rows(cost_table(r))+[["Tổng",a["U0"],b["U1"],a["V0"],b["V1"]]]
        if b["HX1"]:
            sheets["Cost_Totals"] = [["Khoản","Cơ sở","Kế hoạch"],*zip(COST_NAMES,a["HX0"],b["HX1"])]
    if r["propagation"]["available"]:
        sheets["Round_Effects"] = [["Vòng",*ids,"Sai số lũy kế"],
                    *[[v["round"],*v["term"],v["error"]] for v in r["propagation"]["rounds"]]]
    if r["capacity"]["available"]:
        sheets["Capacity"] = rows(pd.DataFrame({k:v for k,v in r["capacity"].items() if k!="available"},index=ids))
    sheets["Guide"][1:1] = [
        ["Metadata / Input","Thông tin chung và số liệu ban đầu"],
        ["Base_IO / Plan_IO","Bảng cân đối liên ngành kỳ cơ sở và kỳ kế hoạch"],
        ["C / I / E","Tiêu dùng / tích lũy tài sản / xuất khẩu"],
        ["Base / Scenario / Comparison","Kỳ cơ sở / kỳ kế hoạch / so sánh sản lượng"],
        ["Diagnostics / Multipliers","Kiểm tra toán học / số nhân sản lượng"],
    ]
    if b["U1"] is not None:
        sheets["Guide"].append(["Cost_Analysis","Đầu vào trung gian nhập khẩu và giá trị tăng thêm"])
    if r["propagation"]["available"]:
        sheets["Guide"].append(["Round_Effects","Ảnh hưởng giữa các ngành theo từng vòng"])
    return _book({"Guide":sheets.pop("Guide"),**sheets})

def export_json(result: dict, path: str | Path) -> Path:
    return save(json_bytes(result),path)

def export_excel(result: dict, path: str | Path) -> Path:
    return save(excel_bytes(result),path)

def export_pdf(result: dict, path: str | Path) -> Path:
    from .pdf_report import pdf_bytes
    return save(pdf_bytes(result),path)

def save(content: bytes, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(content)
    return p
