"""Đọc JSON và bảng Excel. Thứ tự mã dòng, cột phải giống sheet Sectors."""
import json
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from .vocabulary import SHEETS, FIELDS, META, MODE_LABEL, SAMPLE_META, reverse
from .schemas import AGG, DETAIL, PURPOSE, Dataset, ModelError

def load_dataset(path: str | Path) -> Dataset:
    p = Path(path)
    return read_dataset(p.read_bytes(), p.name)

def read_dataset(blob: bytes, name: str) -> Dataset:
    try:
        if name.lower().endswith(".xlsx"):
            return _excel(blob)
        data = json.loads(blob.decode("utf-8-sig"))
        if not isinstance(data,dict):
            raise ModelError("JSON cần có một đối tượng dữ liệu.")
        return data
    except ModelError:
        raise
    except (ValueError, KeyError, IndexError, TypeError, BadZipFile, InvalidFileException, OSError) as e:
        raise ModelError(f"Không đọc được tệp {name}. Kiểm tra định dạng JSON hoặc XLSX. {e}") from e

def _excel(blob: bytes) -> Dataset:
    wb = load_workbook(BytesIO(blob), read_only=True, data_only=True)

    names = {}
    for raw in wb.sheetnames:
        key = reverse(SHEETS,raw)
        if key in names:
            raise ModelError(f"Chỉ giữ một trang tính cho {SHEETS.get(key,key)}.")
        names[key] = raw
    if "Plan_IO" in names and "Diagnostics" in names:
        raise ModelError("Đây là báo cáo kết quả. Hãy dùng mẫu nhập liệu hoặc mở tệp JSON đã lưu.")
    def table(name: str, required: list, ordered: bool = False) -> list[dict]:
        if name not in names:
            raise ModelError("Thiếu trang tính "+SHEETS[name])
        title = names[name]
        rows = [list(r) for r in wb[title].values]
        while rows and all(v is None for v in rows[-1]):
            rows.pop()
        while rows and rows[0] and all(row[-1] is None for row in rows):
            for row in rows:
                row.pop()
        if len(rows)<2:
            raise ModelError("Trang tính trống hoặc thiếu dữ liệu " + title)
        header = [reverse(FIELDS,v) if j==0 or name not in ("Z","A") else v
                  for j,v in enumerate(rows.pop(0))]
        if not set(required).issubset(header) or len(set(header))!=len(header):
            raise ModelError(f"Kiểm tra tiêu đề {title}. Cần các cột {', '.join(FIELDS.get(k,k) for k in required)}.")
        if ordered and header != required:
            raise ModelError(f"{title} sai thứ tự cột, cần {required}.")
        for i,row in enumerate(rows,2):
            for j,x in enumerate(row):
                if x is None:
                    raise ModelError(f"Thiếu ô {title}!{get_column_letter(j+1)}{i}.")
        return [dict(zip(header,row)) for row in rows]

    meta = {reverse(META,str(r["key"])):str(r["value"]) for r in table("Metadata",["key","value"])}
    if names["Metadata"]==SHEETS["Metadata"] and meta.get("dataset_id") in SAMPLE_META["dataset_id"].values():
        meta = {k:reverse(SAMPLE_META.get(k,{}),v) for k,v in meta.items()}
    sectors = [dict(id=str(r["sector_id"]),name=str(r["sector_name"]))
               for r in table("Sectors",["sector_id","sector_name"])]
    ids = [s["id"] for s in sectors]
    def align(rows: list, name: str) -> list:
        if [str(r["sector_id"]) for r in rows]!=ids:
            raise ModelError(f"{SHEETS.get(name,name)} sai mã hoặc thứ tự dòng so với Danh sách ngành.")
        return rows
    def matrix(name: str, cols: list) -> list:
        rows = align(table(name,["sector_id",*cols],True), name)
        return [[r[k] for k in cols] for r in rows]

    mode = meta.pop("mode", "coefficients" if "A" in names else "io_table")
    mode = reverse(MODE_LABEL,mode)
    if mode not in MODE_LABEL:
        raise ModelError("Kiểm tra dạng số liệu trên trang Thông tin chung.")
    key = "Z" if mode == "io_table" else "A"
    data = dict(mode=mode,meta=meta,sectors=sectors)
    data[key] = matrix(key,ids)
    base = align(table("Base",["sector_id","B0"]), "Base")
    def column(k: str) -> list:
        if k not in base[0]:
            raise ModelError("Kỳ cơ sở thiếu cột "+FIELDS.get(k,k), "ERR_COST_INCOMPLETE")
        return [r[k] for r in base]
    data["B0"] = column("B0")
    if key=="Z":
        data["X0"] = column("X0")
        detailed = any(k in base[0] for k in DETAIL[1:])
        if detailed and "value_added" in base[0]:
            raise ModelError("Kỳ cơ sở cần chọn chi phí tổng hợp hoặc chi tiết.")
        fields = DETAIL if detailed else AGG
        data["costs"] = dict(kind="detailed" if detailed else "aggregate",
                             **{k:column(k) for k in fields})
    elif "mu" in base[0] or "g" in base[0]:
        data.update(mu=column("mu"),g=column("g"))
    if "FinalDemand" in names:
        data["F0"] = matrix("FinalDemand",PURPOSE)
    if "Capacity" in names:
        data["capacity"] = [r[0] for r in matrix("Capacity",["capacity"])]
    if "Scenarios" in names:
        grouped = {}
        for r in table("Scenarios",["scenario_id","scenario_name","sector_id","B1"]):
            grouped.setdefault(str(r["scenario_id"]),[]).append(r)
        data["scenarios"] = [dict(id=k,name=str(rows[0]["scenario_name"]),demand_mode="B1",
                                  B1=[r["B1"] for r in align(rows,"Scenarios "+k)])
                             for k,rows in grouped.items()]
    wb.close()
    return data
