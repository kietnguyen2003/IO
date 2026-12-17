"""Kiểm tra nhập trực tiếp, các bảng trong báo cáo và tệp mẫu."""
from io import BytesIO
import pytest
from openpyxl import load_workbook
from io_model import ModelError, simulate
from io_model.entry import blank, complete_entry
from io_model.exporters import template
from io_model.loaders import read_dataset
from io_model.reporting import io_table, balance_html

def test_31_full(table):
    r = simulate(table, "plan_3_2")
    df = io_table(r,0)
    assert df.columns.tolist()==["Ngành 1","Ngành 2","Ngành 3","C","I","E","Cầu cuối cùng","Sản lượng"]
    assert df.loc["Cộng"].tolist()==[70,70,50,150,100,60,310,500]
    assert df.loc["Tiền lương"].tolist()[:3]==[20,15,20]
    assert df.loc["Tổng đầu vào"].tolist()[:3]==[200,200,100]
    plan = io_table(r,1)
    assert "C" not in plan and "Cộng" not in plan.index
    assert plan.loc["Tổng đầu vào"].tolist()[:3]==pytest.approx(r["scenario"]["X1"])
    assert plan.loc["Ngành 3","Ngành 1"]==pytest.approx(36.2451,abs=1e-4)
    assert "Nhu cầu trung gian" in balance_html(r,0)
    assert "241,6337" in balance_html(r,1)
    table["sectors"][0]["name"]="<b>Tên</b>"
    assert "&lt;b&gt;" in balance_html(simulate(table),0)

def test_41_full(history):
    df = io_table(simulate(history),0)
    assert df.loc["Cộng"].tolist()==[7822,4816,1409,1047,616,2379,33874,51963]
    assert df.loc["Tổng đầu vào"].tolist()[:6]==history["X0"]
    assert "Tiền lương" not in df.index

def test_compute_from_purposes(table):
    table.update(X0=[None]*3,B0=[None]*3)
    result,log=complete_entry(table)
    assert result["B0"]==[150,130,30] and result["X0"]==[200,200,100]
    assert len(log)==6 and table["B0"]==[None]*3
    assert simulate(result)["diagnostics"]["base_balanced"]

def test_derive_by_columns(history):
    history.update(X0=[None]*6,B0=[None]*6)
    d,log=complete_entry(history)
    assert len(log)==12 and d["X0"][0]==21971 and d["B0"][0]==10625
    simulate(d)

def test_no_silent_change(table):
    table["B0"][0]=120
    d,log=complete_entry(table)
    assert not log and d["B0"][0]==120
    with pytest.raises(ModelError,match="ERR_IO_ROW"):
        simulate(d)

def test_optional_value(history):
    history["costs"]["value_added"][0]=None
    with pytest.raises(ModelError,match="Giá trị tăng thêm"):
        complete_entry(history)
    d,log=complete_entry(history,infer_value=True)
    assert len(log)==1 and d["costs"]["value_added"][0]==4812
    simulate(d)

def test_missing_not_zero():
    d=blank(4,"detailed")
    assert len(d["Z"])==4 and d["Z"][2]==[None]*4
    with pytest.raises(ModelError,match="hàng Ngành 1, cột Ngành 1"):
        complete_entry(d)

def test_legacy(table):
    assert read_dataset(template(table,vietnamese=False),"old.xlsx")==table

@pytest.mark.parametrize("kind",["detailed","aggregate","coefficients"])
def test_blank_upload(kind):
    d=blank(2,kind)
    coeff=kind=="coefficients"
    wb=load_workbook(BytesIO(template(n=2,mode=d["mode"],detailed=kind=="detailed")))
    assert wb.sheetnames[:3]==["Hướng dẫn","Thông tin chung","Danh sách ngành"]
    for row,v in enumerate(["Thử","2025","Tỷ đồng","Giá cố định"],3):
        wb["Thông tin chung"].cell(row,2,v)
    wb["Danh sách ngành"]["B2"]="Điện"
    z=wb["Hệ số kỹ thuật" if coeff else "Giao dịch trung gian"]
    for i in range(2):
        for j in range(2):
            z.cell(2+i,2+j,(.1 if coeff else 10) if i==j else 0)
        values=[90] if coeff else [100,90,0]+([60,10,10,10] if kind=="detailed" else [90])
        for j,v in enumerate(values):
            wb["Kỳ cơ sở"].cell(2+i,2+j,v)
    buf=BytesIO()
    wb.save(buf)
    r=simulate(read_dataset(buf.getvalue(),"mau.xlsx"))
    assert r["input"]["sectors"][0]["name"]=="Điện"
    assert r["base"]["X0"]==pytest.approx([100,100])
